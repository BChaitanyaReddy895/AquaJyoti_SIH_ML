# AquaJyoti - Raspberry Pi Upload Guide

## 📁 Files to Upload to Raspberry Pi

### **Main Server (REQUIRED)**
Upload these to `~/aquajyoti/` on your Pi:

| File | Purpose | Size |
|------|---------|------|
| `flask_server_pi_production.py` | **Main server with REAL ML + Concentration** | ~22 KB |
| `requirements_pi.txt` | Python dependencies | ~350 bytes |
| `setup_pi.sh` | Auto-setup script | ~1.5 KB |

### **ML Models (REQUIRED)**
Upload entire folder to `~/aquajyoti/hybrid_models/`:

```
hybrid_models/
├── detection_lgb.pkl              ← LightGBM for plastic detection
├── classification_catboost.pkl    ← CatBoost for plastic type classification
├── scaler_detection.pkl           ← Scaler for detection features
├── scaler_classification.pkl      ← Scaler for classification features
├── metadata.json                  ← Model metadata & plastic types
├── conformer_autoencoder.pth      ← Deep learning (optional)
├── deep_svdd.pth                  ← Anomaly detection (optional)
├── multitask_classifier.pth       ← Multi-task model (optional)
└── supcon_conformer.pth           ← SupCon model (optional)
```

---

## 🚀 Quick Upload via SCP

```bash
# From Windows (PowerShell or WSL):
scp flask_server_pi_production.py pi@192.168.40.139:~/aquajyoti/
scp requirements_pi.txt pi@192.168.40.139:~/aquajyoti/
scp setup_pi.sh pi@192.168.40.139:~/aquajyoti/
scp -r hybrid_models pi@192.168.40.139:~/aquajyoti/
```

---

## ⚙️ Setup on Pi

### **SSH into your Pi:**
```bash
ssh pi@192.168.40.139
```

### **Run Setup Script:**
```bash
cd ~/aquajyoti
chmod +x setup_pi.sh
bash setup_pi.sh
```

### **OR Manual Setup:**
```bash
cd ~/aquajyoti
pip3 install -r requirements_pi.txt
python3 flask_server_pi_production.py
```

---

## 🌐 API Endpoints (Port 7123)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | System health check |
| `/api/preview` | GET | Live camera MJPEG stream |
| `/api/snapshot` | GET | Single JPEG image |
| `/api/latest-detection` | GET | **Latest detection + concentration** |
| `/api/metrics` | GET | System metrics |
| `/api/state` | GET | Current state |
| `/api/status` | GET | Full system status |
| `/api/spectrum` | GET | 853D spectrum data |
| `/api/calibration` | GET | Calibration values |
| `/api/reset` | POST | Reset for new sample |
| `/api/start` | POST | Start detection |
| `/api/stop` | POST | Stop detection |
| `/api/sync` | POST | Sync data from app |

---

## 📱 React Native App Configuration

Config is already set in `App/App/AquaJyoti/src/config/piConfig.js`:

```javascript
PI_IP: '192.168.40.139',
PI_PORT: 7123,
```

---

## 📊 What the Server Does

### **Real-Time Detection:**
1. Pi HQ Camera captures frames (640x480)
2. Green channel extracted (525nm fluorescence)
3. Spectrum interpolated to 853D vector
4. CatBoost + LightGBM ensemble prediction
5. Concentration calculation (5-step process)
6. Risk level assessment

### **Concentration Output:**
```json
{
  "detection": {
    "has_plastic": true,
    "plastic_type": "PE",
    "detection_confidence": 0.89,
    "concentration": {
      "concentration_percent": 8.45,
      "concentration_mg_per_ml": 0.845,
      "mg_in_tested_sample": 9.89,
      "mg_estimated_total": 18.18
    },
    "risk": {
      "level": "CAUTION",
      "color": "#eab308",
      "message": "Elevated levels. Consider filtering."
    }
  }
}
```

---

## 🔌 Hardware Connections

| Component | Pi GPIO |
|-----------|---------|
| UV LED 405nm | GPIO 17 |
| Blue LED 465nm | GPIO 27 |
| Green LED 525nm | GPIO 22 |
| Pi HQ Camera | CSI Port |

---

## 📝 Verify Installation

After setup, test with:
```bash
curl http://192.168.40.139:7123/api/health
```

Expected response:
```json
{
  "status": "healthy",
  "state": "WAITING",
  "camera": "connected",
  "ml_models": "loaded"
}
```

---

## 🎯 Summary

**Upload these items to Pi:**
1. ✅ `flask_server_pi_production.py` 
2. ✅ `requirements_pi.txt`
3. ✅ `setup_pi.sh`
4. ✅ `hybrid_models/` folder (9 files: detection_lgb.pkl, classification_catboost.pkl, scalers, metadata, .pth files)

**Server Features:**
- ✅ Real ML models (LightGBM detection + CatBoost classification)
- ✅ Real concentration calculation
- ✅ 8 plastic types (PE, PP, PET, PS, PVC, PA, PU, Other)
- ✅ Risk assessment (SAFE/CAUTION/WARNING/CRITICAL)
- ✅ Compatible with React Native app

**Good luck at SIH! 🏆**
