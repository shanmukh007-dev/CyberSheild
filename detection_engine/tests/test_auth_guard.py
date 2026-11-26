# ================================================================
#  detection_engine/tests/test_auth_guard.py
#  Unit tests for the AuthGuard module
# ================================================================
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


class MockAlertManager:
    """Captures alerts without publishing to MQTT."""
    def __init__(self):
        self.alerts = []

    def send_alert(self, alert_type, details, severity="WARNING"):
        self.alerts.append({
            "alert_type": alert_type,
            "details":    details,
            "severity":   severity
        })


# Patch config before importing AuthGuard
import detection_engine.config as cfg
cfg.AUTHORIZED_DEVICES = {"pico-001", "pico-002"}

from detection_engine.modules.auth_guard import AuthGuard


class TestAuthGuard:

    def setup_method(self):
        self.mock_alerts = MockAlertManager()
        self.guard = AuthGuard(self.mock_alerts)

    # ── Authorized devices ────────────────────────────────────
    def test_authorized_device_passes(self):
        payload = {"device_id": "pico-001", "temperature": 25.0, "humidity": 50.0}
        result  = self.guard.check("sensors/home/temperature", payload)
        assert result is True
        assert len(self.mock_alerts.alerts) == 0

    def test_second_authorized_device_passes(self):
        payload = {"device_id": "pico-002", "temperature": 22.0, "humidity": 60.0}
        result  = self.guard.check("sensors/home/temperature", payload)
        assert result is True

    # ── Unauthorized devices ──────────────────────────────────
    def test_rogue_device_fails(self):
        payload = {"device_id": "rogue-99", "temperature": 25.0}
        result  = self.guard.check("sensors/home/temperature", payload)
        assert result is False
        assert len(self.mock_alerts.alerts) == 1
        assert self.mock_alerts.alerts[0]["alert_type"] == "UNAUTHORIZED_DEVICE"
        assert self.mock_alerts.alerts[0]["severity"] == cfg.SEVERITY_CRITICAL

    def test_rogue_device_deduplication(self):
        """Same rogue device should only trigger one alert per session."""
        payload = {"device_id": "rogue-99", "temperature": 25.0}
        self.guard.check("sensors/home/temperature", payload)
        self.guard.check("sensors/home/temperature", payload)
        self.guard.check("sensors/home/temperature", payload)
        assert len(self.mock_alerts.alerts) == 1   # still only one

    def test_missing_device_id_triggers_warning(self):
        payload = {"temperature": 25.0, "humidity": 50.0}   # no device_id
        result  = self.guard.check("sensors/home/temperature", payload)
        assert result is False
        assert len(self.mock_alerts.alerts) == 1
        assert self.mock_alerts.alerts[0]["severity"] == cfg.SEVERITY_WARNING

    def test_reset_seen_allows_re_alert(self):
        payload = {"device_id": "rogue-99", "temperature": 25.0}
        self.guard.check("sensors/home/temperature", payload)
        assert len(self.mock_alerts.alerts) == 1

        self.guard.reset_seen()
        self.guard.check("sensors/home/temperature", payload)
        assert len(self.mock_alerts.alerts) == 2   # alert fires again
