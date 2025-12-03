# Raspberry Pi Deployment Guide
## Microplastics Detection System with Pi HQ Camera

---

## 📦 Files to Upload to Raspberry Pi

### ✅ Required Model Files (ALL 8 files from `models_improved_pipeline/`)

```
models_improved_pipeline/
├── conformer_autoencoder.pth      # Detection Model 1 (~500 KB)
├── deep_svdd.pth                  # Detection Model 2 (~200 KB)
├── lightgbm_detection.txt         # Detection Model 3 (~50 KB)
├── supcon_transformer.pth         # Classification Model 1 (~600 KB)
├── multitask_transformer.pth      # Classification Model 2 (~600 KB)
├── catboost_classifier.cbm        # Classification Model 3 (~100 KB)
├── scaler.pkl                     # Data preprocessing (~5 KB)
└── metadata.pkl                   # Model configuration (~2 KB)
```

**Total Size:** ~2-3 MB (perfect for Raspberry Pi!)

### ✅ Required Python Script

```
raspberry_pi_inference.py          # Main inference engine (~15 KB)
```

---

## 🔧 Hardware Setup

### Your Configuration:
```
Water Sample (with Nile Red dye + microplastics)
          ↓
    3 Blue LED Lights (excitation)
          ↓
   Fluorescence Emission
          ↓
   Pi HQ Camera (capture)
          ↓
  Raspberry Pi (inference)
          ↓
Mobile App (WiFi/Bluetooth)
```

### Components Needed:
1. **Raspberry Pi 4** (2GB RAM minimum, 4GB recommended)
2. **Pi HQ Camera** (12.3MP, supports spectral analysis)
3. **3 Blue LED Lights** (~450-470nm for Nile Red excitation)
4. **Nile Red Dye** (fluorescent stain for microplastics)
5. **Sample Chamber** (dark box to minimize ambient light)
6. **Power Supply** (5V 3A for Raspberry Pi)
7. **WiFi Dongle/Bluetooth Module** (if not built-in)

---

## 📥 Installation Steps on Raspberry Pi

### 1. Update System
```bash
sudo apt-get update
sudo apt-get upgrade -y
```

### 2. Install Python Dependencies
```bash
# Install pip
sudo apt-get install python3-pip -y

# Install PyTorch (CPU version for Raspberry Pi)
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# Install other dependencies
pip3 install numpy pandas scikit-learn scipy
pip3 install lightgbm catboost

# For camera (Pi HQ Camera)
sudo apt-get install python3-picamera2 -y
pip3 install picamera2

# For communication (optional, based on your choice)
pip3 install flask  # For WiFi HTTP server
# OR
sudo apt-get install python3-bluetooth -y  # For Bluetooth
pip3 install pybluez
```

### 3. Create Project Directory
```bash
mkdir ~/microplastics_detector
cd ~/microplastics_detector
```

### 4. Upload Files to Raspberry Pi

**Option A: Using SCP (from your PC)**
```bash
# Upload model files
scp -r models_improved_pipeline/ pi@<raspberry_pi_ip>:~/microplastics_detector/

# Upload inference script
scp raspberry_pi_inference.py pi@<raspberry_pi_ip>:~/microplastics_detector/
```

**Option B: Using USB Drive**
1. Copy `models_improved_pipeline/` folder to USB
2. Copy `raspberry_pi_inference.py` to USB
3. Insert USB into Raspberry Pi
4. Copy files:
```bash
cp -r /media/pi/USB_DRIVE/models_improved_pipeline ~/microplastics_detector/
cp /media/pi/USB_DRIVE/raspberry_pi_inference.py ~/microplastics_detector/
```

**Option C: Using Git (if you have it on GitHub)**
```bash
git clone <your_repo_url>
cd <repo_name>
```

### 5. Verify Installation
```bash
cd ~/microplastics_detector
ls -lh models_improved_pipeline/
# Should show all 8 files

python3 raspberry_pi_inference.py
# Should load models successfully
```

---

## 🔬 Data Flow & Processing

### Step 1: Camera Captures Fluorescence
```python
# In raspberry_pi_inference.py, CameraInterface class handles this

# Nile Red + Microplastics under blue LED → Fluorescence emission
# Pi HQ Camera captures the fluorescence spectrum
raw_spectrum = camera.capture_fluorescence_spectrum()
# Output: 853 wavelength intensity values
```

### Step 2: Preprocessing
```python
# Convert raw camera data to model-compatible format
X_scaled = inferencer.preprocess_camera_data(raw_spectrum)

# This function:
# - Ensures 853 features (interpolates if needed)
# - Applies StandardScaler normalization
# - Reshapes for model input
```

### Step 3: Detection (Stage 1)
```python
is_plastic, detection_confidence = inferencer.detect_plastic(X_scaled)

# Uses 3 models:
# - Conformer Autoencoder (anomaly detection)
# - Deep SVDD (outlier detection)
# - LightGBM (direct classification)
# Weighted ensemble voting: 0.3 + 0.3 + 0.4
```

### Step 4: Classification (Stage 2 - only if plastic detected)
```python
if is_plastic:
    polymer_type, classification_confidence = inferencer.classify_polymer(X_scaled)
    
# Uses 3 models:
# - SupCon Transformer
# - Multi-Task Transformer
# - CatBoost
# Weighted ensemble voting: 0.4 + 0.3 + 0.3
```

### Step 5: Send Results to App
```python
result = {
    'timestamp': '2025-11-23 10:30:45',
    'is_plastic': True,
    'detection_confidence': 0.989,
    'polymer_type': 'PE',
    'classification_confidence': 0.978,
    'processing_time_ms': 450
}

app_comm.send_result(result)  # Sends via WiFi/Bluetooth
```

---

## 📱 Communication with Mobile App

### Option 1: WiFi (Recommended)

**Raspberry Pi Side:**
```python
# In raspberry_pi_inference.py (already implemented)
app_comm = AppCommunication(mode='wifi', host='0.0.0.0', port=5000)

# Pi acts as server, app connects as client
# Uses simple socket communication or Flask REST API
```

**Mobile App Side (Connect to Pi):**
```python
import socket

# Get Raspberry Pi IP address (e.g., 192.168.1.100)
pi_ip = "192.168.1.100"
pi_port = 5000

# Connect
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect((pi_ip, pi_port))

# Receive results
data = sock.recv(4096).decode('utf-8')
result = json.loads(data)

# Display in app
print(f"Plastic: {result['is_plastic']}")
print(f"Type: {result['polymer_type']}")
```

**Find Raspberry Pi IP:**
```bash
hostname -I
# Output: 192.168.1.100
```

### Option 2: Bluetooth

**Raspberry Pi Side:**
```python
app_comm = AppCommunication(mode='bluetooth')

# Pi acts as Bluetooth server
# App connects using Bluetooth UUID
```

**Mobile App Side:**
```python
import bluetooth

# Scan for Raspberry Pi
devices = bluetooth.discover_devices(lookup_names=True)
pi_address = None
for addr, name in devices:
    if "raspberrypi" in name.lower():
        pi_address = addr
        break

# Connect
sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
sock.connect((pi_address, 1))

# Receive data
data = sock.recv(4096).decode('utf-8')
result = json.loads(data)
```

---

## 🚀 Running the System

### Auto-start on Boot (Optional)
```bash
# Create systemd service
sudo nano /etc/systemd/system/microplastics.service
```

Add this content:
```ini
[Unit]
Description=Microplastics Detection Service
After=network.target

[Service]
ExecStart=/usr/bin/python3 /home/pi/microplastics_detector/raspberry_pi_inference.py
WorkingDirectory=/home/pi/microplastics_detector
StandardOutput=inherit
StandardError=inherit
Restart=always
User=pi

[Install]
WantedBy=multi-user.target
```

Enable service:
```bash
sudo systemctl enable microplastics.service
sudo systemctl start microplastics.service
```

### Manual Start
```bash
cd ~/microplastics_detector
python3 raspberry_pi_inference.py
```

---

## 📊 Expected Performance on Raspberry Pi

| Metric | Value |
|--------|-------|
| Model Load Time | ~5-10 seconds |
| Inference Time | ~300-500 ms per sample |
| Memory Usage | ~400-600 MB |
| CPU Usage | ~60-80% during inference |
| Detection Accuracy | 98.96% |
| Classification Accuracy | 97.85% |

**Raspberry Pi 4 (4GB RAM) is highly recommended for smooth operation.**

---

## 🔍 Customization for Your Hardware

### Adjust Camera Interface
Edit `raspberry_pi_inference.py`, line ~220:

```python
def capture_fluorescence_spectrum(self):
    # YOUR CAMERA CODE HERE
    
    # Example with Pi HQ Camera:
    from picamera2 import Picamera2
    camera = Picamera2()
    
    # Configure for spectral capture
    config = camera.create_still_configuration()
    camera.configure(config)
    camera.start()
    
    # Capture image
    image = camera.capture_array()
    
    # Convert image to spectrum (853 points)
    # This depends on your optical setup:
    # - If using diffraction grating: extract intensity along spectral axis
    # - If using bandpass filters: capture at specific wavelengths
    # - If using prism: map image positions to wavelengths
    
    spectrum = your_image_to_spectrum_function(image)
    
    camera.stop()
    return spectrum
```

### Adjust Wavelength Mapping
If your camera captures different number of wavelength points:

```python
# The preprocess_camera_data() function automatically handles this:
# - If you have < 853 points: cubic interpolation
# - If you have > 853 points: downsampling

# Just pass your raw data, it will be adapted to 853 features
```

---

## 🐛 Troubleshooting

### Models Not Loading
```bash
# Check file permissions
chmod 644 models_improved_pipeline/*

# Verify all files present
ls -lh models_improved_pipeline/
# Should show 8 files
```

### Camera Not Working
```bash
# Enable camera interface
sudo raspi-config
# Interface Options → Camera → Enable

# Test camera
libcamera-hello
```

### Out of Memory
```bash
# Increase swap space
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile
# Set CONF_SWAPSIZE=2048
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
```

### Slow Inference
- Use Raspberry Pi 4 (not Pi 3)
- Close unnecessary processes
- Consider using quantized models (optional optimization)

---

## 📝 Summary

### ✅ What You Need to Upload:
1. **`models_improved_pipeline/`** folder (all 8 files) - **ESSENTIAL**
2. **`raspberry_pi_inference.py`** - **ESSENTIAL**

### ✅ What the Script Does:
1. Loads all 6 trained models (+ scaler + metadata)
2. Captures fluorescence data from Pi HQ Camera
3. Preprocesses to 853 features
4. Runs detection (3 models → ensemble)
5. Runs classification if plastic detected (3 models → ensemble)
6. Sends results to mobile app via WiFi/Bluetooth

### ✅ Total Inference Time:
- **~300-500ms per sample** on Raspberry Pi 4
- Fast enough for real-time detection!

### ✅ Communication:
- **WiFi:** Simple socket connection (Pi IP: 192.168.x.x, Port: 5000)
- **Bluetooth:** RFCOMM protocol
- **Data Format:** JSON with detection + classification results

---

**You're ready to deploy to Raspberry Pi!** 🚀
