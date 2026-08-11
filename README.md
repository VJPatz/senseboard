# 📡 SenseBoard

> Universal IoT sensor dashboard — simulate, detect anomalies, and analyse 58 sensors in real time. No hardware required.

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red?logo=streamlit)](https://streamlit.io)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4+-orange?logo=scikitlearn)](https://scikit-learn.org)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue)](LICENSE)

**[▶ Live Demo](https://senseboard.streamlit.app/) · [📺 Watch the Demo](https://youtube.com/your-video)**

---

## What it does

Pick any of 58 sensors, hit Start — the physics-aware simulator generates correlated, drifting data streams. ML runs on top in real time.

| Tab | |
|-----|-|
| 📊 Live | Readings, time series, threshold alerts |
| 🤖 ML / Anomaly | Isolation Forest + z-score fallback, event log |
| 🔗 Correlations | Pearson matrix across all active sensors |
| 📈 Forecast | OLS trend projection with 95% confidence interval |
| 📉 Statistics | Min/max/mean/std/P5/P95, distribution histogram |
| 🔌 Hardware | MQTT config + ready-to-flash ESP32 sketch |

---

## Quick Start

```bash
git clone https://github.com/your-handle/senseboard
cd senseboard
pip install -r requirements.txt
streamlit run app.py
```

---

## Real Hardware

Connects to any ESP32 / Arduino over MQTT. Flash the sketch from the Hardware tab — no code changes needed.

```
senseboard/<node_id>/Temperature  →  "27.40"
senseboard/<node_id>/Humidity     →  "61.20"
```

For local MQTT broker: `docker compose up` (requires Docker with virtualization support).

---

## Adding a Sensor

One entry in `sensor_registry.py` — nothing else changes:

```python
"My Sensor": SensorSpec(
    name="My Sensor", category="Custom",
    unit="units", symbol="u", icon="🔬",
    part_examples=["IC-100"],
    base=50.0, noise_std=2.0, drift_rate=0.1,
    min_val=0.0, max_val=200.0,
    correlations={"Temperature": 0.5},
    warn_high=150.0, alert_high=180.0,
    color="#c084fc",
),
```

---

## Stack

Streamlit · Plotly · scikit-learn · Pandas · NumPy · paho-mqtt (optional)

---

## License


GNU Affero General Public License v3.0 — see [LICENSE](LICENSE) for details.

If you use this in a network service, you must publish your source code.

