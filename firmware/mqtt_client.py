# ================================================================
#  firmware/mqtt_client.py
#  Raspberry Pi Pico W — MQTT Client Wrapper
#  MicroPython — uses umqtt.simple
# ================================================================
import time
from umqtt.simple import MQTTClient
import config


class PicoMQTTClient:
    """
    Wraps umqtt.simple with auto-reconnect and credential support.
    """

    def __init__(self):
        self._client = None
        self._connected = False

    # ── Connect ──────────────────────────────────────────────
    def connect(self) -> bool:
        """
        Attempt to connect to the MQTT broker.
        Returns True on success, False on failure.
        """
        try:
            self._client = MQTTClient(
                client_id = config.DEVICE_ID,
                server    = config.MQTT_BROKER,
                port      = config.MQTT_PORT,
                user      = config.MQTT_USERNAME,
                password  = config.MQTT_PASSWORD,
                keepalive = 60
            )
            self._client.connect()
            self._connected = True
            print(f"[MQTT] Connected to {config.MQTT_BROKER}:{config.MQTT_PORT}")
            return True

        except Exception as e:
            print(f"[MQTT] Connection failed: {e}")
            self._connected = False
            return False

    # ── Publish ───────────────────────────────────────────────
    def publish(self, topic: str, payload: str, qos: int = 0) -> bool:
        """
        Publish a message. Attempts reconnect if disconnected.
        Returns True on success.
        """
        if not self._connected:
            print("[MQTT] Not connected — attempting reconnect...")
            if not self.connect():
                return False

        try:
            self._client.publish(topic, payload, qos=qos)
            print(f"[MQTT] Published → {topic}: {payload}")
            return True

        except Exception as e:
            print(f"[MQTT] Publish error: {e}")
            self._connected = False
            return False

    # ── Disconnect ────────────────────────────────────────────
    def disconnect(self):
        if self._client and self._connected:
            try:
                self._client.disconnect()
            except Exception:
                pass
        self._connected = False
        print("[MQTT] Disconnected.")

    # ── Properties ────────────────────────────────────────────
    @property
    def is_connected(self) -> bool:
        return self._connected
