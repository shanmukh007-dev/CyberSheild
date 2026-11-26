# ================================================================
#  detection_engine/modules/auth_guard.py
#  Feature 1: Unauthorized Device Detection
#
#  How it works:
#   - Every incoming MQTT message carries a JSON payload with "device_id"
#   - This module checks device_id against the authorized whitelist
#   - If not in whitelist → CRITICAL alert is raised
# ================================================================
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from utils.logger import setup_logger

logger = setup_logger("AuthGuard", config.ENGINE_LOG_FILE)


class AuthGuard:
    """
    Checks that every publishing device has an authorized device_id.
    Maintains a seen-set to avoid spamming repeated alerts for the
    same rogue device within a session.
    """

    def __init__(self, alert_manager):
        self._alert_manager  = alert_manager
        self._seen_rogue: set[str] = set()    # de-duplicate alerts per session
        logger.info(
            f"AuthGuard initialised. Whitelist: {config.AUTHORIZED_DEVICES}"
        )

    def check(self, topic: str, payload: dict) -> bool:
        """
        Validate the device_id in the payload.

        Returns:
            True  — device is authorized (OK)
            False — device is unauthorized (alert raised)
        """
        device_id = payload.get("device_id", "").strip()

        # ── Missing device_id field ───────────────────────────
        if not device_id:
            logger.warning(f"Payload missing 'device_id' on topic {topic}")
            self._alert_manager.send_alert(
                alert_type = "UNAUTHORIZED_DEVICE",
                severity   = config.SEVERITY_WARNING,
                details    = {
                    "topic":     topic,
                    "device_id": "(missing)",
                    "reason":    "Payload does not contain device_id field",
                    "raw":       str(payload)[:200]
                }
            )
            return False

        # ── Device in whitelist ───────────────────────────────
        if device_id in config.AUTHORIZED_DEVICES:
            logger.debug(f"Authorized device: {device_id}")
            return True

        # ── Unauthorized device ───────────────────────────────
        if device_id not in self._seen_rogue:
            self._seen_rogue.add(device_id)
            logger.warning(f"UNAUTHORIZED device detected: {device_id}")
            self._alert_manager.send_alert(
                alert_type = "UNAUTHORIZED_DEVICE",
                severity   = config.SEVERITY_CRITICAL,
                details    = {
                    "topic":     topic,
                    "device_id": device_id,
                    "reason":    "Device ID not in authorized whitelist",
                    "whitelist": list(config.AUTHORIZED_DEVICES)
                }
            )
        return False

    def reset_seen(self):
        """Clear the seen-rogue set (e.g., call periodically for fresh alerts)."""
        self._seen_rogue.clear()
