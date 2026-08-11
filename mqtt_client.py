import json
import queue
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

try:
    import paho.mqtt.client as mqtt_lib
    PAHO_AVAILABLE = True
except ImportError:
    PAHO_AVAILABLE = False


@dataclass
class MQTTConfig:
    broker:       str           = "localhost"
    port:         int           = 1883
    username:     Optional[str] = None
    password:     Optional[str] = None
    node_id:      str           = "node01"
    topic_prefix: str           = "senseboard"
    keepalive:    int           = 60

    @property
    def base_topic(self) -> str:
        return f"{self.topic_prefix}/{self.node_id}/#"


@dataclass
class MQTTReading:
    sensor_name: str
    value:       float
    timestamp:   datetime = field(default_factory=datetime.now)


class MQTTBridge:
    def __init__(self, config: MQTTConfig):
        if not PAHO_AVAILABLE:
            raise ImportError("paho-mqtt is not installed. Add 'paho-mqtt' to requirements.txt.")
        self.config    = config
        self._queue    = queue.Queue()
        self._client   = None
        self._thread   = None
        self.connected = False
        self.error: Optional[str] = None

    def start(self):
        self._client = mqtt_lib.Client()
        if self.config.username:
            self._client.username_pw_set(self.config.username, self.config.password)
        self._client.on_connect    = self._on_connect
        self._client.on_message    = self._on_message
        self._client.on_disconnect = self._on_disconnect
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        if self._client:
            self._client.disconnect()

    def drain(self) -> list[MQTTReading]:
        readings: list[MQTTReading] = []
        while not self._queue.empty():
            try:
                readings.append(self._queue.get_nowait())
            except queue.Empty:
                break
        return readings

    def _run(self):
        try:
            self._client.connect(self.config.broker, self.config.port, self.config.keepalive)
            self._client.loop_forever()
        except Exception as e:
            self.error = str(e)

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.connected = True
            client.subscribe(self.config.base_topic)
        else:
            self.error = f"MQTT connect failed: rc={rc}"

    def _on_disconnect(self, client, userdata, rc):
        self.connected = False

    def _on_message(self, client, userdata, msg):
        try:
            parts = msg.topic.split("/")
            if len(parts) < 3:
                return
            sensor_name = "/".join(parts[2:])
            payload = msg.payload.decode("utf-8").strip()
            try:
                value = float(payload)
            except ValueError:
                obj   = json.loads(payload)
                value = float(obj.get("value", obj.get("v", 0)))
            self._queue.put(MQTTReading(sensor_name, value))
        except Exception:
            pass


ESP32_SKETCH_TEMPLATE = """
/*  SenseBoard — ESP32 MQTT Publisher
    Libraries required: PubSubClient, DHT
    Install via Arduino Library Manager.
*/
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

const char* ssid        = "<SSID>";
const char* password    = "<PASSWORD>";
const char* mqtt_server = "<BROKER_IP>";
const char* node_id     = "node01";

WiFiClient   wifiClient;
PubSubClient mqtt(wifiClient);
DHT          dht(4, DHT22);

void setup() {
  Serial.begin(115200);
  dht.begin();
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) delay(500);
  mqtt.setServer(mqtt_server, 1883);
}

void publish(const char* sensor, float value) {
  char topic[64], payload[16];
  snprintf(topic,   sizeof(topic),   "senseboard/%s/%s", node_id, sensor);
  snprintf(payload, sizeof(payload), "%.2f", value);
  mqtt.publish(topic, payload);
}

void loop() {
  if (!mqtt.connected()) mqtt.connect(node_id);
  mqtt.loop();
  float temp = dht.readTemperature();
  float humi = dht.readHumidity();
  if (!isnan(temp)) publish("Temperature", temp);
  if (!isnan(humi)) publish("Humidity",    humi);
  delay(1000);
}
"""
