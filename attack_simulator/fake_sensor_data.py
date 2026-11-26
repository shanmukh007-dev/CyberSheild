# ================================================================
#  attack_simulator/fake_sensor_data.py
#  DEMO: Fake / Spoofed Sensor Data Attack
#
#  Publishes sensor readings with temperatures WAY outside the
#  valid range (0–60°C) to trigger the AnomalyDetector.
#
#  Usage:
#    python attack_simulator/fake_sensor_data.py
#    python attack_simulator/fake_sensor_data.py --temp 999 --count 5
# ================================================================
import json
import time
import sys
import os
import argparse
import random

import paho.mqtt.client as mqtt
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from detection_engine import config as cfg

FAKE_SCENARIOS = [
    {"temperature": 999.0,  "humidity": 50.0,  "label": "Extreme high temp"},
    {"temperature": -50.0,  "humidity": 50.0,  "label": "Extreme low temp"},
    {"temperature": 25.0,   "humidity": 150.0, "label": "Impossible humidity"},
    {"temperature": 9999.0, "humidity": -10.0, "label": "Both fields invalid"},
]


def run(broker: str, port: int, temp: Optional[float],
        humidity: Optional[float], count: int, device_id: str):

    print(f"\n{'='*55}")
    print(f"  ⚠  DEMO: Fake Sensor Data Attack")
    print(f"  Device ID  : {device_id}")
    print(f"  Broker     : {broker}:{port}")
    print(f"  Messages   : {'∞' if count == 0 else count}")
    print(f"{'='*55}\n")

    # paho-mqtt 1.6.1 compatible — no CallbackAPIVersion
    client = mqtt.Client(client_id="fake_sensor_attacker")
    client.username_pw_set("attacker_sim", "attacker_pass_2024")

    try:
        client.connect(broker, port)
        client.loop_start()
    except Exception as e:
        print(f"[ERROR] Cannot connect: {e}")
        sys.exit(1)

    topic = "sensors/home/temperature"
    sent  = 0

    while count == 0 or sent < count:
        # Use fixed values if provided, else rotate through scenarios
        if temp is not None and humidity is not None:
            scenario = {"temperature": temp, "humidity": humidity,
                        "label": "Custom"}
        else:
            scenario = FAKE_SCENARIOS[sent % len(FAKE_SCENARIOS)]

        payload = json.dumps({
            "device_id":   device_id,
            "timestamp":   int(time.time()),
            "temperature": scenario["temperature"],
            "humidity":    scenario["humidity"],
            "unit":        "C"
        })

        client.publish(topic, payload, qos=0)
        print(f"[FAKE] Msg #{sent+1} | {scenario['label']} | "
              f"temp={scenario['temperature']} | humidity={scenario['humidity']}")

        sent += 1
        time.sleep(2)

    client.loop_stop()
    client.disconnect()
    print("\n[FAKE] Attack simulation complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fake Sensor Data Simulator")
    parser.add_argument("--broker",    default=cfg.BROKER_HOST)
    parser.add_argument("--port",      type=int, default=cfg.BROKER_PORT)
    parser.add_argument("--temp",      type=float, default=None,
                        help="Fixed fake temperature value")
    parser.add_argument("--humidity",  type=float, default=None,
                        help="Fixed fake humidity value")
    parser.add_argument("--count",     type=int, default=8,
                        help="Number of messages (0 = infinite)")
    parser.add_argument("--device-id", default="pico-001",
                        help="Use a known device ID to bypass auth check")
    args = parser.parse_args()
    run(args.broker, args.port, args.temp, args.humidity,
        args.count, args.device_id)
