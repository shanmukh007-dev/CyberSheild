#!/usr/bin/env bash
# ================================================================
#  broker/setup_broker.sh
#  Run this script ONCE to create all Mosquitto users and
#  copy config files to the correct system locations.
#  Usage: sudo bash broker/setup_broker.sh
# ================================================================

set -e

echo "=== IoT Cyberattack Detection - Mosquitto Setup ==="

# ── Create password file ──────────────────────────────────────
echo ""
echo "Creating MQTT user accounts..."
echo "You will be prompted to set a password for each user."
echo ""

mosquitto_passwd -c broker/passwd pico_sensor
mosquitto_passwd    broker/passwd detection_engine
mosquitto_passwd    broker/passwd nodered_dashboard
mosquitto_passwd    broker/passwd attacker_sim

echo ""
echo "Password file created at: broker/passwd"

# ── Copy config files ─────────────────────────────────────────
echo "Copying config files..."
sudo cp broker/mosquitto.conf /etc/mosquitto/mosquitto.conf
sudo cp broker/passwd         /etc/mosquitto/passwd
sudo cp broker/acl.conf       /etc/mosquitto/acl.conf

# ── Create log directory ──────────────────────────────────────
sudo mkdir -p /var/log/mosquitto
sudo chown mosquitto:mosquitto /var/log/mosquitto 2>/dev/null || true

# ── Restart Mosquitto ─────────────────────────────────────────
echo "Restarting Mosquitto..."
sudo systemctl restart mosquitto
sudo systemctl enable  mosquitto

echo ""
echo "=== Mosquitto setup complete ==="
echo "Broker running on: localhost:1883"
echo "Test with: mosquitto_sub -h localhost -u detection_engine -P <password> -t 'sensors/#' -v"
