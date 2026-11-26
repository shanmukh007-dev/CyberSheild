# IoT Cyberattack Detection System for Secure MQTT Networks

> **Final-Year Engineering Project**  
> Real-time detection of IoT cyberattacks using MQTT, Python, and Node-RED.  
> 🌐 **Live Web Demo (GitHub Pages):** https://shanmukh007-dev.github.io/CyberSheild/

---

## Project Overview

This system monitors an MQTT network for three classes of cyberattacks in real-time:

| # | Attack Type | Detection Method |
|---|---|---|
| 1 | **Unauthorized Device** | Whitelist check on `device_id` field |
| 2 | **Fake Sensor Data** | Temperature threshold (0 – 60°C) |
| 3 | **MQTT Flood Attack** | Message rate > 100 msg/s |

Alerts are published to `alerts/cyberattack` and displayed on a live Node-RED dashboard.

---

## System Architecture

```
┌────────────────────┐      MQTT      ┌──────────────────────┐
│  Raspberry Pi Pico W│ ─────────────► │                      │
│  + DHT11 Sensor     │               │   Mosquitto Broker   │
│  MicroPython        │               │   localhost:1883      │
└────────────────────┘               │   Auth + ACL         │
                                      │                      │
┌────────────────────┐      MQTT      │                      │
│  Attack Simulator  │ ─────────────► │                      │
│  Python scripts    │               └──────────┬───────────┘
└────────────────────┘                          │
                                       SUBSCRIBE sensors/#
                                                │
                              ┌─────────────────▼──────────────┐
                              │    Detection Engine (Python)    │
                              │   • AuthGuard                   │
                              │   • AnomalyDetector             │
                              │   • FloodDetector               │
                              │   • AlertManager                │
                              └─────────────────┬──────────────┘
                                                │
                                   PUBLISH alerts/cyberattack
                                                │
                              ┌─────────────────▼──────────────┐
                              │       Node-RED Dashboard        │
                              │       localhost:1880/ui         │
                              └────────────────────────────────┘
```

---

## Project Structure

```
iot-cyberattack-detection/
├── firmware/                  # Raspberry Pi Pico W (MicroPython)
│   ├── main.py                # Boot → WiFi → sensor loop
│   ├── config.py              # WiFi, broker, GPIO settings
│   ├── sensor.py              # DHT11 driver
│   └── mqtt_client.py         # MQTT publish wrapper
│
├── broker/                    # Mosquitto configuration
│   ├── mosquitto.conf         # Main broker config
│   ├── acl.conf               # Topic access control
│   └── setup_broker.sh        # One-shot setup script
│
├── detection_engine/          # Python detection system
│   ├── main.py                # Orchestrator
│   ├── config.py              # Thresholds, whitelist
│   ├── modules/
│   │   ├── auth_guard.py      # Feature 1: Unauthorized device
│   │   ├── anomaly_detector.py # Feature 2: Fake sensor data
│   │   ├── flood_detector.py  # Feature 3: Flood attack
│   │   └── alert_manager.py   # MQTT publish + file logging
│   ├── utils/
│   │   └── logger.py          # Coloured logging utility
│   └── tests/                 # pytest unit tests
│       ├── test_auth_guard.py
│       ├── test_anomaly_detector.py
│       └── test_flood_detector.py
│
├── attack_simulator/          # Demo attack scripts
│   ├── rogue_device.py        # Attack 1: Unknown device
│   ├── fake_sensor_data.py    # Attack 2: Bad sensor values
│   ├── flood_attack.py        # Attack 3: Message flood
│   └── run_all_attacks.py     # Run all 3 sequentially
│
├── node_red/
│   └── flows.json             # Import this into Node-RED
│
├── docs/
│   └── architecture.md        # Mermaid diagrams
│
├── logs/                      # Generated at runtime
│   ├── alerts.log             # Security alert log
│   └── detection.log          # Engine debug log
│
├── .env.example               # Environment variable template
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

---

## Hardware Setup

### Components
- Raspberry Pi Pico W
- DHT11 Temperature & Humidity Sensor
- Breadboard + jumper wires
- Micro-USB cable

### DHT11 Wiring

```
DHT11 Pin    →  Pico W Pin
─────────────────────────
VCC (pin 1)  →  3.3V (pin 36)
DATA (pin 2) →  GPIO 14 (pin 19)
GND (pin 4)  →  GND (pin 38)
```

> Add a 10kΩ pull-up resistor between VCC and DATA for stable readings.

---

## Software Setup

### 1. Clone the repository

```bash
git clone https://github.com/your-username/iot-cyberattack-detection.git
cd iot-cyberattack-detection
```

### 2. Install Python dependencies

```bash
python -m venv venv
source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your actual broker credentials and settings
nano .env
```

### 4. Install and configure Mosquitto

**Linux / Raspberry Pi:**
```bash
sudo apt-get update
sudo apt-get install -y mosquitto mosquitto-clients

# Set up users and copy config files
sudo bash broker/setup_broker.sh
```

**macOS:**
```bash
brew install mosquitto
# Then manually copy config or run mosquitto with:
mosquitto -c broker/mosquitto.conf
```

**Windows:**
Download Mosquitto from https://mosquitto.org/download/  
Run: `mosquitto -c broker\mosquitto.conf`

### 5. Flash Pico W firmware

1. Edit `firmware/config.py` — set your Wi-Fi SSID, password, broker IP, and device ID.
2. Download [Thonny IDE](https://thonny.org/)
3. Connect Pico W via USB (hold BOOTSEL button first to enter flash mode)
4. In Thonny: Tools → Options → Interpreter → MicroPython (Raspberry Pi Pico)
5. Upload all 4 files in `firmware/` to the Pico W root

### 6. Install Node-RED

```bash
npm install -g --unsafe-perm node-red
node-red

# Open in browser: http://localhost:1880
# Install palette: node-red-dashboard
#   Hamburger menu → Manage palette → Install → node-red-dashboard
```

### 7. Import dashboard

1. Open Node-RED: http://localhost:1880
2. Hamburger menu → Import → Select file
3. Choose `node_red/flows.json`
4. Click Deploy
5. Open dashboard: http://localhost:1880/ui

---

## Running the System

### Step 1 — Start the broker
```bash
mosquitto -c broker/mosquitto.conf
# OR if installed as a service:
sudo systemctl start mosquitto
```

### Step 2 — Start the detection engine
```bash
cd iot-cyberattack-detection
source venv/bin/activate
python detection_engine/main.py
```

### Step 3 — Power on the Pico W
The device auto-connects and starts publishing every 5 seconds.

### Step 4 — Open Node-RED dashboard
http://localhost:1880/ui

---

## Running Attack Simulations

> ⚠️ Run these ONLY in your lab/demo environment. Never against production systems.

### Run all attacks at once (recommended for demo):
```bash
python attack_simulator/run_all_attacks.py
```

### Run individual attacks:

**Attack 1 — Unauthorized Device:**
```bash
python attack_simulator/rogue_device.py
# Options: --device-id rogue-99 --count 10 --interval 2
```

**Attack 2 — Fake Sensor Data:**
```bash
python attack_simulator/fake_sensor_data.py
# Options: --temp 999 --humidity 150 --count 5
```

**Attack 3 — MQTT Flood:**
```bash
python attack_simulator/flood_attack.py
# Options: --rate 200 --duration 15
```

---

## Running Unit Tests

```bash
source venv/bin/activate
pip install pytest
python -m pytest detection_engine/tests/ -v
```

Expected output:
```
test_auth_guard.py::TestAuthGuard::test_authorized_device_passes PASSED
test_auth_guard.py::TestAuthGuard::test_rogue_device_fails PASSED
test_anomaly_detector.py::TestAnomalyDetector::test_valid_reading_passes PASSED
test_anomaly_detector.py::TestAnomalyDetector::test_temp_too_high_fails PASSED
test_flood_detector.py::TestFloodDetector::test_rate_exceeds_threshold_raises_alert PASSED
...
```

---

## Alert Format

Every alert published to `alerts/cyberattack` follows this schema:

```json
{
  "alert_type": "UNAUTHORIZED_DEVICE",
  "severity": "CRITICAL",
  "timestamp": "2024-06-25T09:15:30.123456+00:00",
  "topic": "sensors/home/temperature",
  "device_id": "rogue-device-99",
  "reason": "Device ID not in authorized whitelist"
}
```

| Field | Values |
|---|---|
| `alert_type` | `UNAUTHORIZED_DEVICE`, `FAKE_SENSOR_DATA`, `MQTT_FLOOD` |
| `severity` | `INFO`, `WARNING`, `CRITICAL` |
| `timestamp` | ISO-8601 UTC |

---

## Monitoring with MQTT Explorer

1. Download [MQTT Explorer](https://mqtt-explorer.com/)
2. New connection → Host: `localhost` Port: `1883`
3. Add credentials: `nodered_dashboard` / `dashboard_pass_2024`
4. Connect and subscribe to:
   - `sensors/#` — live sensor readings
   - `alerts/cyberattack` — attack alerts
   - `alerts/status` — engine heartbeat

---

## Detection Thresholds

| Parameter | Value | File |
|---|---|---|
| Temperature minimum | 0°C | `detection_engine/config.py` |
| Temperature maximum | 60°C | `detection_engine/config.py` |
| Flood threshold | 100 msg/s | `detection_engine/config.py` |
| Authorized devices | pico-001, pico-002, pico-003 | `.env` |
| Publish interval (Pico) | 5 seconds | `firmware/config.py` |

All thresholds are configurable via `.env` without code changes.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `Connection refused` on port 1883 | Run `sudo systemctl start mosquitto` |
| Pico W won't connect to WiFi | Check SSID/password in `firmware/config.py` |
| Pico W won't connect to broker | Check broker IP; ensure broker is on same network |
| No alerts on dashboard | Check Node-RED MQTT credentials in flows |
| `ModuleNotFoundError: paho` | Run `pip install -r requirements.txt` |
| DHT11 read errors | Check wiring; add 10kΩ pull-up resistor |

---

## Technology Stack

| Layer | Technology |
|---|---|
| IoT Device | Raspberry Pi Pico W + MicroPython v1.22 |
| Sensor | DHT11 (GPIO 14) |
| Protocol | MQTT v3.1.1 |
| Broker | Eclipse Mosquitto v2.x |
| Detection Engine | Python 3.10+ + paho-mqtt |
| Dashboard | Node-RED v3.x + node-red-dashboard |
| Monitoring | MQTT Explorer |
| Testing | pytest |

---

## License

MIT License — Free to use for educational and research purposes.

---

*Built as a Final-Year Engineering Project — IoT Security Track*
