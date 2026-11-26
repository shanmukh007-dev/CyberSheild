# ================================================================
#  detection_engine/config.py
#  Central configuration for the detection engine
# ================================================================
import os
from dotenv import load_dotenv

load_dotenv()   # reads .env file in the project root

# ── Broker settings ───────────────────────────────────────────
BROKER_HOST = os.getenv("BROKER_HOST", "localhost")
BROKER_PORT = int(os.getenv("BROKER_PORT", 1883))
BROKER_USERNAME = os.getenv("BROKER_USERNAME", "detection_engine")
BROKER_PASSWORD = os.getenv("BROKER_PASSWORD", "engine_pass_2024")
ENGINE_CLIENT_ID = f"detection_engine_v1_{os.getpid()}"

# ── Topics ────────────────────────────────────────────────────
TOPIC_SUBSCRIBE  = "sensors/#"          # listen to all sensor data
TOPIC_ALERT      = "alerts/cyberattack" # publish alerts here
TOPIC_STATUS     = "alerts/status"      # engine heartbeat

# ── Alert severity levels ─────────────────────────────────────
SEVERITY_INFO     = "INFO"
SEVERITY_WARNING  = "WARNING"
SEVERITY_CRITICAL = "CRITICAL"

# ── Authorized device whitelist ───────────────────────────────
#    Add your Pico W device IDs here
_raw_devices = os.getenv("AUTHORIZED_DEVICES", "pico-001,pico-002,pico-003")
AUTHORIZED_DEVICES: set[str] = set(_raw_devices.split(","))

# ── Fake sensor data thresholds ───────────────────────────────
TEMP_MIN: float = float(os.getenv("TEMP_MIN", 0))
TEMP_MAX: float = float(os.getenv("TEMP_MAX", 60))
HUMIDITY_MIN: float = 0.0
HUMIDITY_MAX: float = 100.0

# ── Flood detection thresholds ────────────────────────────────
FLOOD_THRESHOLD: int = int(os.getenv("FLOOD_THRESHOLD", 100))  # msg/sec
FLOOD_WINDOW_SECONDS: int = 1     # rolling window size

# ── Logging ───────────────────────────────────────────────────
LOG_DIR         = "logs"
ALERT_LOG_FILE  = f"{LOG_DIR}/alerts.log"
ENGINE_LOG_FILE = f"{LOG_DIR}/detection.log"
