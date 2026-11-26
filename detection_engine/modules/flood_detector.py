# ================================================================
#  detection_engine/modules/flood_detector.py
#  Feature 3: MQTT Flood Attack Detection
#
#  How it works:
#   - Counts all messages arriving on sensors/# per second
#   - Uses a simple timestamp list in a rolling 1-second window
#   - If count > FLOOD_THRESHOLD → CRITICAL alert
#   - Alert is rate-limited to once per second to avoid spam
# ================================================================
import os
import sys
import time
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from utils.logger import setup_logger

logger = setup_logger("FloodDetector", config.ENGINE_LOG_FILE)


class FloodDetector:
    """
    Sliding-window message rate counter.
    Thread-safe via GIL (only one MQTT callback thread calls this).
    """

    def __init__(self, alert_manager):
        self._alert_manager       = alert_manager
        # deque of float timestamps; we keep only last WINDOW seconds
        self._timestamps: deque   = deque()
        self._window              = config.FLOOD_WINDOW_SECONDS  # 1 second
        self._threshold           = config.FLOOD_THRESHOLD        # 100 msg/s
        self._last_alert_time     = 0.0   # avoid alert spam
        self._alert_cooldown_s    = 3.0   # only re-alert every 3 seconds

        logger.info(
            f"FloodDetector initialised. "
            f"Threshold: {self._threshold} msg/{self._window}s"
        )

    def record_message(self, topic: str):
        """
        Call this once per received message.
        Records timestamp, prunes old entries, checks threshold.
        """
        now = time.monotonic()
        self._timestamps.append(now)

        # ── Prune messages older than the window ──────────────
        cutoff = now - self._window
        while self._timestamps and self._timestamps[0] < cutoff:
            self._timestamps.popleft()

        current_rate = len(self._timestamps)
        logger.debug(f"Message rate: {current_rate} msg/s")

        # ── Check threshold ───────────────────────────────────
        if current_rate > self._threshold:
            self._raise_alert(topic, current_rate)

    # ── Internal ──────────────────────────────────────────────
    def _raise_alert(self, topic: str, rate: int):
        now = time.monotonic()
        if (now - self._last_alert_time) < self._alert_cooldown_s:
            return   # still in cooldown — skip duplicate alert

        self._last_alert_time = now
        logger.warning(
            f"MQTT_FLOOD detected! Rate: {rate} msg/s "
            f"(threshold: {self._threshold})"
        )
        self._alert_manager.send_alert(
            alert_type = "MQTT_FLOOD",
            severity   = config.SEVERITY_CRITICAL,
            details    = {
                "topic":         topic,
                "message_rate":  rate,
                "threshold":     self._threshold,
                "window_seconds": self._window,
                "reason":        f"Message rate {rate}/s exceeds threshold {self._threshold}/s"
            }
        )

    @property
    def current_rate(self) -> int:
        """Return the current message rate (useful for dashboard status)."""
        now     = time.monotonic()
        cutoff  = now - self._window
        while self._timestamps and self._timestamps[0] < cutoff:
            self._timestamps.popleft()
        return len(self._timestamps)
