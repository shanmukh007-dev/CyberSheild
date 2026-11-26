# ================================================================
#  attack_simulator/flood_attack.py
#  DEMO: MQTT Flood / DoS Attack
#
#  Publishes messages as fast as possible to exceed the
#  100 msg/s threshold and trigger the FloodDetector.
#
#  Usage:
#    python attack_simulator/flood_attack.py
#    python attack_simulator/flood_attack.py --rate 200 --duration 15
# ================================================================
import json
import time
import sys
import os
import argparse
import threading

import paho.mqtt.client as mqtt

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from detection_engine import config as cfg

_stop_event = threading.Event()


def _publish_loop(client: mqtt.Client, topic: str,
                  target_rate: int, duration: int):
    """Send messages at target_rate per second for `duration` seconds."""
    interval  = 1.0 / target_rate
    deadline  = time.monotonic() + duration
    count     = 0
    errors    = 0

    print(f"[FLOOD] Flooding {topic} at ~{target_rate} msg/s for {duration}s...")

    while time.monotonic() < deadline and not _stop_event.is_set():
        payload = json.dumps({
            "device_id":   "pico-001",
            "timestamp":   int(time.time()),
            "temperature": 25.0,
            "humidity":    50.0,
            "unit":        "C"
        })
        result = client.publish(topic, payload, qos=0)
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            count += 1
        else:
            errors += 1

        # Throttle to approximately target_rate
        time.sleep(interval)

        # Print progress every second
        if count % target_rate == 0:
            elapsed = duration - (deadline - time.monotonic())
            print(f"[FLOOD] Sent {count} msgs | {elapsed:.1f}s elapsed | "
                  f"errors: {errors}")

    return count, errors


def run(broker: str, port: int, rate: int, duration: int):

    print(f"\n{'='*55}")
    print(f"  ⚠  DEMO: MQTT Flood Attack")
    print(f"  Target rate : {rate} msg/s (threshold: {cfg.FLOOD_THRESHOLD})")
    print(f"  Duration    : {duration}s")
    print(f"  Broker      : {broker}:{port}")
    print(f"{'='*55}\n")

    # paho-mqtt 1.6.1 compatible — no CallbackAPIVersion
    client = mqtt.Client(client_id="flood_attacker")
    client.username_pw_set("attacker_sim", "attacker_pass_2024")

    try:
        client.connect(broker, port)
        client.loop_start()
        time.sleep(0.3)   # let the connect settle
    except Exception as e:
        print(f"[ERROR] Cannot connect: {e}")
        sys.exit(1)

    topic = "sensors/home/temperature"

    try:
        total, errors = _publish_loop(client, topic, rate, duration)
    except KeyboardInterrupt:
        _stop_event.set()
        total, errors = 0, 0

    client.loop_stop()
    client.disconnect()
    print(f"\n[FLOOD] Done. Total messages sent: {total} | Errors: {errors}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MQTT Flood Attack Simulator")
    parser.add_argument("--broker",   default=cfg.BROKER_HOST)
    parser.add_argument("--port",     type=int, default=cfg.BROKER_PORT)
    parser.add_argument("--rate",     type=int, default=150,
                        help="Target messages per second (default: 150)")
    parser.add_argument("--duration", type=int, default=10,
                        help="Attack duration in seconds (default: 10)")
    args = parser.parse_args()
    run(args.broker, args.port, args.rate, args.duration)
