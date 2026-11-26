# IoT Cyberattack Detection System — Architecture

## Mermaid System Architecture Diagram

```mermaid
graph TB
    subgraph FIELD ["🏭 Field Layer"]
        PICO["🔌 Raspberry Pi Pico W<br/>DHT11 Sensor<br/>MicroPython firmware"]
        ATK["💀 Attack Simulator<br/>rogue_device.py<br/>fake_sensor_data.py<br/>flood_attack.py"]
    end

    subgraph BROKER ["🔀 Broker Layer"]
        MQTT["🦟 Mosquitto MQTT Broker<br/>Port 1883<br/>Auth + ACL + Logging"]
    end

    subgraph ENGINE ["🧠 Detection Engine Layer (Python)"]
        MAIN["main.py<br/>Orchestrator"]
        AG["AuthGuard<br/>auth_guard.py<br/>Whitelist check"]
        AD["AnomalyDetector<br/>anomaly_detector.py<br/>Range threshold 0-60°C"]
        FD["FloodDetector<br/>flood_detector.py<br/>&gt;100 msg/s"]
        AM["AlertManager<br/>alert_manager.py<br/>MQTT publish + log"]
    end

    subgraph DASHBOARD ["📊 Dashboard Layer"]
        NR["Node-RED Dashboard<br/>flows.json<br/>Port 1880"]
        MQEX["MQTT Explorer<br/>Manual monitoring"]
    end

    subgraph STORAGE ["💾 Storage"]
        LOG["logs/alerts.log<br/>JSON-Lines format"]
    end

    PICO -->|"PUBLISH<br/>sensors/home/temperature<br/>QoS 0"| MQTT
    ATK  -->|"PUBLISH (attack traffic)"| MQTT
    MQTT -->|"SUBSCRIBE sensors/#"| MAIN
    MAIN --> AG
    MAIN --> AD
    MAIN --> FD
    AG   -->|alert| AM
    AD   -->|alert| AM
    FD   -->|alert| AM
    AM   -->|"PUBLISH alerts/cyberattack<br/>QoS 1"| MQTT
    AM   --> LOG
    MQTT -->|"SUBSCRIBE alerts/#<br/>sensors/#"| NR
    MQTT -->|monitor| MQEX

    classDef field   fill:#1a1a2e,stroke:#e94560,color:#fff
    classDef broker  fill:#16213e,stroke:#0f3460,color:#fff
    classDef engine  fill:#0f3460,stroke:#533483,color:#fff
    classDef dash    fill:#533483,stroke:#e94560,color:#fff
    classDef storage fill:#1a1a2e,stroke:#533483,color:#aaa

    class PICO,ATK field
    class MQTT broker
    class MAIN,AG,AD,FD,AM engine
    class NR,MQEX dash
    class LOG storage
```

---

## Data Flow Diagram

```mermaid
sequenceDiagram
    participant Pico as Pico W (DHT11)
    participant Broker as Mosquitto Broker
    participant Engine as Detection Engine
    participant NR as Node-RED

    Pico->>Broker: PUBLISH sensors/home/temperature<br/>{"device_id":"pico-001","temperature":28.4}
    Broker->>Engine: DELIVER (subscribed to sensors/#)
    Engine->>Engine: FloodDetector.record_message()
    Engine->>Engine: AuthGuard.check() ✅ authorized
    Engine->>Engine: AnomalyDetector.check() ✅ in range
    Note over Engine: No alert raised
    Broker->>NR: DELIVER (subscribed to sensors/#)
    NR->>NR: Update temperature gauge

    Note over Pico,NR: --- ATTACK SCENARIO ---

    participant Atk as Attacker Script
    Atk->>Broker: PUBLISH sensors/home/temperature<br/>{"device_id":"rogue-99","temperature":999}
    Broker->>Engine: DELIVER
    Engine->>Engine: FloodDetector.record_message()
    Engine->>Engine: AuthGuard.check() ❌ NOT in whitelist
    Engine->>Engine: AnomalyDetector.check() ❌ temp=999 out of range
    Engine->>Broker: PUBLISH alerts/cyberattack<br/>{"alert_type":"UNAUTHORIZED_DEVICE","severity":"CRITICAL",...}
    Engine->>Engine: Write to logs/alerts.log
    Broker->>NR: DELIVER alert
    NR->>NR: Update Alert Table + Banner
```

---

## Component Responsibilities

| Component | File | Role |
|---|---|---|
| Firmware Entry | `firmware/main.py` | Boot, WiFi, sensor loop |
| Sensor Driver | `firmware/sensor.py` | DHT11 read → JSON |
| MQTT Client (Pico) | `firmware/mqtt_client.py` | Publish + reconnect |
| Broker Config | `broker/mosquitto.conf` | Auth, ACL, logging |
| Detection Orchestrator | `detection_engine/main.py` | Wire all modules |
| Auth Guard | `modules/auth_guard.py` | Whitelist validation |
| Anomaly Detector | `modules/anomaly_detector.py` | Threshold range check |
| Flood Detector | `modules/flood_detector.py` | msg/s sliding window |
| Alert Manager | `modules/alert_manager.py` | Publish + log |
| Node-RED Flow | `node_red/flows.json` | Dashboard UI |
| Rogue Device | `attack_simulator/rogue_device.py` | Demo attack 1 |
| Fake Data | `attack_simulator/fake_sensor_data.py` | Demo attack 2 |
| Flood Attack | `attack_simulator/flood_attack.py` | Demo attack 3 |
```
