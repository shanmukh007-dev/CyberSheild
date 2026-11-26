# ================================================================
#  attack_simulator/run_all_attacks.py
#  DEMO: Run all 3 attacks sequentially for a complete demo
#
#  Usage:
#    python attack_simulator/run_all_attacks.py
# ================================================================
import subprocess
import sys
import time
import os

PYTHON = sys.executable
BASE   = os.path.dirname(os.path.dirname(__file__))


def banner(title: str):
    print("\n" + "═" * 60)
    print(f"  {title}")
    print("═" * 60)


def run_script(script: str, args: list[str] = []):
    path = os.path.join(BASE, "attack_simulator", script)
    cmd  = [PYTHON, path] + args
    print(f"\n▶ Running: {' '.join(cmd)}")
    proc = subprocess.run(cmd)
    return proc.returncode


if __name__ == "__main__":
    banner("IoT Cyberattack Detection — Full Demo Sequence")

    print("\nThis script will run all 3 attacks sequentially.")
    print("Make sure the detection engine is running FIRST:")
    print("  python detection_engine/main.py\n")

    input("Press ENTER when detection engine is running...")

    # ── Attack 1: Unauthorized Device ─────────────────────────
    banner("Attack 1 of 3: Unauthorized Device (AuthGuard)")
    print("Sending 5 messages with unknown device_id 'rogue-device-99'")
    run_script("rogue_device.py", ["--count", "5", "--interval", "2"])
    time.sleep(3)

    # ── Attack 2: Fake Sensor Data ─────────────────────────────
    banner("Attack 2 of 3: Fake Sensor Data (AnomalyDetector)")
    print("Sending 4 messages with out-of-range temperature values")
    run_script("fake_sensor_data.py", ["--count", "4"])
    time.sleep(3)

    # ── Attack 3: Flood Attack ────────────────────────────────
    banner("Attack 3 of 3: MQTT Flood Attack (FloodDetector)")
    print("Sending 150 msg/s for 8 seconds")
    run_script("flood_attack.py", ["--rate", "150", "--duration", "8"])

    banner("✅  Demo Complete — Check the Node-RED dashboard and logs/alerts.log")
