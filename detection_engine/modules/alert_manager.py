# ================================================================
#  detection_engine/modules/alert_manager.py
#  Builds, publishes and logs all security alerts
# ================================================================
import json
import os
import threading
from datetime import datetime, timezone
from queue import Queue, Empty

import paho.mqtt.client as mqtt

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from utils.logger import setup_logger

logger = setup_logger("AlertManager", config.ENGINE_LOG_FILE)


class AlertManager:
    """
    Receives alert dicts from detector modules via an internal queue,
    publishes them to MQTT alerts/cyberattack, and writes to a log file.
    """

    def __init__(self, mqtt_client: mqtt.Client):
        self._client     = mqtt_client
        self._queue: Queue = Queue()
        self._running    = False
        self._thread     = None

        # Ensure log directory exists
        os.makedirs(config.LOG_DIR, exist_ok=True)

    # ── Public API ────────────────────────────────────────────
    def send_alert(self, alert_type: str, details: dict,
                   severity: str = config.SEVERITY_WARNING):
        """
        Enqueue an alert. Called by any detector module.
        Non-blocking — the worker thread handles publishing.
        """
        alert = self._build_alert(alert_type, details, severity)
        self._queue.put(alert)

    def start(self):
        """Start the background worker thread."""
        self._running = True
        self._thread  = threading.Thread(
            target=self._worker, daemon=True, name="alert-worker"
        )
        self._thread.start()
        logger.info("AlertManager started.")

    def stop(self):
        """Signal the worker thread to stop."""
        self._running = False
        self._queue.put(None)   # sentinel to unblock .get()
        if self._thread:
            self._thread.join(timeout=3)
        logger.info("AlertManager stopped.")

    # ── Internal helpers ──────────────────────────────────────
    def _build_alert(self, alert_type: str, details: dict,
                     severity: str) -> dict:
        """Attach standard fields to every alert."""
        return {
            "alert_type": alert_type,
            "severity":   severity,
            "timestamp":  datetime.now(timezone.utc).isoformat(),
            **details
        }

    def _worker(self):
        """Background thread: drain the queue and publish/log each alert."""
        while self._running:
            try:
                alert = self._queue.get(timeout=1.0)
                if alert is None:   # sentinel
                    break
                self._publish(alert)
                self._log_to_file(alert)
            except Empty:
                continue
            except Exception as e:
                logger.error(f"AlertManager worker error: {e}")

    def _publish(self, alert: dict):
        """Publish alert JSON to MQTT topic."""
        payload = json.dumps(alert)
        try:
            result = self._client.publish(
                config.TOPIC_ALERT, payload, qos=1
            )
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.warning(
                    f"🚨 ALERT [{alert['severity']}] {alert['alert_type']} — "
                    f"{alert.get('details', alert)}"
                )
            else:
                logger.error(f"MQTT publish failed: rc={result.rc}")
        except Exception as e:
            logger.error(f"Publish exception: {e}")

    def _log_to_file(self, alert: dict):
        """Append alert as a JSON-Lines entry to the log file."""
        try:
            with open(config.ALERT_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(alert) + "\n")
        except OSError as e:
            logger.error(f"File log error: {e}")
