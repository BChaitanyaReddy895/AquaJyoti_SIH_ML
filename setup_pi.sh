#!/bin/bash
# AquaJyoti Raspberry Pi Setup Script
# Run this once to configure the Pi for headless operation
# 
# This script:
# 1. Creates the aquajyoti directory
# 2. Copies flask_server_pi_production.py (which handles WiFi + server)
# 3. Installs systemd service for auto-start on boot

echo "=================================="
echo "AquaJyoti Pi Setup"
echo "=================================="

# Create directory
mkdir -p /home/pi/aquajyoti

# Copy the Flask server (handles WiFi auto-connect + detection server)
echo "Copying flask_server_pi_production.py..."
cp flask_server_pi_production.py /home/pi/aquajyoti/

# Copy ML models if they exist
if [ -d "saved_models" ]; then
    echo "Copying ML models..."
    cp -r saved_models /home/pi/aquajyoti/
fi

# Make executable
chmod +x /home/pi/aquajyoti/flask_server_pi_production.py

# Install systemd service
echo "Installing systemd service..."
sudo cp aquajyoti-flask.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable aquajyoti-flask.service
sudo systemctl start aquajyoti-flask.service

echo ""
echo "=================================="
echo "Setup Complete!"
echo "=================================="
echo ""
echo "The Pi will now:"
echo "  1. Auto-connect to configured WiFi networks on boot"
echo "  2. Broadcast its IP address for app discovery"
echo "  3. Start the detection server automatically"
echo ""
echo "IMPORTANT: Configure your WiFi networks!"
echo "Edit: /home/pi/aquajyoti/flask_server_pi_production.py"
echo "Find WIFI_NETWORKS and add your networks:"
echo ""
echo '  WIFI_NETWORKS = ['
echo '      {"ssid": "YourHomeWiFi", "password": "YourPassword"},'
echo '      {"ssid": "YourHotspot", "password": "HotspotPassword"},'
echo '  ]'
echo ""
echo "Useful commands:"
echo "  Check status:  sudo systemctl status aquajyoti-flask"
echo "  View logs:     journalctl -u aquajyoti-flask -f"
echo "  Restart:       sudo systemctl restart aquajyoti-flask"
echo "  Get IP:        hostname -I"
echo ""
