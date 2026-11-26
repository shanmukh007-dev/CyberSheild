# ================================================================
#  firmware/sensor.py
#  Raspberry Pi Pico W — DHT11 Sensor Driver
#  MicroPython
# ================================================================
import dht
import machine
import json
import time


class DHT11Sensor:
    """
    Wraps the MicroPython dht library for the DHT11 sensor.
    Returns readings as a JSON-serialisable dictionary.
    """

    def __init__(self, pin: int, device_id: str):
        self._pin       = machine.Pin(pin, machine.Pin.IN, machine.Pin.PULL_UP)
        self._sensor    = dht.DHT11(self._pin)
        self._device_id = device_id

    def read(self) -> dict | None:
        """
        Trigger a measurement and return a dict.
        Returns None if the sensor read fails.
        """
        try:
            self._sensor.measure()
            temperature = self._sensor.temperature()   # °C
            humidity    = self._sensor.humidity()       # %

            return {
                "device_id":   self._device_id,
                "timestamp":   time.time(),             # epoch seconds (UTC)
                "temperature": temperature,
                "humidity":    humidity,
                "unit":        "C"
            }

        except OSError as e:
            print(f"[SENSOR] Read error: {e}")
            return None

    def read_json(self) -> str | None:
        """
        Return the sensor reading serialised as a JSON string.
        Returns None if the read fails.
        """
        data = self.read()
        if data is not None:
            return json.dumps(data)
        return None
