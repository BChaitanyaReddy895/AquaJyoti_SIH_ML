# AquaJyoti Raspberry Pi Setup Guide

## For Headless Pi (No Monitor/Keyboard)

Since the Pi is enclosed in the device, this guide shows how to set it up for auto WiFi connect and auto-start the detection server.

---

## Files Overview

All files are in the `SIHML` directory:

| File | Purpose |
|------|---------|
| `flask_server_pi_production.py` | Main server with WiFi auto-connect + detection |
| `aquajyoti-flask.service` | Systemd service for auto-start on boot |
| `setup_pi.sh` | One-time setup script |

---

## Initial Setup (One-time, requires monitor)

### 1. Configure WiFi Networks

Edit `flask_server_pi_production.py` and find the `WIFI_NETWORKS` section near the top:

```python
WIFI_NETWORKS = [
    {"ssid": "YourHomeWiFi", "password": "YourHomePassword"},
    {"ssid": "YourMobileHotspot", "password": "HotspotPassword"},
    # Add as many networks as needed
]
```

Add all WiFi networks you'll use (home, school, mobile hotspot, etc.)

### 2. Copy Files to Pi

Transfer these files to the Pi:
- `flask_server_pi_production.py`
- `aquajyoti-flask.service`
- `setup_pi.sh`
- `saved_models/` folder (if you have trained models)

### 3. Run Setup Script

```bash
cd /path/to/files
chmod +x setup_pi.sh
./setup_pi.sh
```

This will:
- Create `/home/pi/aquajyoti/` directory
- Copy the Flask server
- Install and enable the systemd service
- Start the server

### 4. Verify It's Working

```bash
# Check service status
sudo systemctl status aquajyoti-flask

# View live logs
journalctl -u aquajyoti-flask -f

# Check IP address
hostname -I
```

---

## How It Works

1. **Pi boots up** → systemd starts `aquajyoti-flask.service`
2. **WiFi Connect** → Server tries each network in `WIFI_NETWORKS`
3. **IP Broadcast** → Broadcasts IP on UDP port 7124 every 3 seconds
4. **Flask Server** → Runs on port 7123 for detection API
5. **App Discovery** → AquaJyoti app scans network and finds Pi automatically

---

## Using with Mobile Hotspot

The easiest way to use AquaJyoti in the field:

1. **Add your phone's hotspot** to WIFI_NETWORKS
2. **Turn on hotspot** on your phone
3. **Power on Pi** - it will auto-connect to your hotspot
4. **Open AquaJyoti app** - it will find the Pi automatically

### Setting Up Hotspot on Your Phone

**Android:**
- Settings → Network → Hotspot & Tethering
- Note the name and password

**iPhone:**
- Settings → Personal Hotspot
- Note the name and password

Add these to the WIFI_NETWORKS list.

---

## Troubleshooting

### Pi Not Connecting to WiFi

1. Check if the WiFi name/password is correct in `flask_server_pi_production.py`
2. Make sure the WiFi network is in range
3. Check logs: `journalctl -u aquajyoti-flask -f`

### App Can't Find Pi

1. Ensure phone and Pi are on same WiFi/hotspot
2. Try "Scan Network" button in the app
3. Check if Flask server is running: `curl http://<PI_IP>:7123/api/health`

### Manual IP Entry

If auto-discovery doesn't work:
1. SSH into Pi: `ssh pi@<PI_IP>`
2. Get IP: `hostname -I`
3. Enter IP manually in the app

---

## File Locations (After Setup)

| File | Location | Purpose |
|------|----------|---------|
| flask_server_pi_production.py | /home/pi/aquajyoti/ | Server + WiFi auto-connect |
| aquajyoti-flask.service | /etc/systemd/system/ | Systemd service |

---

## Useful Commands

```bash
# Restart service
sudo systemctl restart aquajyoti-flask

# Stop service
sudo systemctl stop aquajyoti-flask

# Check status
sudo systemctl status aquajyoti-flask

# View logs
journalctl -u aquajyoti-flask -f

# Check WiFi connection
iwgetid

# Get IP address
hostname -I

# Test Flask server
curl http://localhost:7123/api/health
```

---

## Network Ports

| Port | Protocol | Purpose |
|------|----------|---------|
| 7123 | HTTP | Flask API server |
| 7124 | UDP | IP broadcast for discovery |

---

## Adding New WiFi Networks Without Monitor

### Option 1: Via SSH (if connected to any network)
```bash
ssh pi@<current_ip>
nano /home/pi/aquajyoti/flask_server_pi_production.py
# Find WIFI_NETWORKS and add new network
# Save and exit
sudo systemctl restart aquajyoti-flask
```

### Option 2: Via SD Card
1. Remove SD card from Pi
2. Mount on computer
3. Edit `/home/pi/aquajyoti/flask_server_pi_production.py`
4. Find `WIFI_NETWORKS` and add your network
5. Put SD card back in Pi and boot

### Option 3: Pre-configure Multiple Networks
Add all possible networks you might use (home, school, hotspots) before sealing the device.

# Get IP address
hostname -I

# Test Flask server
curl http://localhost:7123/api/health
```

---

## Network Ports

| Port | Protocol | Purpose |
|------|----------|---------|
| 7123 | HTTP | Flask API server |
| 7124 | UDP | IP broadcast for discovery |

---

## Adding New WiFi Networks Without Monitor

If you need to add a new WiFi network but can't access the Pi:

### Option 1: Via SSH (if connected to any network)
```bash
ssh pi@<current_ip>
nano /home/pi/aquajyoti/auto_wifi_connect.py
# Add new network, save, restart service
sudo systemctl restart aquajyoti
```

### Option 2: Via SD Card
1. Remove SD card from Pi
2. Mount on computer
3. Edit `/home/pi/aquajyoti/auto_wifi_connect.py`
4. Put SD card back in Pi and boot

### Option 3: Pre-configure Multiple Networks
Add all possible networks you might use (home, school, hotspots) before sealing the device.
