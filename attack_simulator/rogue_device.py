# ================================================================
#  attack_simulator/rogue_device.py
#  DEMO: Unauthorized Device Attack
#
#  Simulates a rogue IoT device connecting with an unknown device_id
#  and publishing sensor data, triggering the AuthGuard module.
#
#  Usage:
#    python attack_simulator/rogue_device.py
# ================================================================
import json
import time
import sys
import os
import argparse

import paho.mqtt.client as mqtt

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from detection_engine import config as cfg

# ── Attack parameters (override via CLI flags) ────────────────
DEFAULT_ROGUE_ID    = "rogue-device-99"
DEFAULT_BROKER      = cfg.BROKER_HOST
DEFAULT_PORT        = cfg.BROKER_PORT
DEFAULT_INTERVAL_S  = 3          # seconds between messages
DEFAULT_COUNT       = 10         # number of messages to send (0 = infinite)


def run(device_id: str, broker: str, port: int,
        interval: float, count: int):

    print(f"\n{'='*55}")
    print(f"  ⚠  DEMO: Unauthorized Device Attack")
    print(f"  Rogue Device ID : {device_id}")
    print(f"  Broker          : {broker}:{port}")
    print(f"  Messages        : {'∞' if count == 0 else count}")
    print(f"{'='*55}\n")

    # paho-mqtt 1.6.1 compatible — no CallbackAPIVersion
    client = mqtt.Client(client_id=device_id)
    # Use the attacker_sim credentials defined in broker/acl.conf
    client.username_pw_set("attacker_sim", "attacker_pass_2024")

    try:
        client.connect(broker, port)
        client.loop_start()
    except Exception as e:
        print(f"[ERROR] Cannot connect: {e}")
        sys.exit(1)

    sent = 0
    while count == 0 or sent < count:
        payload = json.dumps({
            "device_id":   device_id,
            "timestamp":   int(time.time()),
            "temperature": 25.0,
            "humidity":    50.0,
            "unit":        "C"
        })
        result = client.publish(cfg.TOPIC_SUBSCRIBE.rstrip("#") + "temperature",
                                payload, qos=0)
        print(f"[ROGUE] Published msg #{sent + 1}: device_id={device_id}")
        sent += 1
        time.sleep(interval)

    client.loop_stop()
    client.disconnect()
    print("\n[ROGUE] Attack simulation complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rogue Device Attack Simulator")
    parser.add_argument("--device-id", default=DEFAULT_ROGUE_ID)
    parser.add_argument("--broker",    default=DEFAULT_BROKER)
    parser.add_argument("--port",      type=int, default=DEFAULT_PORT)
    parser.add_argument("--interval",  type=float, default=DEFAULT_INTERVAL_S)
    parser.add_argument("--count",     type=int, default=DEFAULT_COUNT,
                        help="Number of messages (0 = infinite)")
    args = parser.parse_args()
    run(args.device_id, args.broker, args.port, args.interval, args.count)
