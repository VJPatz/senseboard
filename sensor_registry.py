from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SensorSpec:
    name:          str
    category:      str
    unit:          str
    symbol:        str
    icon:          str
    part_examples: list[str]
    base:          float
    noise_std:     float
    drift_rate:    float
    min_val:       float
    max_val:       float
    correlations:  dict[str, float] = field(default_factory=dict)
    warn_low:      Optional[float]  = None
    warn_high:     Optional[float]  = None
    alert_low:     Optional[float]  = None
    alert_high:    Optional[float]  = None
    color:         str              = "#94a3b8"


SENSOR_REGISTRY: dict[str, SensorSpec] = {

    # ── Environmental ─────────────────────────────────────────────────────────

    "Temperature": SensorSpec(
        name="Temperature", category="Environmental",
        unit="°C", symbol="°C", icon="🌡️",
        part_examples=["DHT22", "DS18B20", "BME280", "SHT31", "LM35"],
        base=25.0, noise_std=0.4, drift_rate=0.02, min_val=-40.0, max_val=125.0,
        correlations={"Humidity": -0.6, "Heat Index": 0.9, "Dew Point": 0.5,
                      "Soil Temperature": 0.7, "Water Temperature": 0.5},
        warn_low=10.0, warn_high=40.0, alert_low=0.0, alert_high=55.0,
        color="#f97316",
    ),

    "Humidity": SensorSpec(
        name="Humidity", category="Environmental",
        unit="%RH", symbol="%", icon="💧",
        part_examples=["DHT22", "BME280", "SHT31", "HDC1080", "AHT21"],
        base=55.0, noise_std=1.0, drift_rate=0.03, min_val=0.0, max_val=100.0,
        correlations={"Temperature": -0.6, "Dew Point": 0.8, "Soil Moisture (%)": 0.3,
                      "CO2 (ppm)": 0.2, "PM2.5 (µg/m³)": 0.3},
        warn_low=20.0, warn_high=80.0, alert_low=10.0, alert_high=95.0,
        color="#38bdf8",
    ),

    "Pressure": SensorSpec(
        name="Pressure", category="Environmental",
        unit="hPa", symbol="hPa", icon="🌀",
        part_examples=["BMP280", "BME280", "BMP388", "MPL3115A2", "LPS22HB"],
        base=1013.25, noise_std=0.5, drift_rate=0.01, min_val=300.0, max_val=1100.0,
        correlations={"Altitude": -0.99, "Temperature": 0.2},
        warn_low=950.0, warn_high=1050.0, alert_low=900.0, alert_high=1080.0,
        color="#a78bfa",
    ),

    "Altitude": SensorSpec(
        name="Altitude", category="Environmental",
        unit="m", symbol="m", icon="🏔️",
        part_examples=["BMP280", "BME280", "BMP388", "MPL3115A2"],
        base=100.0, noise_std=2.0, drift_rate=0.05, min_val=-500.0, max_val=9000.0,
        correlations={"Pressure": -0.99},
        color="#6366f1",
    ),

    "Heat Index": SensorSpec(
        name="Heat Index", category="Environmental",
        unit="°C", symbol="°C", icon="🔥",
        part_examples=["Computed (DHT22)", "Computed (BME280)"],
        base=27.0, noise_std=0.5, drift_rate=0.02, min_val=-20.0, max_val=80.0,
        correlations={"Temperature": 0.9, "Humidity": 0.7},
        warn_high=35.0, alert_high=45.0,
        color="#ef4444",
    ),

    "Dew Point": SensorSpec(
        name="Dew Point", category="Environmental",
        unit="°C", symbol="°C", icon="🌫️",
        part_examples=["Computed (BME280)", "Computed (SHT31)"],
        base=14.0, noise_std=0.4, drift_rate=0.02, min_val=-40.0, max_val=35.0,
        correlations={"Temperature": 0.5, "Humidity": 0.8},
        color="#0ea5e9",
    ),

    "Soil Moisture (%)": SensorSpec(
        name="Soil Moisture (%)", category="Environmental",
        unit="%", symbol="%", icon="🌱",
        part_examples=["Capacitive v1.2", "SEN0193", "STEMMA", "FC-28"],
        base=40.0, noise_std=2.0, drift_rate=0.2, min_val=0.0, max_val=100.0,
        correlations={"Humidity": 0.3, "Soil Temperature": 0.2},
        warn_low=20.0, warn_high=85.0, alert_low=10.0, alert_high=95.0,
        color="#4ade80",
    ),

    "Soil Temperature": SensorSpec(
        name="Soil Temperature", category="Environmental",
        unit="°C", symbol="°C", icon="🌍",
        part_examples=["DS18B20", "SHT31 (buried probe)"],
        base=18.0, noise_std=0.3, drift_rate=0.01, min_val=-10.0, max_val=60.0,
        correlations={"Temperature": 0.7, "Soil Moisture (%)": 0.2},
        warn_low=5.0, warn_high=35.0, alert_low=0.0, alert_high=45.0,
        color="#86efac",
    ),

    "Water Level (mm)": SensorSpec(
        name="Water Level (mm)", category="Environmental",
        unit="mm", symbol="mm", icon="🌊",
        part_examples=["HC-SR04", "JSN-SR04T", "A02YYUW"],
        base=200.0, noise_std=5.0, drift_rate=1.0, min_val=0.0, max_val=2000.0,
        correlations={},
        warn_high=1800.0, alert_high=1950.0,
        color="#2dd4bf",
    ),

    "Water Temperature": SensorSpec(
        name="Water Temperature", category="Environmental",
        unit="°C", symbol="°C", icon="🌡️",
        part_examples=["DS18B20 (waterproof)", "PT100"],
        base=20.0, noise_std=0.3, drift_rate=0.01, min_val=-10.0, max_val=100.0,
        correlations={"Temperature": 0.5, "pH": -0.2},
        warn_low=5.0, warn_high=40.0, alert_low=0.0, alert_high=60.0,
        color="#7dd3fc",
    ),

    "pH": SensorSpec(
        name="pH", category="Environmental",
        unit="pH", symbol="pH", icon="🧫",
        part_examples=["Gravity pH", "Atlas pH EZO", "DFR0300", "SEN0169"],
        base=7.0, noise_std=0.05, drift_rate=0.01, min_val=0.0, max_val=14.0,
        correlations={"Water Temperature": -0.2, "Dissolved Oxygen (mg/L)": 0.3},
        warn_low=6.0, warn_high=8.5, alert_low=4.0, alert_high=10.0,
        color="#e879f9",
    ),

    "Dissolved Oxygen (mg/L)": SensorSpec(
        name="Dissolved Oxygen (mg/L)", category="Environmental",
        unit="mg/L", symbol="mg/L", icon="🫧",
        part_examples=["Atlas DO EZO", "DFR0495", "SEN0237"],
        base=8.0, noise_std=0.2, drift_rate=0.05, min_val=0.0, max_val=20.0,
        correlations={"Water Temperature": -0.6, "pH": 0.3},
        warn_low=4.0, warn_high=15.0, alert_low=2.0, alert_high=18.0,
        color="#34d399",
    ),

    "Electrical Conductivity (µS/cm)": SensorSpec(
        name="Electrical Conductivity (µS/cm)", category="Environmental",
        unit="µS/cm", symbol="µS/cm", icon="⚗️",
        part_examples=["Atlas EC EZO", "DFR0300", "SEN0451"],
        base=500.0, noise_std=10.0, drift_rate=2.0, min_val=0.0, max_val=20000.0,
        correlations={"Water Temperature": 0.4},
        warn_high=2000.0, alert_high=5000.0,
        color="#c4b5fd",
    ),

    "Turbidity (NTU)": SensorSpec(
        name="Turbidity (NTU)", category="Environmental",
        unit="NTU", symbol="NTU", icon="🌊",
        part_examples=["SEN0189", "TSD-10", "DFR0553"],
        base=5.0, noise_std=1.0, drift_rate=0.2, min_val=0.0, max_val=4000.0,
        correlations={"PM2.5 (µg/m³)": 0.3},
        warn_high=100.0, alert_high=1000.0,
        color="#a3e635",
    ),

    # ── Gas / Air Quality ─────────────────────────────────────────────────────

    "CO2 (ppm)": SensorSpec(
        name="CO2 (ppm)", category="Gas",
        unit="ppm", symbol="ppm", icon="🌬️",
        part_examples=["MH-Z19B", "SCD30", "SCD40", "CCS811", "T6713"],
        base=420.0, noise_std=15.0, drift_rate=1.0, min_val=300.0, max_val=5000.0,
        correlations={"TVOC (ppb)": 0.6, "Humidity": 0.2, "Occupancy": 0.7},
        warn_high=1000.0, alert_high=2000.0,
        color="#84cc16",
    ),

    "TVOC (ppb)": SensorSpec(
        name="TVOC (ppb)", category="Gas",
        unit="ppb", symbol="ppb", icon="🧪",
        part_examples=["CCS811", "SGP30", "ENS160", "BME680"],
        base=100.0, noise_std=20.0, drift_rate=2.0, min_val=0.0, max_val=60000.0,
        correlations={"CO2 (ppm)": 0.6, "Temperature": 0.2},
        warn_high=500.0, alert_high=2000.0,
        color="#f59e0b",
    ),

    "PM1.0 (µg/m³)": SensorSpec(
        name="PM1.0 (µg/m³)", category="Gas",
        unit="µg/m³", symbol="µg/m³", icon="🌫️",
        part_examples=["PMS5003", "SPS30", "PMSA003I"],
        base=6.0, noise_std=1.5, drift_rate=0.3, min_val=0.0, max_val=300.0,
        correlations={"PM2.5 (µg/m³)": 0.95, "PM10 (µg/m³)": 0.8},
        warn_high=25.0, alert_high=75.0,
        color="#fdba74",
    ),

    "PM2.5 (µg/m³)": SensorSpec(
        name="PM2.5 (µg/m³)", category="Gas",
        unit="µg/m³", symbol="µg/m³", icon="🌁",
        part_examples=["PMS5003", "SPS30", "PMSA003I", "SEN54"],
        base=12.0, noise_std=3.0, drift_rate=0.5, min_val=0.0, max_val=500.0,
        correlations={"PM1.0 (µg/m³)": 0.95, "PM10 (µg/m³)": 0.85, "Humidity": 0.3},
        warn_high=35.0, alert_high=150.0,
        color="#fb923c",
    ),

    "PM10 (µg/m³)": SensorSpec(
        name="PM10 (µg/m³)", category="Gas",
        unit="µg/m³", symbol="µg/m³", icon="💨",
        part_examples=["PMS5003", "SPS30", "SEN54"],
        base=20.0, noise_std=5.0, drift_rate=0.8, min_val=0.0, max_val=600.0,
        correlations={"PM2.5 (µg/m³)": 0.85, "PM1.0 (µg/m³)": 0.8},
        warn_high=50.0, alert_high=250.0,
        color="#fbbf24",
    ),

    "CO (ppm)": SensorSpec(
        name="CO (ppm)", category="Gas",
        unit="ppm", symbol="ppm", icon="☠️",
        part_examples=["MQ-7", "MQ-9", "MICS-5524", "TGS2442"],
        base=1.0, noise_std=0.3, drift_rate=0.05, min_val=0.0, max_val=1000.0,
        correlations={"Temperature": 0.2, "LPG / Gas (ppm)": 0.3},
        warn_high=35.0, alert_high=200.0,
        color="#dc2626",
    ),

    "LPG / Gas (ppm)": SensorSpec(
        name="LPG / Gas (ppm)", category="Gas",
        unit="ppm", symbol="ppm", icon="🔥",
        part_examples=["MQ-2", "MQ-5", "MQ-6", "TGS813"],
        base=0.5, noise_std=0.2, drift_rate=0.02, min_val=0.0, max_val=10000.0,
        correlations={"CO (ppm)": 0.3},
        warn_high=500.0, alert_high=1000.0,
        color="#f97316",
    ),

    "Methane (ppm)": SensorSpec(
        name="Methane (ppm)", category="Gas",
        unit="ppm", symbol="ppm", icon="💭",
        part_examples=["MQ-4", "MQ-9", "TGS2611"],
        base=2.0, noise_std=0.5, drift_rate=0.05, min_val=0.0, max_val=10000.0,
        correlations={"LPG / Gas (ppm)": 0.5},
        warn_high=1000.0, alert_high=5000.0,
        color="#fcd34d",
    ),

    "Ammonia (ppm)": SensorSpec(
        name="Ammonia (ppm)", category="Gas",
        unit="ppm", symbol="ppm", icon="🏭",
        part_examples=["MQ-135", "TGS826", "MICS-6814"],
        base=0.5, noise_std=0.1, drift_rate=0.02, min_val=0.0, max_val=300.0,
        correlations={"Humidity": 0.2},
        warn_high=25.0, alert_high=50.0,
        color="#86efac",
    ),

    "Ozone (ppb)": SensorSpec(
        name="Ozone (ppb)", category="Gas",
        unit="ppb", symbol="ppb", icon="🌐",
        part_examples=["MQ-131", "MICS-2614", "SEN55"],
        base=30.0, noise_std=5.0, drift_rate=1.0, min_val=0.0, max_val=1000.0,
        correlations={"UV Index": 0.4},
        warn_high=70.0, alert_high=150.0,
        color="#60a5fa",
    ),

    "Hydrogen (ppm)": SensorSpec(
        name="Hydrogen (ppm)", category="Gas",
        unit="ppm", symbol="ppm", icon="⚗️",
        part_examples=["MQ-8", "TGS821"],
        base=0.5, noise_std=0.2, drift_rate=0.02, min_val=0.0, max_val=10000.0,
        correlations={},
        warn_high=500.0, alert_high=1000.0,
        color="#a5f3fc",
    ),

    "Noise (dB)": SensorSpec(
        name="Noise (dB)", category="Gas",
        unit="dB", symbol="dB", icon="🔊",
        part_examples=["MAX4466", "MAX9814", "INMP441", "SPH0645"],
        base=40.0, noise_std=3.0, drift_rate=0.5, min_val=20.0, max_val=120.0,
        correlations={},
        warn_high=70.0, alert_high=85.0,
        color="#f472b6",
    ),

    # ── Light ─────────────────────────────────────────────────────────────────

    "Illuminance (lux)": SensorSpec(
        name="Illuminance (lux)", category="Light",
        unit="lux", symbol="lux", icon="💡",
        part_examples=["BH1750", "VEML7700", "TSL2591", "LTR390", "OPT3001"],
        base=500.0, noise_std=25.0, drift_rate=5.0, min_val=0.0, max_val=100000.0,
        correlations={"UV Index": 0.75, "Solar Irradiance (W/m²)": 0.9, "Ozone (ppb)": -0.2},
        warn_low=50.0, warn_high=80000.0, alert_low=10.0, alert_high=100000.0,
        color="#fde047",
    ),

    "UV Index": SensorSpec(
        name="UV Index", category="Light",
        unit="UVI", symbol="UVI", icon="☀️",
        part_examples=["VEML6075", "LTR390", "SI1145", "ML8511"],
        base=3.0, noise_std=0.3, drift_rate=0.05, min_val=0.0, max_val=16.0,
        correlations={"Illuminance (lux)": 0.75, "Solar Irradiance (W/m²)": 0.85, "Ozone (ppb)": 0.4},
        warn_high=6.0, alert_high=11.0,
        color="#facc15",
    ),

    "Solar Irradiance (W/m²)": SensorSpec(
        name="Solar Irradiance (W/m²)", category="Light",
        unit="W/m²", symbol="W/m²", icon="🌤️",
        part_examples=["ML8511", "SI1145", "GUVA-S12SD"],
        base=250.0, noise_std=20.0, drift_rate=5.0, min_val=0.0, max_val=1361.0,
        correlations={"Illuminance (lux)": 0.9, "UV Index": 0.85, "Temperature": 0.3},
        color="#fbbf24",
    ),

    "Colour (R)": SensorSpec(
        name="Colour (R)", category="Light",
        unit="raw", symbol="raw", icon="🔴",
        part_examples=["TCS34725", "APDS9960", "AS7341"],
        base=128.0, noise_std=5.0, drift_rate=1.0, min_val=0.0, max_val=255.0,
        correlations={"Colour (G)": 0.4, "Colour (B)": 0.3, "Illuminance (lux)": 0.6},
        color="#f87171",
    ),

    "Colour (G)": SensorSpec(
        name="Colour (G)", category="Light",
        unit="raw", symbol="raw", icon="🟢",
        part_examples=["TCS34725", "APDS9960", "AS7341"],
        base=128.0, noise_std=5.0, drift_rate=1.0, min_val=0.0, max_val=255.0,
        correlations={"Colour (R)": 0.4, "Colour (B)": 0.4, "Illuminance (lux)": 0.6},
        color="#4ade80",
    ),

    "Colour (B)": SensorSpec(
        name="Colour (B)", category="Light",
        unit="raw", symbol="raw", icon="🔵",
        part_examples=["TCS34725", "APDS9960", "AS7341"],
        base=128.0, noise_std=5.0, drift_rate=1.0, min_val=0.0, max_val=255.0,
        correlations={"Colour (R)": 0.3, "Colour (G)": 0.4, "Illuminance (lux)": 0.6},
        color="#60a5fa",
    ),

    # ── Motion / IMU ──────────────────────────────────────────────────────────

    "Accelerometer X (g)": SensorSpec(
        name="Accelerometer X (g)", category="Motion",
        unit="g", symbol="g", icon="➡️",
        part_examples=["MPU6050", "ADXL345", "ICM42688", "LSM6DS3"],
        base=0.0, noise_std=0.05, drift_rate=0.005, min_val=-16.0, max_val=16.0,
        correlations={"Accelerometer Y (g)": 0.3, "Vibration (g)": 0.7},
        warn_high=8.0, alert_high=14.0,
        color="#f472b6",
    ),

    "Accelerometer Y (g)": SensorSpec(
        name="Accelerometer Y (g)", category="Motion",
        unit="g", symbol="g", icon="⬆️",
        part_examples=["MPU6050", "ADXL345", "ICM42688", "LSM6DS3"],
        base=0.0, noise_std=0.05, drift_rate=0.005, min_val=-16.0, max_val=16.0,
        correlations={"Accelerometer X (g)": 0.3, "Vibration (g)": 0.7},
        warn_high=8.0, alert_high=14.0,
        color="#c084fc",
    ),

    "Accelerometer Z (g)": SensorSpec(
        name="Accelerometer Z (g)", category="Motion",
        unit="g", symbol="g", icon="🔼",
        part_examples=["MPU6050", "ADXL345", "ICM42688", "LSM6DS3"],
        base=1.0, noise_std=0.05, drift_rate=0.005, min_val=-16.0, max_val=16.0,
        correlations={"Vibration (g)": 0.7},
        warn_high=8.0, alert_high=14.0,
        color="#818cf8",
    ),

    "Vibration (g)": SensorSpec(
        name="Vibration (g)", category="Motion",
        unit="g", symbol="g", icon="📳",
        part_examples=["MPU6050", "ADXL345", "ICM42688", "SW-420"],
        base=0.05, noise_std=0.02, drift_rate=0.001, min_val=0.0, max_val=16.0,
        correlations={"Accelerometer X (g)": 0.7, "Accelerometer Y (g)": 0.7,
                      "Gyroscope X (°/s)": 0.5},
        warn_high=1.0, alert_high=4.0,
        color="#c084fc",
    ),

    "Gyroscope X (°/s)": SensorSpec(
        name="Gyroscope X (°/s)", category="Motion",
        unit="°/s", symbol="°/s", icon="🔄",
        part_examples=["MPU6050", "ICM42688", "BMI270", "L3GD20H"],
        base=0.2, noise_std=0.1, drift_rate=0.01, min_val=-2000.0, max_val=2000.0,
        correlations={"Gyroscope Y (°/s)": 0.3, "Vibration (g)": 0.5},
        color="#818cf8",
    ),

    "Gyroscope Y (°/s)": SensorSpec(
        name="Gyroscope Y (°/s)", category="Motion",
        unit="°/s", symbol="°/s", icon="🔄",
        part_examples=["MPU6050", "ICM42688", "BMI270", "L3GD20H"],
        base=0.2, noise_std=0.1, drift_rate=0.01, min_val=-2000.0, max_val=2000.0,
        correlations={"Gyroscope X (°/s)": 0.3, "Gyroscope Z (°/s)": 0.3},
        color="#a78bfa",
    ),

    "Gyroscope Z (°/s)": SensorSpec(
        name="Gyroscope Z (°/s)", category="Motion",
        unit="°/s", symbol="°/s", icon="🔄",
        part_examples=["MPU6050", "ICM42688", "BMI270", "L3GD20H"],
        base=0.2, noise_std=0.1, drift_rate=0.01, min_val=-2000.0, max_val=2000.0,
        correlations={"Gyroscope Y (°/s)": 0.3},
        color="#6366f1",
    ),

    "Distance (cm)": SensorSpec(
        name="Distance (cm)", category="Motion",
        unit="cm", symbol="cm", icon="📏",
        part_examples=["HC-SR04", "VL53L0X", "VL53L1X", "GP2Y0A21", "TF-Luna"],
        base=100.0, noise_std=2.0, drift_rate=0.5, min_val=2.0, max_val=400.0,
        correlations={},
        warn_low=5.0, warn_high=350.0,
        color="#22d3ee",
    ),

    "Magnetic X (µT)": SensorSpec(
        name="Magnetic X (µT)", category="Motion",
        unit="µT", symbol="µT", icon="🧲",
        part_examples=["HMC5883L", "QMC5883L", "LIS3MDL", "MMC5983MA"],
        base=20.0, noise_std=1.0, drift_rate=0.1, min_val=-1600.0, max_val=1600.0,
        correlations={"Magnetic Y (µT)": 0.4, "Magnetic Z (µT)": 0.3},
        color="#f0abfc",
    ),

    "Magnetic Y (µT)": SensorSpec(
        name="Magnetic Y (µT)", category="Motion",
        unit="µT", symbol="µT", icon="🧲",
        part_examples=["HMC5883L", "QMC5883L", "LIS3MDL", "MMC5983MA"],
        base=20.0, noise_std=1.0, drift_rate=0.1, min_val=-1600.0, max_val=1600.0,
        correlations={"Magnetic X (µT)": 0.4, "Magnetic Z (µT)": 0.4},
        color="#d946ef",
    ),

    "Magnetic Z (µT)": SensorSpec(
        name="Magnetic Z (µT)", category="Motion",
        unit="µT", symbol="µT", icon="🧲",
        part_examples=["HMC5883L", "QMC5883L", "LIS3MDL", "MMC5983MA"],
        base=45.0, noise_std=1.5, drift_rate=0.1, min_val=-1600.0, max_val=1600.0,
        correlations={"Magnetic X (µT)": 0.3, "Magnetic Y (µT)": 0.4},
        color="#a21caf",
    ),

    "Flex (degrees)": SensorSpec(
        name="Flex (degrees)", category="Motion",
        unit="°", symbol="°", icon="〰️",
        part_examples=["Flex Sensor 2.2\"", "SoftPot", "FS-L-0112-103-ST"],
        base=0.0, noise_std=1.0, drift_rate=0.1, min_val=-90.0, max_val=90.0,
        correlations={"Vibration (g)": 0.2},
        color="#fb7185",
    ),

    # ── Power / Electrical ────────────────────────────────────────────────────

    "Voltage (V)": SensorSpec(
        name="Voltage (V)", category="Power",
        unit="V", symbol="V", icon="🔋",
        part_examples=["INA219", "INA226", "ADS1115", "Voltage divider"],
        base=12.0, noise_std=0.05, drift_rate=0.01, min_val=0.0, max_val=60.0,
        correlations={"Current (A)": 0.6, "Power (W)": 0.9},
        warn_low=10.0, warn_high=15.0, alert_low=8.0, alert_high=16.5,
        color="#fbbf24",
    ),

    "Current (A)": SensorSpec(
        name="Current (A)", category="Power",
        unit="A", symbol="A", icon="⚡",
        part_examples=["ACS712", "ACS758", "INA219", "INA260", "INA3221"],
        base=1.5, noise_std=0.05, drift_rate=0.02, min_val=0.0, max_val=30.0,
        correlations={"Voltage (V)": 0.6, "Power (W)": 0.9, "Temperature": 0.3},
        warn_high=10.0, alert_high=20.0,
        color="#facc15",
    ),

    "Power (W)": SensorSpec(
        name="Power (W)", category="Power",
        unit="W", symbol="W", icon="⚡",
        part_examples=["INA226", "INA260", "Computed V×I"],
        base=18.0, noise_std=0.5, drift_rate=0.1, min_val=0.0, max_val=3000.0,
        correlations={"Current (A)": 0.9, "Voltage (V)": 0.9},
        color="#f59e0b",
    ),

    "Battery (%)": SensorSpec(
        name="Battery (%)", category="Power",
        unit="%", symbol="%", icon="🔋",
        part_examples=["MAX17043", "LC709203F", "Computed from V"],
        base=80.0, noise_std=0.5, drift_rate=-0.05, min_val=0.0, max_val=100.0,
        correlations={"Voltage (V)": 0.9},
        warn_low=20.0, alert_low=10.0,
        color="#34d399",
    ),

    "Frequency (Hz)": SensorSpec(
        name="Frequency (Hz)", category="Power",
        unit="Hz", symbol="Hz", icon="〰️",
        part_examples=["Zero-cross detector", "ADE7953", "ATM90E32"],
        base=50.0, noise_std=0.05, drift_rate=0.005, min_val=45.0, max_val=65.0,
        correlations={},
        warn_low=49.5, warn_high=50.5, alert_low=48.0, alert_high=52.0,
        color="#6ee7b7",
    ),

    "Energy (kWh)": SensorSpec(
        name="Energy (kWh)", category="Power",
        unit="kWh", symbol="kWh", icon="🔌",
        part_examples=["PZEM-004T", "ADE7953", "CS5490"],
        base=0.0, noise_std=0.001, drift_rate=0.002, min_val=0.0, max_val=99999.0,
        correlations={"Power (W)": 0.95},
        color="#a3e635",
    ),

    # ── Biometric / Presence ──────────────────────────────────────────────────

    "Heart Rate (bpm)": SensorSpec(
        name="Heart Rate (bpm)", category="Biometric",
        unit="bpm", symbol="bpm", icon="❤️",
        part_examples=["MAX30102", "MAX30105", "PulseSensor"],
        base=72.0, noise_std=2.0, drift_rate=0.3, min_val=30.0, max_val=220.0,
        correlations={"SpO2 (%)": -0.3, "Skin Temperature": 0.2},
        warn_low=50.0, warn_high=100.0, alert_low=40.0, alert_high=150.0,
        color="#f87171",
    ),

    "SpO2 (%)": SensorSpec(
        name="SpO2 (%)", category="Biometric",
        unit="%", symbol="%", icon="💉",
        part_examples=["MAX30102", "MAX30105"],
        base=98.0, noise_std=0.5, drift_rate=0.05, min_val=70.0, max_val=100.0,
        correlations={"Heart Rate (bpm)": -0.3},
        warn_low=94.0, alert_low=90.0,
        color="#fb7185",
    ),

    "Skin Temperature": SensorSpec(
        name="Skin Temperature", category="Biometric",
        unit="°C", symbol="°C", icon="🤚",
        part_examples=["MLX90614", "TMP117", "MAX30205"],
        base=34.0, noise_std=0.2, drift_rate=0.02, min_val=20.0, max_val=45.0,
        correlations={"Heart Rate (bpm)": 0.2, "Temperature": 0.5},
        warn_low=32.0, warn_high=38.0, alert_low=30.0, alert_high=40.0,
        color="#fda4af",
    ),

    "Occupancy": SensorSpec(
        name="Occupancy", category="Biometric",
        unit="persons", symbol="ppl", icon="🧑",
        part_examples=["PIR HC-SR501", "RCWL-0516", "LD2410", "VL53L1X"],
        base=1.0, noise_std=0.3, drift_rate=0.05, min_val=0.0, max_val=50.0,
        correlations={"CO2 (ppm)": 0.7, "TVOC (ppb)": 0.5, "Noise (dB)": 0.4},
        color="#fb923c",
    ),

    # ── Position / Navigation ─────────────────────────────────────────────────

    "GPS Latitude": SensorSpec(
        name="GPS Latitude", category="Position",
        unit="°", symbol="°", icon="📍",
        part_examples=["NEO-6M", "NEO-8M", "L76K", "PA1010D"],
        base=28.6139, noise_std=0.00005, drift_rate=0.000005, min_val=-90.0, max_val=90.0,
        correlations={"GPS Longitude": 0.0},
        color="#34d399",
    ),

    "GPS Longitude": SensorSpec(
        name="GPS Longitude", category="Position",
        unit="°", symbol="°", icon="📍",
        part_examples=["NEO-6M", "NEO-8M", "L76K", "PA1010D"],
        base=77.2090, noise_std=0.00005, drift_rate=0.000005, min_val=-180.0, max_val=180.0,
        correlations={"GPS Latitude": 0.0},
        color="#2dd4bf",
    ),

    "GPS Speed (km/h)": SensorSpec(
        name="GPS Speed (km/h)", category="Position",
        unit="km/h", symbol="km/h", icon="🚀",
        part_examples=["NEO-6M", "NEO-8M", "L76K"],
        base=0.0, noise_std=1.0, drift_rate=0.2, min_val=0.0, max_val=300.0,
        correlations={},
        warn_high=120.0, alert_high=200.0,
        color="#a3e635",
    ),

    "GPS Altitude (m)": SensorSpec(
        name="GPS Altitude (m)", category="Position",
        unit="m", symbol="m", icon="🛰️",
        part_examples=["NEO-6M", "NEO-8M", "L76K"],
        base=100.0, noise_std=5.0, drift_rate=0.5, min_val=-100.0, max_val=9000.0,
        correlations={"Altitude": 0.95, "Pressure": -0.9},
        color="#86efac",
    ),

}


CATEGORIES = sorted({s.category for s in SENSOR_REGISTRY.values()})

def sensors_by_category(cat: str) -> list[str]:
    return [k for k, v in SENSOR_REGISTRY.items() if v.category == cat]

def all_sensor_names() -> list[str]:
    return list(SENSOR_REGISTRY.keys())
