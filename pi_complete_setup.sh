#!/bin/bash
# ===========================================
# AQUAJYOTI COMPLETE RASPBERRY PI SETUP
# ONE SHOT - WiFi + Auto-start + Everything
# Run: sudo ./pi_complete_setup.sh
# ===========================================

set -e  # Exit on error

echo "=========================================="
echo "AquaJyoti Complete Pi Setup"
echo "=========================================="

# Variables - YOUR WIFI CONFIG
WIFI_SSID="Verril's iPhone"
WIFI_PASSWORD="Veru@2005"
PI_USER="aquajyoti"
WORK_DIR="/home/aquajyoti/Desktop/aqua_jyoti"

# ===========================================
# 1. PERMANENT WIFI FIX using NetworkManager
# ===========================================
echo ""
echo "[1/6] Configuring WiFi permanently..."

# Delete any existing connection with same name
nmcli connection delete "$WIFI_SSID" 2>/dev/null || true

# Create new connection with auto-connect
nmcli connection add \
    type wifi \
    con-name "$WIFI_SSID" \
    ifname wlan0 \
    ssid "$WIFI_SSID" \
    wifi-sec.key-mgmt wpa-psk \
    wifi-sec.psk "$WIFI_PASSWORD" \
    connection.autoconnect yes \
    connection.autoconnect-priority 100

# Activate the connection now
nmcli connection up "$WIFI_SSID" || true

echo "[OK] WiFi '$WIFI_SSID' configured for auto-connect"

# ===========================================
# 2. BACKUP: Also add to wpa_supplicant
# ===========================================
echo ""
echo "[2/6] Adding backup WiFi config to wpa_supplicant..."

# Check if already exists
if ! grep -q "ssid=\"$WIFI_SSID\"" /etc/wpa_supplicant/wpa_supplicant.conf 2>/dev/null; then
    tee -a /etc/wpa_supplicant/wpa_supplicant.conf > /dev/null << EOF

network={
    ssid="$WIFI_SSID"
    psk="$WIFI_PASSWORD"
    key_mgmt=WPA-PSK
    priority=100
}
EOF
    echo "[OK] Added to wpa_supplicant"
else
    echo "[OK] Already in wpa_supplicant"
fi

# ===========================================
# 3. Create work directory
# ===========================================
echo ""
echo "[3/6] Setting up work directory..."

mkdir -p "$WORK_DIR"
mkdir -p "$WORK_DIR/captures"
mkdir -p "$WORK_DIR/saved_models"
mkdir -p "$WORK_DIR/hybrid_models"

# Set permissions
chown -R $PI_USER:$PI_USER "$WORK_DIR"

echo "[OK] Directory structure created"

# ===========================================
# 4. Install systemd service
# ===========================================
echo ""
echo "[4/6] Installing systemd service..."

# Create the service file
tee /etc/systemd/system/aquajyoti-flask.service > /dev/null << 'EOF'
[Unit]
Description=AquaJyoti Microplastics Detection Server with WiFi Auto-Connect
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
Type=simple
ExecStartPre=/bin/sleep 15
ExecStart=/usr/bin/python3 /home/aquajyoti/Desktop/aqua_jyoti/flask_server_pi_production.py
WorkingDirectory=/home/aquajyoti/Desktop/aqua_jyoti
StandardOutput=journal
StandardError=journal
Restart=always
RestartSec=5
User=aquajyoti
Environment=PYTHONUNBUFFERED=1
Environment=DISPLAY=:0

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
systemctl daemon-reload

# Enable service to start on boot
systemctl enable aquajyoti-flask.service

# Start/restart the service
systemctl restart aquajyoti-flask.service || systemctl start aquajyoti-flask.service

echo "[OK] Service installed and started"

# ===========================================
# 5. Install Python dependencies
# ===========================================
echo ""
echo "[5/6] Installing Python dependencies..."

pip3 install flask flask-cors opencv-python-headless numpy --break-system-packages 2>/dev/null || \
pip3 install flask flask-cors opencv-python-headless numpy || true

# Try to install picamera2 (might already be installed on Pi OS)
pip3 install picamera2 --break-system-packages 2>/dev/null || \
pip3 install picamera2 2>/dev/null || true

echo "[OK] Python packages installed"

# ===========================================
# 6. Network configuration for reliability
# ===========================================
echo ""
echo "[6/6] Optimizing network settings..."

# Disable WiFi power management (prevents disconnects)
iw wlan0 set power_save off 2>/dev/null || true

# Make power save disable permanent
mkdir -p /etc/NetworkManager/conf.d
tee /etc/NetworkManager/conf.d/default-wifi-powersave-on.conf > /dev/null << EOF
[connection]
wifi.powersave = 2
EOF

# Also add to rc.local for older systems
if [ -f /etc/rc.local ]; then
    if ! grep -q "iw wlan0 set power_save off" /etc/rc.local; then
        sed -i '/^exit 0/i iw wlan0 set power_save off' /etc/rc.local
    fi
fi

# Restart NetworkManager to apply
systemctl restart NetworkManager 2>/dev/null || true

echo "[OK] Network optimized"

# ===========================================
# DONE - Show status
# ===========================================
echo ""
echo "=========================================="
echo "SETUP COMPLETE!"
echo "=========================================="
echo ""
echo "WiFi Configuration:"
echo "  SSID: $WIFI_SSID"
WIFI_STATUS=$(nmcli -t -f GENERAL.STATE dev show wlan0 2>/dev/null | cut -d: -f2 || echo "unknown")
echo "  Status: $WIFI_STATUS"
IP_ADDR=$(hostname -I | awk '{print $1}')
echo "  IP Address: $IP_ADDR"
echo ""
echo "Service Status:"
systemctl status aquajyoti-flask.service --no-pager -l 2>/dev/null | head -10 || echo "Service starting..."
echo ""
echo "=========================================="
echo "USEFUL COMMANDS:"
echo "=========================================="
echo "  Check service:  sudo systemctl status aquajyoti-flask"
echo "  View logs:      journalctl -u aquajyoti-flask -f"
echo "  Restart:        sudo systemctl restart aquajyoti-flask"
echo "  Check WiFi:     nmcli dev wifi list"
echo "  Check IP:       hostname -I"
echo ""
echo "The Pi will now AUTO-CONNECT to '$WIFI_SSID' on every boot!"
echo "=========================================="
