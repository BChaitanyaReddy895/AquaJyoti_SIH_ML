# AquaJyoti Raspberry Pi Deployment - ONE SHOT COMMANDS

## Your WiFi Configuration
- **SSID:** chaitu
- **Password:** chaitu895@

---

## STEP 1: From Your Windows PC - Transfer Files to Pi

First, connect to Pi via SSH (Pi must be on same network temporarily):

```powershell
# Find Pi IP (if Pi has monitor, run 'hostname -I' on Pi)
# Or scan network: nmap -sn 192.168.1.0/24

# SSH to Pi (default password: raspberry or your password)
ssh aquajyoti@<PI_IP_ADDRESS>
```

**OR use SCP to copy files:**
```powershell
# From your Windows PC (in SIHML\SIHML folder):
cd C:\Users\VERRIL\Desktop\microscope\SIHML\SIHML

# Copy all required files to Pi
scp flask_server_pi_production.py aquajyoti@<PI_IP>:/home/aquajyoti/Desktop/aqua_jyoti/
scp aquajyoti-flask.service aquajyoti@<PI_IP>:/home/aquajyoti/Desktop/aqua_jyoti/
scp pi_complete_setup.sh aquajyoti@<PI_IP>:/home/aquajyoti/Desktop/aqua_jyoti/
```

---

## STEP 2: On the Raspberry Pi - Run This ONE SHOT Command

SSH into Pi and run:

```bash
# Make script executable and run it
chmod +x /home/aquajyoti/Desktop/aqua_jyoti/pi_complete_setup.sh
sudo /home/aquajyoti/Desktop/aqua_jyoti/pi_complete_setup.sh
```

**OR copy-paste this entire block directly into Pi terminal:**

```bash
#!/bin/bash
# ===========================================
# AQUAJYOTI COMPLETE RASPBERRY PI SETUP
# ONE SHOT - WiFi + Auto-start + Everything
# ===========================================

echo "=========================================="
echo "AquaJyoti Complete Pi Setup"
echo "=========================================="

# Variables - YOUR WIFI CONFIG
WIFI_SSID="chaitu"
WIFI_PASSWORD="chaitu895@"
PI_USER="aquajyoti"
WORK_DIR="/home/aquajyoti/Desktop/aqua_jyoti"

# ===========================================
# 1. PERMANENT WIFI FIX using NetworkManager
# ===========================================
echo ""
echo "[1/6] Configuring WiFi permanently..."

# Delete any existing connection with same name
sudo nmcli connection delete "$WIFI_SSID" 2>/dev/null || true

# Create new connection with auto-connect
sudo nmcli connection add \
    type wifi \
    con-name "$WIFI_SSID" \
    ifname wlan0 \
    ssid "$WIFI_SSID" \
    wifi-sec.key-mgmt wpa-psk \
    wifi-sec.psk "$WIFI_PASSWORD" \
    connection.autoconnect yes \
    connection.autoconnect-priority 100

# Activate the connection now
sudo nmcli connection up "$WIFI_SSID"

echo "[OK] WiFi '$WIFI_SSID' configured for auto-connect"

# ===========================================
# 2. BACKUP: Also add to wpa_supplicant (belt + suspenders)
# ===========================================
echo ""
echo "[2/6] Adding backup WiFi config to wpa_supplicant..."

sudo tee -a /etc/wpa_supplicant/wpa_supplicant.conf > /dev/null << EOF

network={
    ssid="$WIFI_SSID"
    psk="$WIFI_PASSWORD"
    key_mgmt=WPA-PSK
    priority=100
}
EOF

# Restart wpa_supplicant
sudo systemctl restart wpa_supplicant 2>/dev/null || true

echo "[OK] wpa_supplicant configured"

# ===========================================
# 3. Create work directory
# ===========================================
echo ""
echo "[3/6] Setting up work directory..."

mkdir -p "$WORK_DIR"
mkdir -p "$WORK_DIR/captures"
mkdir -p "$WORK_DIR/saved_models"

# Set permissions
sudo chown -R $PI_USER:$PI_USER "$WORK_DIR"

echo "[OK] Directory structure created"

# ===========================================
# 4. Install systemd service
# ===========================================
echo ""
echo "[4/6] Installing systemd service..."

# Create the service file
sudo tee /etc/systemd/system/aquajyoti-flask.service > /dev/null << 'EOF'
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
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable aquajyoti-flask.service

# Start the service now
sudo systemctl restart aquajyoti-flask.service

echo "[OK] Service installed and started"

# ===========================================
# 5. Install Python dependencies
# ===========================================
echo ""
echo "[5/6] Installing Python dependencies..."

pip3 install flask flask-cors opencv-python-headless numpy picamera2 --break-system-packages 2>/dev/null || \
pip3 install flask flask-cors opencv-python-headless numpy picamera2

echo "[OK] Python packages installed"

# ===========================================
# 6. Network configuration for reliability
# ===========================================
echo ""
echo "[6/6] Optimizing network settings..."

# Disable WiFi power management (prevents disconnects)
sudo iw wlan0 set power_save off 2>/dev/null || true

# Make power save disable permanent
sudo tee /etc/NetworkManager/conf.d/default-wifi-powersave-on.conf > /dev/null << EOF
[connection]
wifi.powersave = 2
EOF

# Restart NetworkManager to apply
sudo systemctl restart NetworkManager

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
echo "  Status: $(nmcli -t -f GENERAL.STATE dev show wlan0 | cut -d: -f2)"
echo "  IP Address: $(hostname -I | awk '{print $1}')"
echo ""
echo "Service Status:"
sudo systemctl status aquajyoti-flask.service --no-pager -l | head -10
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
```

---

## STEP 3: Verify Everything is Working

```bash
# Check WiFi is connected
nmcli dev status

# Check service is running
sudo systemctl status aquajyoti-flask

# Watch live logs
journalctl -u aquajyoti-flask -f

# Get Pi's IP address
hostname -I
```

---

## If WiFi Still Has Issues - Nuclear Option

Run these commands to completely reset and reconfigure WiFi:

```bash
# Stop NetworkManager
sudo systemctl stop NetworkManager

# Delete all WiFi connections
sudo rm -rf /etc/NetworkManager/system-connections/*

# Clear wpa_supplicant
sudo tee /etc/wpa_supplicant/wpa_supplicant.conf > /dev/null << EOF
ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev
update_config=1
country=IN

network={
    ssid="chaitu"
    psk="chaitu895@"
    key_mgmt=WPA-PSK
    priority=100
}
EOF

# Restart everything
sudo systemctl start NetworkManager
sudo nmcli device wifi connect "chaitu" password "chaitu895@"

# Verify
nmcli dev status
```

---

## Quick Reference

| What | Command |
|------|---------|
| Check WiFi status | `nmcli dev status` |
| Connect to WiFi | `nmcli device wifi connect "chaitu" password "chaitu895@"` |
| List saved networks | `nmcli connection show` |
| Check service | `sudo systemctl status aquajyoti-flask` |
| Restart service | `sudo systemctl restart aquajyoti-flask` |
| View logs | `journalctl -u aquajyoti-flask -f` |
| Get IP | `hostname -I` |
| Reboot | `sudo reboot` |
