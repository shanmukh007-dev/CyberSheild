# ================================================================
#  detection_engine/tests/test_flood_detector.py
#  Unit tests for the FloodDetector module
# ================================================================
import sys
import os
import time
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
from detection_engine.modules.flood_detector import FloodDetector


class TestFloodDetector:

    def setup_method(self):
        self.mock_alerts = MockAlertManager()
        self.detector    = FloodDetector(self.mock_alerts)

    # ── Below threshold ────────────────────────────────────────
    def test_low_rate_no_alert(self):
        for _ in range(10):    # well below threshold of 100
            self.detector.record_message("sensors/home/temperature")
        assert len(self.mock_alerts.alerts) == 0

    def test_rate_just_at_threshold_no_alert(self):
        for _ in range(cfg.FLOOD_THRESHOLD):
            self.detector.record_message("sensors/home/temperature")
        assert len(self.mock_alerts.alerts) == 0

    # ── Above threshold ────────────────────────────────────────
    def test_rate_exceeds_threshold_raises_alert(self):
        # Inject 110 timestamps into 1-second window manually
        threshold = cfg.FLOOD_THRESHOLD + 10
        for _ in range(threshold):
            self.detector.record_message("sensors/home/temperature")
        assert len(self.mock_alerts.alerts) >= 1
        assert self.mock_alerts.alerts[0]["alert_type"] == "MQTT_FLOOD"
        assert self.mock_alerts.alerts[0]["severity"]   == cfg.SEVERITY_CRITICAL

    # ── Cooldown ───────────────────────────────────────────────
    def test_cooldown_prevents_duplicate_alerts(self):
        """Only 1 alert should fire even if threshold is exceeded many times."""
        threshold = cfg.FLOOD_THRESHOLD + 50
        for _ in range(threshold):
            self.detector.record_message("sensors/home/temperature")
        # All these happen instantly — cooldown keeps it to 1 alert
        assert len(self.mock_alerts.alerts) == 1

    # ── Current rate property ──────────────────────────────────
    def test_current_rate_returns_correct_count(self):
        for _ in range(5):
            self.detector.record_message("sensors/home/temperature")
        # All 5 happened within last 1 second
        assert self.detector.current_rate == 5

    # ── Sliding window ─────────────────────────────────────────
    def test_old_messages_expire_from_window(self):
        """Messages older than 1s should not count toward the rate."""
        # Manually put an old timestamp in the deque
        from collections import deque
        import time
        old_time = time.monotonic() - 5.0   # 5 seconds ago
        self.detector._timestamps.append(old_time)
        self.detector._timestamps.append(old_time)

        # Add 5 fresh messages
        for _ in range(5):
            self.detector.record_message("sensors/home/temperature")

        assert self.detector.current_rate == 5   # old ones expired
