# ================================================================
#  detection_engine/modules/anomaly_detector.py
#  Feature 2: Fake Sensor Data Detection
#
#  How it works:
#   - Simple threshold check: temperature must be 0°C – 60°C
#   - Simple threshold check: humidity must be 0% – 100%
#   - Any reading outside these bounds triggers a WARNING alert
# ================================================================
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from utils.logger import setup_logger

logger = setup_logger("AnomalyDetector", config.ENGINE_LOG_FILE)


class AnomalyDetector:
    """
    Validates sensor readings against hard thresholds.
    No ML, no statistics — pure range checks for demo reliability.
    """

    def __init__(self, alert_manager):
        self._alert_manager = alert_manager
        logger.info(
            f"AnomalyDetector initialised. "
            f"Temp range: [{config.TEMP_MIN}°C – {config.TEMP_MAX}°C] | "
            f"Humidity: [{config.HUMIDITY_MIN}% – {config.HUMIDITY_MAX}%]"
        )

    def check(self, topic: str, payload: dict) -> bool:
        """
        Validate sensor values in the payload.

        Returns:
            True  — all values within normal range
            False — anomaly detected (alert raised)
        """
        anomaly_found = False

        # ── Temperature check ─────────────────────────────────
        if "temperature" in payload:
            temp = payload["temperature"]

            if not isinstance(temp, (int, float)):
                self._raise_alert(topic, payload, "temperature",
                                  temp, "Value is not a number")
                anomaly_found = True

            elif not (config.TEMP_MIN <= temp <= config.TEMP_MAX):
                self._raise_alert(
                    topic, payload, "temperature", temp,
                    f"Outside valid range [{config.TEMP_MIN}°C – {config.TEMP_MAX}°C]"
                )
                anomaly_found = True
            else:
                logger.debug(f"Temperature OK: {temp}°C")

        # ── Humidity check ────────────────────────────────────
        if "humidity" in payload:
            humidity = payload["humidity"]

            if not isinstance(humidity, (int, float)):
                self._raise_alert(topic, payload, "humidity",
                                  humidity, "Value is not a number")
                anomaly_found = True

            elif not (config.HUMIDITY_MIN <= humidity <= config.HUMIDITY_MAX):
                self._raise_alert(
                    topic, payload, "humidity", humidity,
                    f"Outside valid range [{config.HUMIDITY_MIN}% – {config.HUMIDITY_MAX}%]"
                )
                anomaly_found = True
            else:
                logger.debug(f"Humidity OK: {humidity}%")

        return not anomaly_found

    # ── Internal helper ───────────────────────────────────────
    def _raise_alert(self, topic: str, payload: dict,
                     field: str, value, reason: str):
        device_id = payload.get("device_id", "unknown")
        logger.warning(
            f"FAKE_SENSOR_DATA detected | device={device_id} | "
            f"field={field} | value={value} | reason={reason}"
        )
        self._alert_manager.send_alert(
            alert_type = "FAKE_SENSOR_DATA",
            severity   = config.SEVERITY_WARNING,
            details    = {
                "topic":     topic,
                "device_id": device_id,
                "field":     field,
                "value":     value,
                "reason":    reason
            }
        )
