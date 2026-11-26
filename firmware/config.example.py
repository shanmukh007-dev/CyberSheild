# ================================================================
#  firmware/config.example.py
#  Raspberry Pi Pico W — Configuration Template
#  Copy to firmware/config.py and fill in your credentials
# ================================================================

# ── Wi-Fi credentials ─────────────────────────────────────────
WIFI_SSID     = "YOUR_WIFI_SSID"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

# ── MQTT broker ───────────────────────────────────────────────
#    Replace with the IP of the machine running Mosquitto
MQTT_BROKER   = "192.168.1.100"
MQTT_PORT     = 1883
MQTT_USERNAME = "pico_sensor"
MQTT_PASSWORD = "YOUR_PICO_PASSWORD"

# ── Device identity ───────────────────────────────────────────
#    Must match an entry in the detection engine whitelist
DEVICE_ID     = "pico-001"

# ── MQTT topics ───────────────────────────────────────────────
TOPIC_TEMP    = "sensors/home/temperature"
TOPIC_HUMID   = "sensors/home/humidity"
TOPIC_STATUS  = "sensors/home/status"

# ── Sensor settings ───────────────────────────────────────────
DHT_PIN       = 14          # GPIO pin number connected to DHT11 DATA (pin 19)
PUBLISH_INTERVAL_MS = 5000  # Publish every 5 seconds (5000 ms)

# ── Reconnection settings ─────────────────────────────────────
WIFI_RETRY_COUNT   = 10
MQTT_RETRY_COUNT   = 5
RETRY_DELAY_MS     = 2000

