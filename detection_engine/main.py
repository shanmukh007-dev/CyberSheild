# ================================================================
#  detection_engine/main.py
#  IoT Cyberattack Detection Engine — Orchestrator
#
#  Run with:
#    python detection_engine/main.py
#
#  Requires:
#    pip install -r requirements.txt
#    Copy .env.example to .env and fill in credentials
# ================================================================
import json
import os
import signal
import sys
import time
import threading
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

# ── Ensure package root is on sys.path ────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

import config
from utils.logger          import setup_logger
from modules.alert_manager import AlertManager
from modules.auth_guard    import AuthGuard
from modules.anomaly_detector import AnomalyDetector
from modules.flood_detector   import FloodDetector

# ── Root logger ───────────────────────────────────────────────
logger = setup_logger("DetectionEngine", config.ENGINE_LOG_FILE)

# ── Global state (shared with MQTT callbacks) ─────────────────
_connected_devices: set[str] = set()
_alert_count: int = 0
_alert_count_lock = threading.Lock()


# ════════════════════════════════════════════════════════════════
#  MQTT Callbacks
# ════════════════════════════════════════════════════════════════

def on_connect(client, userdata, flags, rc):
    """Called when the engine connects to the broker."""
    if rc == 0:
        logger.info(f"Connected to broker at {config.BROKER_HOST}:{config.BROKER_PORT}")
        client.subscribe(config.TOPIC_SUBSCRIBE, qos=1)
        logger.info(f"Subscribed to: {config.TOPIC_SUBSCRIBE}")

        # Publish engine online heartbeat
        _publish_status(client, "online")
    else:
        logger.error(f"Connection refused — rc={rc}")


def on_disconnect(client, userdata, rc):
    """Called on unexpected disconnection."""
    if rc != 0:
        logger.warning(f"Unexpected disconnect (rc={rc}). Will auto-reconnect.")
    else:
        logger.info("Disconnected cleanly.")


def on_message(client, userdata, msg):
    """
    Central message handler — called for every message on sensors/#
    Pipeline:
      1. Parse JSON payload
      2. Track connected device
      3. Run FloodDetector (count all messages)
      4. Run AuthGuard    (check device_id whitelist)
      5. Run AnomalyDetector (check sensor value ranges)
    """
    global _alert_count

    topic   = msg.topic
    raw     = msg.payload.decode("utf-8", errors="replace")

    logger.debug(f"← {topic}: {raw[:120]}")

    # ── Step 3: Flood detection (count every message) ─────────
    userdata["flood_detector"].record_message(topic)

    # ── Parse JSON ────────────────────────────────────────────
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning(f"Non-JSON payload on {topic}: {raw[:80]}")
        return

    # ── Track device ──────────────────────────────────────────
    device_id = payload.get("device_id", "unknown")
    _connected_devices.add(device_id)

    # ── Step 4: Auth check ────────────────────────────────────
    authorized = userdata["auth_guard"].check(topic, payload)
    if not authorized:
        with _alert_count_lock:
            _alert_count += 1
        # Still run anomaly check on rogue devices for completeness
        # (remove this call if you want to ignore rogue payloads entirely)

    # ── Step 5: Anomaly / fake data check ─────────────────────
    if not userdata["anomaly_detector"].check(topic, payload):
        with _alert_count_lock:
            _alert_count += 1


# ════════════════════════════════════════════════════════════════
#  Helpers
# ════════════════════════════════════════════════════════════════

def _publish_status(client: mqtt.Client, status: str):
    """Publish engine health status to alerts/status."""
    payload = json.dumps({
        "engine":    "detection_engine_v1",
        "status":    status,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    client.publish(config.TOPIC_STATUS, payload, qos=0, retain=True)


def _heartbeat_loop(client: mqtt.Client, interval: int = 30):
    """Publish heartbeat every `interval` seconds."""
    while True:
        time.sleep(interval)
        stats = json.dumps({
            "engine":            "detection_engine_v1",
            "status":            "online",
            "connected_devices": list(_connected_devices),
            "device_count":      len(_connected_devices),
            "alert_count":       _alert_count,
            "timestamp":         datetime.now(timezone.utc).isoformat()
        })
        client.publish(config.TOPIC_STATUS, stats, qos=0, retain=True)
        logger.debug(f"Heartbeat → devices={len(_connected_devices)}, alerts={_alert_count}")


# ════════════════════════════════════════════════════════════════
#  Main
# ════════════════════════════════════════════════════════════════

def main():
    logger.info("=" * 60)
    logger.info("  IoT Cyberattack Detection Engine  v1.0")
    logger.info(f"  Broker : {config.BROKER_HOST}:{config.BROKER_PORT}")
    logger.info(f"  Whitelist: {config.AUTHORIZED_DEVICES}")
    logger.info(f"  Temp range: [{config.TEMP_MIN}°C – {config.TEMP_MAX}°C]")
    logger.info(f"  Flood threshold: {config.FLOOD_THRESHOLD} msg/s")
    logger.info("=" * 60)

    # ── Create MQTT client ────────────────────────────────────
    # paho-mqtt 1.6.1 compatible — no CallbackAPIVersion
    client = mqtt.Client(client_id=config.ENGINE_CLIENT_ID)
    client.username_pw_set(config.BROKER_USERNAME, config.BROKER_PASSWORD)

    # ── Instantiate detection modules ─────────────────────────
    alert_mgr  = AlertManager(client)
    auth_guard = AuthGuard(alert_mgr)
    anomaly    = AnomalyDetector(alert_mgr)
    flood      = FloodDetector(alert_mgr)

    # Pass modules to callbacks via userdata dict
    client.user_data_set({
        "alert_manager":   alert_mgr,
        "auth_guard":      auth_guard,
        "anomaly_detector": anomaly,
        "flood_detector":  flood
    })

    # ── Wire MQTT callbacks ───────────────────────────────────
    client.on_connect    = on_connect
    client.on_disconnect = on_disconnect
    client.on_message    = on_message

    # ── Start alert manager worker thread ─────────────────────
    alert_mgr.start()

    # ── Connect to broker ─────────────────────────────────────
    try:
        client.connect(config.BROKER_HOST, config.BROKER_PORT, keepalive=60)
    except ConnectionRefusedError:
        logger.critical(
            f"Cannot connect to broker at {config.BROKER_HOST}:{config.BROKER_PORT}. "
            f"Is Mosquitto running?"
        )
        sys.exit(1)
    except Exception as e:
        logger.critical(f"Broker connection error: {e}")
        sys.exit(1)

    # ── Start heartbeat thread ────────────────────────────────
    hb = threading.Thread(
        target=_heartbeat_loop, args=(client, 30), daemon=True, name="heartbeat"
    )
    hb.start()

    # ── Graceful shutdown on SIGINT / SIGTERM ─────────────────
    def _shutdown(signum, frame):
        logger.info("Shutdown signal received. Stopping...")
        _publish_status(client, "offline")
        alert_mgr.stop()
        client.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    # ── Enter MQTT network loop (blocking) ────────────────────
    logger.info("Detection engine running. Press Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
