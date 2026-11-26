# ================================================================
#  detection_engine/tests/test_anomaly_detector.py
#  Unit tests for the AnomalyDetector module
# ================================================================
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


class MockAlertManager:
    def __init__(self):
        self.alerts = []

    def send_alert(self, alert_type, details, severity="WARNING"):
        self.alerts.append({"alert_type": alert_type, "details": details,
                             "severity": severity})


import detection_engine.config as cfg
from detection_engine.modules.anomaly_detector import AnomalyDetector


class TestAnomalyDetector:

    def setup_method(self):
        self.mock_alerts = MockAlertManager()
        self.detector    = AnomalyDetector(self.mock_alerts)

    # ── Valid readings ─────────────────────────────────────────
    def test_valid_reading_passes(self):
        payload = {"device_id": "pico-001", "temperature": 25.0, "humidity": 60.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is True
        assert len(self.mock_alerts.alerts) == 0

    def test_boundary_min_passes(self):
        payload = {"device_id": "pico-001", "temperature": 0.0, "humidity": 0.0}
        assert self.detector.check("sensors/home/temperature", payload) is True

    def test_boundary_max_passes(self):
        payload = {"device_id": "pico-001", "temperature": 60.0, "humidity": 100.0}
        assert self.detector.check("sensors/home/temperature", payload) is True

    # ── Temperature violations ─────────────────────────────────
    def test_temp_too_high_fails(self):
        payload = {"device_id": "pico-001", "temperature": 999.0, "humidity": 50.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is False
        assert self.mock_alerts.alerts[0]["alert_type"] == "FAKE_SENSOR_DATA"
        assert self.mock_alerts.alerts[0]["details"]["field"] == "temperature"

    def test_temp_too_low_fails(self):
        payload = {"device_id": "pico-001", "temperature": -50.0, "humidity": 50.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is False

    def test_temp_just_above_max_fails(self):
        payload = {"device_id": "pico-001", "temperature": 60.1, "humidity": 50.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is False

    def test_temp_just_below_min_fails(self):
        payload = {"device_id": "pico-001", "temperature": -0.1, "humidity": 50.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is False

    # ── Humidity violations ────────────────────────────────────
    def test_humidity_too_high_fails(self):
        payload = {"device_id": "pico-001", "temperature": 25.0, "humidity": 150.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is False
        assert any(a["details"]["field"] == "humidity"
                   for a in self.mock_alerts.alerts)

    def test_humidity_negative_fails(self):
        payload = {"device_id": "pico-001", "temperature": 25.0, "humidity": -5.0}
        assert self.detector.check("sensors/home/temperature", payload) is False

    # ── Both fields invalid ────────────────────────────────────
    def test_both_fields_invalid_raises_two_alerts(self):
        payload = {"device_id": "pico-001", "temperature": 9999.0, "humidity": -100.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is False
        assert len(self.mock_alerts.alerts) == 2

    # ── Non-numeric types ──────────────────────────────────────
    def test_string_temperature_fails(self):
        payload = {"device_id": "pico-001", "temperature": "hot", "humidity": 50.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is False

    # ── Missing fields are ignored (no crash) ─────────────────
    def test_missing_temperature_field_is_skipped(self):
        payload = {"device_id": "pico-001", "humidity": 50.0}
        result  = self.detector.check("sensors/home/temperature", payload)
        assert result is True     # no temperature field = no check
