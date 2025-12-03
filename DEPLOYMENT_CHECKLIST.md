# Raspberry Pi Deployment Checklist

## ✅ Complete Hardware-to-App Integration Guide

---

## 📋 Quick Summary

### What Gets Uploaded to Raspberry Pi:

```
✅ models_improved_pipeline/                 (ALL 8 files - 2-3 MB total)
   ├── conformer_autoencoder.pth            ⭐ REQUIRED
   ├── deep_svdd.pth                        ⭐ REQUIRED
   ├── lightgbm_detection.txt               ⭐ REQUIRED
   ├── supcon_transformer.pth               ⭐ REQUIRED
   ├── multitask_transformer.pth            ⭐ REQUIRED
   ├── catboost_classifier.cbm              ⭐ REQUIRED
   ├── scaler.pkl                           ⭐ REQUIRED
   └── metadata.pkl                         ⭐ REQUIRED

✅ raspberry_pi_inference.py                 ⭐ REQUIRED (Main script)
```

**That's it! Just 9 files total (~3 MB)**

---

## 🔧 Hardware Flow

```
1. Water Sample + Nile Red Dye
   └─> Microplastics bind to dye
   
2. 3 Blue LED Lights (450-470nm)
   └─> Excite Nile Red dye
   
3. Fluorescence Emission
   └─> Microplastics fluoresce at specific wavelengths
   
4. Pi HQ Camera
   └─> Captures 853 wavelength intensity values
   
5. Raspberry Pi (YOUR MODELS)
   └─> Preprocesses data (853 features)
   └─> Detection (3 models → 98.96% accuracy)
   └─> Classification (3 models → 97.85% accuracy)
   
6. Mobile App (WiFi/Bluetooth)
   └─> Displays results in real-time
```

---

## 📱 Data Format (Pi → App)

```json
{
  "timestamp": "2025-11-23 10:30:45",
  "is_plastic": true,
  "detection_confidence": 0.989,
  "polymer_type": "PE",
  "classification_confidence": 0.978,
  "processing_time_ms": 450
}
```

---

## 🚀 Installation Commands (Copy-Paste Ready)

### On Raspberry Pi Terminal:

```bash
# 1. Update system
sudo apt-get update && sudo apt-get upgrade -y

# 2. Install Python packages
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
pip3 install numpy pandas scikit-learn scipy lightgbm catboost picamera2

# 3. Create project directory
mkdir ~/microplastics_detector && cd ~/microplastics_detector

# 4. Upload files (from your PC, use one of these methods):
# METHOD A: SCP
scp -r models_improved_pipeline/ pi@<PI_IP>:~/microplastics_detector/
scp raspberry_pi_inference.py pi@<PI_IP>:~/microplastics_detector/

# METHOD B: USB Drive
# Copy files to USB, then on Pi:
cp -r /media/pi/USB/models_improved_pipeline ~/microplastics_detector/
cp /media/pi/USB/raspberry_pi_inference.py ~/microplastics_detector/

# 5. Test run
cd ~/microplastics_detector
python3 raspberry_pi_inference.py
# Should load all models successfully!
```

---

## 🔍 Key Modifications Needed

### 1. Camera Integration (Line ~220 in raspberry_pi_inference.py)

**CUSTOMIZE THIS BASED ON YOUR HARDWARE:**

```python
def capture_fluorescence_spectrum(self):
    """Capture 853 wavelength values from Pi HQ Camera"""
    
    # YOUR CAMERA CODE HERE
    from picamera2 import Picamera2
    camera = Picamera2()
    camera.start()
    
    # Capture fluorescence image
    image = camera.capture_array()
    
    # Convert image to 853-point spectrum
    # This depends on YOUR optical setup:
    # - Diffraction grating: extract spectral line
    # - Bandpass filters: measure at specific wavelengths
    # - Direct intensity: measure fluorescence intensity
    
    spectrum = your_custom_processing(image)  # Must return 853 values
    
    camera.stop()
    return spectrum
```

**If you have FEWER than 853 wavelength points:**
- ✅ No problem! The script automatically interpolates to 853 features
- Just pass your raw data (e.g., 100 points, 500 points, etc.)
- The `preprocess_camera_data()` function handles it

---

## 📡 App Connection Code

### WiFi (Simplest)

**Find Pi IP Address:**
```bash
hostname -I
# Example output: 192.168.1.100
```

**Mobile App Connection (Python example):**
```python
import socket
import json

# Connect to Pi
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect(("192.168.1.100", 5000))  # Use your Pi's IP

# Receive result
data = sock.recv(4096).decode('utf-8')
result = json.loads(data)

# Display
print(f"Plastic: {result['is_plastic']}")
print(f"Type: {result['polymer_type']}")
print(f"Confidence: {result['classification_confidence']:.1%}")
```

**See `MOBILE_APP_API.md` for Android/iOS/React Native examples!**

---

## ⚡ Performance Expectations

| Metric | Value |
|--------|-------|
| **Model Loading** | 5-10 seconds (one-time at startup) |
| **Per-Sample Inference** | 300-500 ms |
| **Memory Usage** | ~500 MB |
| **Detection Accuracy** | 98.96% |
| **Classification Accuracy** | 97.85% |

**Raspberry Pi 4 (4GB RAM) recommended for best performance.**

---

## 📚 Documentation Files

| File | Purpose |
|------|---------|
| `README.md` | Project overview & dataset info |
| `DATASET_INFO.md` | Detailed dataset documentation for judges |
| `RASPBERRY_PI_DEPLOYMENT.md` | Complete Pi setup guide |
| `MOBILE_APP_API.md` | App integration with code examples |
| `DEPLOYMENT_CHECKLIST.md` | This file - quick reference |

---

## 🎯 SIH Presentation Points

### 1. Show the Files
- **8 model files** in `models_improved_pipeline/` (total ~3 MB)
- **1 inference script** `raspberry_pi_inference.py`
- Lightweight enough for Raspberry Pi!

### 2. Explain the Hardware
- Nile Red dye + Blue LED → Fluorescence
- Pi HQ Camera captures spectrum (853 wavelengths)
- Real-time processing on Raspberry Pi

### 3. Demonstrate the Accuracy
- **Detection: 98.96%** (3-model ensemble)
- **Classification: 97.85%** (3-model ensemble)
- Trained on real-world marine microplastics

### 4. Show App Integration
- WiFi/Bluetooth communication
- JSON results in <500ms
- Real-time display on mobile

### 5. Emphasize Real-World Applicability
- Works with Indian water conditions
- Battery-powered Raspberry Pi (portable)
- Field-deployable system

---

## ⚠️ Important Notes

### ✅ DO THIS:
1. **Upload ALL 8 model files** - Missing even one will cause errors
2. **Keep folder structure** - `models_improved_pipeline/` folder name matters
3. **Test camera first** - Make sure Pi HQ Camera works before model testing
4. **Check WiFi connection** - Ensure Pi and app on same network

### ❌ DON'T DO THIS:
1. Don't rename model files
2. Don't skip any of the 8 model files
3. Don't try to run on Raspberry Pi 3 (too slow, use Pi 4)
4. Don't forget to enable camera in `raspi-config`

---

## 🐛 Quick Troubleshooting

### "No module named 'torch'"
```bash
pip3 install torch --index-url https://download.pytorch.org/whl/cpu
```

### "Camera not found"
```bash
sudo raspi-config
# Interface Options → Camera → Enable
sudo reboot
```

### "Out of memory"
```bash
# Increase swap space
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile
# Set CONF_SWAPSIZE=2048
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
```

### "Can't connect from app"
```bash
# Check Pi IP
hostname -I

# Check firewall (disable if needed)
sudo ufw status
sudo ufw allow 5000
```

---

## ✨ You're Ready!

### Final Checklist:
- [ ] All 8 model files uploaded to Pi
- [ ] `raspberry_pi_inference.py` uploaded to Pi
- [ ] Python packages installed
- [ ] Camera tested and working
- [ ] WiFi/Bluetooth configured
- [ ] Mobile app can connect to Pi
- [ ] Test run shows successful model loading

**Once all checked, you're ready for the SIH Grand Finale!** 🏆

---

## 📞 Need Help?

### Refer to:
- **Technical Details:** `RASPBERRY_PI_DEPLOYMENT.md`
- **App Integration:** `MOBILE_APP_API.md`
- **Dataset Questions:** `DATASET_INFO.md`
- **Project Overview:** `README.md`

**Everything you need is documented!** 📚✅
