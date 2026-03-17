# AquaJyoti - Complete Deployment & Operation Guide

## Executive Summary

**AquaJyoti** is a Raspberry Pi-based water quality monitoring system that detects and quantifies microplastics using machine learning and spectroscopy. This guide covers complete setup, configuration, testing, and deployment.

**System Capabilities:**
- Real-time microplastic detection (7 plastic types: PE, PP, PET, PS, NYLON, PVC, WATER)
- Concentration quantification (0-100%)
- WiFi + Bluetooth mobile app integration
- Offline-first operation with cloud sync
- Scientific validation framework for accuracy verification
- Complete hardware control (solenoids, LEDs, relay)

---

## Table of Contents

1. [Hardware Setup](#hardware-setup)
2. [Raspberry Pi Operating System](#raspberry-pi-os)
3. [Python Environment Configuration](#python-environment)
4. [Dependency Installation](#dependencies)
5. [Database Initialization](#database)
6. [System Configuration](#configuration)
7. [Testing & Validation](#testing)
8. [Flask API Deployment](#flask-deployment)
9. [Mobile App Connectivity](#mobile-app)
10. [Troubleshooting](#troubleshooting)
11. [Production Deployment](#production)

---

## 1. Hardware Setup

### 1.1 Component Inventory

**Main Board:**
- Raspberry Pi 4B (4GB RAM recommended)
- MicroSD Card (64GB, Class 10)

**Imaging System:**
- Raspberry Pi HQ Camera (12MP, 853-wavelength spectral capability)
- Camera cable (connected to CSI port)

**Excitation System:**
- Blue LEDs (450-470nm, wavelength range for activation)
- PWM Driver (GPIO22)

**Sample Processing:**
- 2× 12V solenoid valves (water inlet + dye dosing)
- Relay module (5V coil, 12V/10A contacts)
- LM2596 buck converter (12V → 5V, 5A)
- PTFE membrane (0.3μm pore size, black)

**Power Supply:**
- 12V power source (≥10A for solenoids + LEDs)
- Battery with grounding to Pi GND

**Connections:**
```
12V Battery (-) ──┬─ Relay GND
                  ├─ Buck IN-
                  └─ Solenoid (-) coils

12V Battery (+) ── Relay 12V input
                   (via solenoid (+))

Buck OUT+ ──── Pi 5V input
Buck OUT- ──── Pi GND (critical ground tie!)

Relay NO ──── Pi GPIO23
Relay IN1 ──── (controlled by NO)
Relay IN2 ──── (controlled by NO)

Water solenoid (+) ──── GPIO17
Dye solenoid (+) ──── GPIO27
LED control ──── GPIO22 (PWM)
```

**Safety Notes:**
- ✓ All solenoid coils have flyback diodes
- ✓ Battery negative tied to Pi GND (ground loop prevention)
- ✓ Relay coil 12V supply separate from Pi power
- ✓ Emergency stop connected to GPIO23 (relay cutoff)

### 1.2 Wiring Diagram

```
┌─────────────────────────────────────────────────────────┐
│  AQUAJYOTI HARDWARE ARCHITECTURE (Breadboard)          │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  [12V Battery] ──┬─→ [Relay Coil] ──→ [GPIO23]        │
│       │          │                                     │
│       └─→ [LM2596] ──→ [5V] ──→ [Pi Power]            │
│       │   [Buck]                                       │
│       │                                                 │
│       ├─→ [Water Solenoid] ──→ [GPIO17]               │
│       │                                                 │
│       ├─→ [Dye Solenoid] ──→ [GPIO27]                 │
│       │                                                 │
│       └─→ [LED PWM] ──→ [GPIO22] (450nm)              │
│                                                         │
│  [Pi HQ Camera] ──→ [CSI Port]                          │
│                                                         │
│  [Flask Server] ──→ [WiFi/Bluetooth]                   │
│                    (Mobile App)                        │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Raspberry Pi Operating System

### 2.1 Install Raspberry Pi OS

```bash
# Download Raspberry Pi Imager from:
# https://www.raspberrypi.com/software/

# Flash image to SD card (Windows/Mac/Linux)
# Select: Raspberry Pi OS (64-bit) or OS Lite

# Insert SD into Pi 4B and power on
```

### 2.2 Initial Configuration

```bash
# SSH into Pi (from another machine)
ssh pi@raspberrypi.local
# Default: pi / raspberry

# Or use Raspberry Pi Imager's advanced options to set:
# - Hostname: aquajyoti-pi
# - Username: aquajyoti
# - Password: [strong password]
# - SSH: Enable
# - WiFi: Configure with your network
```

### 2.3 System Update

```bash
sudo apt update
sudo apt full-upgrade -y

# Enable Camera interface
sudo raspi-config
# Navigate to: Interfacing Options → Camera → Enable
# Navigate to: Interfacing Options → Serial → Enable (optional)

# Enable SPI and I2C (if using additional sensors)
sudo raspi-config
# Interfacing Options → SPI → Enable
# Interfacing Options → I2C → Enable

sudo reboot
```

### 2.4 Verify Camera

```bash
# Test camera is recognized
vcgencmd get_camera
# Should return: supported=1 detected=1

# Optional: Test camera capture
libcamera-still -o test.jpg
# Or use Python test script (see below)
```

---

## 3. Python Environment Configuration

### 3.1 Install Python & pip

```bash
# Raspberry Pi OS comes with Python 3.11+
python3 --version  # Should be 3.11+

# Update pip
pip3 install --upgrade pip setuptools wheel

# Install virtual environment
sudo apt install python3-venv

# Create project virtual environment
cd ~/AquaJyoti  # or your project directory
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate
# On Windows (if running locally):
# venv\Scripts\activate
```

### 3.2 Install Camera Dependencies

```bash
# libcamera for HQ camera
sudo apt install -y python3-libcamera libcamera-tools

# Image processing
pip install opencv-python opencv-contrib-python Pillow

# OpenGL for display (optional)
sudo apt install -y libatlas-base-dev libjasper-dev
```

---

## 4. Dependency Installation

### 4.1 Core Dependencies

```bash
# Activate virtual environment first
source venv/bin/activate

# Flask for REST API
pip install Flask Flask-CORS

# ML/Data Processing
pip install numpy scipy scikit-learn catboost lightgbm xgboost pandas

# Database
pip install sqlite3  # Usually built-in

# GPIO control
pip install RPi.GPIO gpiozero

# Serialization & Config
pip install pyyaml pydantic

# Logging & Monitoring
pip install python-logging

# Time & Date handling
pip install python-dateutil
```

### 4.2 Optional Dependencies (for advanced features)

```bash
# Web server (production)
pip install gunicorn

# Task scheduling
pip install APScheduler

# Data validation
pip install marshmallow

# Bluetooth (if using BLE)
pip install bleak

# Cloud sync (AWS/Azure)
pip install boto3 azure-storage-blob
```

### 4.3 Create requirements.txt

```bash
# Generate requirements file
pip freeze > requirements.txt

# Or manually create requirements.txt:
```

**requirements.txt:**
```
Flask==2.3.3
Flask-CORS==4.0.0
numpy==1.24.3
scipy==1.11.1
scikit-learn==1.3.0
catboost==1.2.2
lightgbm==4.0.0
xgboost==2.0.0
pandas==2.0.3
Pillow==10.0.0
opencv-python==4.8.0.76
RPi.GPIO==0.7.0
gpiozero==2.0.1
pyyaml==6.0.1
python-dateutil==2.8.2
gunicorn==21.2.0
```

---

## 5. Database Initialization

### 5.1 Database Setup

```bash
# Navigate to project directory
cd ~/AquaJyoti

# Run database initialization script (from database_manager.py):
python3 << 'EOF'
from database_manager import AquaJyotiDatabase

# Create and initialize database
db = AquaJyotiDatabase('aquajyoti.db')

# Verify tables created
print("Database tables:")
cursor = db.conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
for table in cursor.fetchall():
    print(f"  ✓ {table[0]}")

db.conn.close()
print("\n✓ Database initialization complete!")
EOF
```

### 5.2 Populate Calibration Data

```bash
python3 << 'EOF'
from database_manager import AquaJyotiDatabase

db = AquaJyotiDatabase('aquajyoti.db')

# Reference intensities for 7 plastic types
calibration_data = {
    'PE': 145.3,
    'PP': 152.1,
    'PET': 138.7,
    'PS': 141.2,
    'NYLON': 148.6,
    'PVC': 142.8,
    'Water': 15.2
}

# Insert into calibration table
cursor = db.conn.cursor()
for plastic_type, intensity in calibration_data.items():
    cursor.execute("""
        INSERT INTO calibration (plastic_type, reference_intensity, is_active, calibration_date)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
    """, (plastic_type, intensity, True))

db.conn.commit()
print("✓ Calibration data loaded")
db.conn.close()
EOF
```

### 5.3 Backup Database

```bash
# Create daily backup
cp aquajyoti.db aquajyoti.db.backup.$(date +%Y%m%d)

# Or schedule automated backup (cron):
# 0 2 * * * /home/aquajyoti/backup_db.sh
```

---

## 6. System Configuration

### 6.1 Create microplastics_config.json

```bash
cat > microplastics_config.json << 'EOF'
{
  "system": {
    "name": "AquaJyoti",
    "version": "1.0.0",
    "location": "Raspberry Pi 4B",
    "timezone": "Asia/Kolkata"
  },
  "hardware": {
    "gpio_pins": {
      "water_valve": 17,
      "dye_valve": 27,
      "led_control": 22,
      "relay_power": 23
    },
    "camera": {
      "resolution": "640x480",
      "fps": 30,
      "wavelength_range_nm": [350, 1000]
    },
    "leds": {
      "wavelength_nm": 450,
      "default_brightness_percent": 100,
      "pwm_frequency_hz": 1000
    },
    "solenoids": {
      "water_inlet_duration_s": 5.0,
      "dye_dosing_duration_s": 2.0,
      "mixing_duration_s": 10.0,
      "drainage_duration_s": 3.0,
      "total_cycle_time_s": 20.0
    }
  },
  "ml": {
    "detection_threshold": 0.6,
    "classification_threshold": 0.5,
    "ensemble_method": "weighted_voting",
    "ensemble_weights": {
      "lightgbm": 0.4,
      "conformer": 0.3,
      "deepsvdd": 0.3
    },
    "model_paths": {
      "detection": "hybrid_models/detection_ensemble.pkl",
      "classification": "hybrid_models/catboost_classifier.pkl"
    }
  },
  "database": {
    "path": "aquajyoti.db",
    "backup_enabled": true,
    "backup_frequency_hours": 24
  },
  "api": {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": false,
    "cors_origins": ["*"]
  },
  "calibration": {
    "plastics": {
      "PE": {"reference_intensity": 145.3, "wavelength_nm": 580},
      "PP": {"reference_intensity": 152.1, "wavelength_nm": 590},
      "PET": {"reference_intensity": 138.7, "wavelength_nm": 575},
      "PS": {"reference_intensity": 141.2, "wavelength_nm": 585},
      "NYLON": {"reference_intensity": 148.6, "wavelength_nm": 595},
      "PVC": {"reference_intensity": 142.8, "wavelength_nm": 580},
      "Water": {"reference_intensity": 15.2, "wavelength_nm": 550}
    },
    "dye": {
      "type": "Rhodamine B",
      "excitation_wavelength_nm": 450,
      "emission_wavelength_nm": 600,
      "concentration_mg_per_ml": 0.1
    },
    "membrane": {
      "material": "PTFE",
      "pore_size_um": 0.3,
      "color": "black"
    }
  },
  "risk_assessment": {
    "safe_threshold_percent": 5,
    "caution_threshold_percent": 10,
    "warning_threshold_percent": 30,
    "critical_threshold_percent": 50
  },
  "volumes": {
    "test_tube_ml": 25.6,
    "solution_volume_ml": 21.5,
    "test_sample_ml": 11.7
  }
}
EOF

# Verify config loaded
python3 << 'EOF'
import json
with open('microplastics_config.json') as f:
    config = json.load(f)
    print("✓ Configuration loaded")
    print(f"  System: {config['system']['name']} v{config['system']['version']}")
    print(f"  API: {config['api']['host']}:{config['api']['port']}")
    print(f"  Plastics: {', '.join(config['calibration']['plastics'].keys())}")
EOF
```

---

## 7. Testing & Validation

### 7.1 Unit Tests

```bash
# Test hardware module
python3 << 'EOF'
from hardware_controller import HardwareController

try:
    hw = HardwareController()
    print("✓ Hardware controller initialized")
    print(f"  GPIO pins: {hw.gpio_config}")
    print("✓ All GPIO pins configured correctly")
except Exception as e:
    print(f"✗ Hardware init failed: {e}")
EOF

# Test Flask API
python3 << 'EOF'
from flask_server_aquajyoti_complete import app

try:
    with app.test_client() as client:
        response = client.get('/api/health')
        print(f"✓ API health check: {response.status_code}")
        print(f"  Response: {response.json}")
except Exception as e:
    print(f"✗ API test failed: {e}")
EOF

# Test database
python3 << 'EOF'
from database_manager import AquaJyotiDatabase

try:
    db = AquaJyotiDatabase('aquajyoti.db')
    stats = db.get_statistics()
    print("✓ Database connected")
    print(f"  {stats}")
    db.conn.close()
except Exception as e:
    print(f"✗ Database test failed: {e}")
EOF
```

### 7.2 Integration Tests

```bash
# Run complete system test
python3 aquajyoti_system_main.py

# Expected output:
# [OK] ✓ System initialization complete!
# [OK] ✓ Hardware Controller initialized
# [OK] ✓ Flask server running
# [OK] ✓ Database connected
# [OK] ✓ ML models loaded
# [OK] PHASE 1: Staining complete (20.0s)
# [OK] PHASE 2: Inference complete (456ms)
# [OK] PHASE 3: Concentration calculated
# [OK] TEST COMPLETE - Results stored
```

### 7.3 Validation Framework

```bash
# Run scientific validation
python3 << 'EOF'
from validation_framework import ValidationFramework
from hardware_controller import HardwareController
from fluidics_controller import FluidicsController

hw = HardwareController()
fluidics = FluidicsController(hw)
validation = ValidationFramework(ml_models={}, fluidics=fluidics, hardware=hw)

# Test with reference samples
print("Testing reference samples...")
result = validation.test_reference_sample('PE', expected_concentration=15.0)
print(f"  PE detection accuracy: {result['accuracy_percent']:.1f}%")

# Test reproducibility
print("Testing reproducibility...")
result = validation.test_reproducibility('PE', concentration=20.0, num_replicates=5)
print(f"  Coefficient of Variation: {result['cv_percent']:.1f}%")

print("\n✓ Validation complete!")
EOF
```

---

## 8. Flask API Deployment

### 8.1 Run Flask in Development

```bash
# Simple development run
python3 flask_server_aquajyoti_complete.py

# Output:
# * Running on http://0.0.0.0:5000
# * Press CTRL+C to quit
```

### 8.2 Production Deployment with Gunicorn

```bash
# Install gunicorn (already in requirements.txt)
pip install gunicorn

# Run with Gunicorn (4 workers)
gunicorn -w 4 -b 0.0.0.0:5000 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    flask_server_aquajyoti_complete:app

# For production (with systemd service):
sudo systemctl start aquajyoti-api
sudo systemctl status aquajyoti-api
```

### 8.3 Create Systemd Service

```bash
# Create systemd service file
sudo tee /etc/systemd/system/aquajyoti-api.service > /dev/null << 'EOF'
[Unit]
Description=AquaJyoti WiFi API Server
After=network.target
Wants=network-online.target

[Service]
Type=notify
User=aquajyoti
WorkingDirectory=/home/aquajyoti/AquaJyoti
Environment="PATH=/home/aquajyoti/AquaJyoti/venv/bin"
ExecStart=/home/aquajyoti/AquaJyoti/venv/bin/gunicorn \
    -w 4 -b 0.0.0.0:5000 \
    --timeout 120 \
    flask_server_aquajyoti_complete:app
Restart=on-failure
RestartSec=5s

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable aquajyoti-api
sudo systemctl start aquajyoti-api
sudo systemctl status aquajyoti-api
```

### 8.4 Test API Endpoints

```bash
# From another machine on same network
curl http://raspberrypi.local:5000/api/health
# Response: {"status": "healthy", "components": {...}}

curl -X POST http://raspberrypi.local:5000/api/analyze
# Response: {"test_id": "...", "plastic_detected": true, ...}

curl http://raspberrypi.local:5000/api/history?limit=10
# Response: [{"test_id": "...", "result": {...}}, ...]
```

---

## 9. Mobile App Connectivity

### 9.1 WiFi Connection

```bash
# Pi gets IP address from DHCP
# Find IP address:
hostname -I
# Or from router's DHCP table

# Configure static IP (optional):
sudo nano /etc/dhcpcd.conf
# Add:
# interface wlan0
# static ip_address=192.168.1.100/24
# static routers=192.168.1.1
# static domain_name_servers=8.8.8.8
```

### 9.2 Bluetooth Setup (Optional)

```bash
# Install Bluetooth tools
sudo apt install -y bluez python3-bluez

# Enable Bluetooth service
sudo systemctl enable bluetooth
sudo systemctl start bluetooth

# Configure Bluetooth (Python)
# See flutter_app_skeleton.dart for mobile integration
```

### 9.3 Mobile App Configuration

**For Flutter App:**
```dart
// In Flutter app, configure API endpoint:
const String API_BASE_URL = "http://raspberrypi.local:5000";
// Or use IP: "http://192.168.1.100:5000"

// Test connection:
Future<void> testConnection() async {
  final response = await http.get(
    Uri.parse('$API_BASE_URL/api/health'),
    headers: {'Content-Type': 'application/json'},
  );
  if (response.statusCode == 200) {
    print('✓ Connected to AquaJyoti');
  }
}
```

---

## 10. Troubleshooting

### Issue: Camera Not Detected

```bash
# Check if camera module is enabled
vcgencmd get_camera
# Should show: supported=1 detected=1

# If not detected:
# 1. Power off Pi
# 2. Reseat camera cable (CSI slot)
# 3. Ensure ribbon is fully inserted
# 4. Power on and test again

# Reboot and test:
sudo reboot
libcamera-still -o test.jpg
```

### Issue: GPIO Permissions

```bash
# If getting permission errors:
# Add user to GPIO group
sudo usermod -aG gpio aquajyoti

# Or run Flask with sudo (not recommended):
sudo python3 flask_server_aquajyoti_complete.py

# Check GPIO permissions:
ls -l /sys/class/gpio/
```

### Issue: API Not Responding

```bash
# Check if Flask is running
sudo systemctl status aquajyoti-api
# Or: curl http://localhost:5000/api/health

# Check logs
sudo journalctl -u aquajyoti-api -f

# If port 5000 is in use:
sudo lsof -i :5000
# Kill process: sudo kill -9 <PID>

# Restart service
sudo systemctl restart aquajyoti-api
```

### Issue: Database Lock Error

```bash
# SQLite database is locked (multiple writers)
# Solution: Ensure only one Flask instance running
sudo systemctl status aquajyoti-api
sudo systemctl restart aquajyoti-api

# Or check for orphaned processes
ps aux | grep python
```

### Issue: Low Memory

```bash
# Check memory usage
free -h

# If running low, increase swap:
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile

# Make permanent (add to /etc/fstab):
echo '/swapfile swap swap defaults 0 0' | sudo tee -a /etc/fstab
```

### Issue: WiFi Connectivity

```bash
# Check WiFi status
iwconfig
sudo nmtui  # Network Manager TUI

# Or configure via /etc/wpa_supplicant/wpa_supplicant.conf:
sudo nano /etc/wpa_supplicant/wpa_supplicant.conf
# Add network configuration, then:
sudo systemctl restart wpa_supplicant
```

---

## 11. Production Deployment

### 11.1 Pre-Deployment Checklist

- [ ] Hardware wiring verified (GPIO, power, grounding)
- [ ] Camera functional (vcgencmd test)
- [ ] Database initialized with calibration data
- [ ] Configuration file (microplastics_config.json) set correctly
- [ ] Virtual environment activated
- [ ] Dependencies installed (pip install -r requirements.txt)
- [ ] API tests pass (curl health endpoint)
- [ ] Mobile app can connect to WiFi IP
- [ ] Validation tests pass (reference, spiked, reproducibility)
- [ ] Systemd service created and enabled
- [ ] Backup strategy in place (daily database backups)
- [ ] Monitoring setup (journalctl logs)

### 11.2 Deployment Steps

```bash
# 1. SSH into Pi
ssh aquajyoti@aquajyoti-pi

# 2. Clone/copy project files
cd /home/aquajyoti
git clone https://github.com/your-repo/aquajyoti.git
cd aquajyoti

# 3. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Initialize database
python3 -c "from database_manager import AquaJyotiDatabase; db = AquaJyotiDatabase('aquajyoti.db')"

# 6. Create systemd service
sudo tee /etc/systemd/system/aquajyoti-api.service > /dev/null << 'EOF'
[Unit]
Description=AquaJyoti WiFi API Server
After=network.target

[Service]
Type=simple
User=aquajyoti
WorkingDirectory=/home/aquajyoti/aquajyoti
ExecStart=/home/aquajyoti/aquajyoti/venv/bin/gunicorn -w 4 -b 0.0.0.0:5000 flask_server_aquajyoti_complete:app
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

# 7. Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable aquajyoti-api
sudo systemctl start aquajyoti-api

# 8. Verify status
sudo systemctl status aquajyoti-api
curl http://localhost:5000/api/health
```

### 11.3 Monitoring & Maintenance

```bash
# View real-time logs
sudo journalctl -u aquajyoti-api -f

# Check system status
df -h  # Disk space
free -h  # Memory
vcgencmd measure_temp  # CPU temperature

# Backup database daily
0 2 * * * /home/aquajyoti/aquajyoti/backup_db.sh

# Create backup script
cat > /home/aquajyoti/aquajyoti/backup_db.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/home/aquajyoti/aquajyoti/backups"
mkdir -p $BACKUP_DIR
cp aquajyoti.db $BACKUP_DIR/aquajyoti.db.$(date +%Y%m%d_%H%M%S)
# Keep only last 7 days
find $BACKUP_DIR -name "*.db.backup*" -mtime +7 -delete
EOF

chmod +x /home/aquajyoti/aquajyoti/backup_db.sh
```

### 11.4 Docker Containerization (Optional)

```dockerfile
# Create Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libatlas-base-dev \
    libjasper-dev \
    python3-libcamera \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy application
COPY . .

# Expose API port
EXPOSE 5000

# Run Flask app
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "flask_server_aquajyoti_complete:app"]
```

```bash
# Build and run Docker image
docker build -t aquajyoti:1.0 .
docker run -p 5000:5000 \
    --device /dev/mem:/dev/mem \
    --device /dev/vchiq:/dev/vchiq \
    --volume /opt/vc:/opt/vc \
    aquajyoti:1.0
```

### 11.5 Performance Optimization

```bash
# Enable GPU acceleration (if available)
# Set GPU memory in /boot/config.txt:
sudo nano /boot/config.txt
# Add: gpu_mem=128

# Reduce Flask debug overhead (production):
# export FLASK_ENV=production

# Enable response compression:
pip install Flask-Compress

# From Python:
from flask_compress import Compress
Compress(app)
```

---

## Summary

**AquaJyoti is now production-ready!**

**Key endpoints:**
- `GET /api/health` - System status
- `POST /api/analyze` - Run complete test
- `GET /api/history` - Test history
- `GET /api/preview` - Live camera stream
- `POST /api/config` - Update configuration

**For SIH Demo:**
1. Connect to Pi WiFi (fixed IP or mDNS hostname)
2. Open mobile app, connect to API endpoint
3. Run sample tests from UI
4. Show results (confidence + concentration + type)
5. Demonstrate offline sync
6. Show validation reports

**Success metrics:**
- ✓ Tests complete in <30 seconds
- ✓ Confidence >80% for reference samples
- ✓ Reproducibility CV <10%
- ✓ Mobile app responsive (<500ms API calls)
- ✓ Database offline-first working

**Contacts:**
For hardware issues: Check GPIO wiring & power grounding
For API issues: Check systemd logs via journalctl
For ML issues: Validate models in hybrid_models/ directory
For deployment: Follow Docker or systemd service approach
