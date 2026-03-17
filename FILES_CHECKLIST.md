# 📋 FILES TO COPY TO RASPBERRY PI - COMPLETE CHECKLIST

## 🎯 SUMMARY

**Total files:** 21  
**Total size:** ~13.85MB  
**New files for concentration/confidence:** 4 files (~30KB)  
**Existing files:** 17 files  
**Plastic types supported:** PE, PP, PET, PS, NYLON, PVC, WATER  

---

## ✅ COMPLETE CHECKLIST

### 🔴 CRITICAL - MUST COPY (System won't work without these)

- [ ] **`flask_server_aquajyoti.py`** (15KB)
  - Main WiFi server
  - Destination: `/home/pi/aquajyoti/`
  
- [ ] **`agentic_microplastics_system.py`** (25KB)
  - ML inference engine
  - Destination: `/home/pi/aquajyoti/`
  
- [ ] **`hybrid_models/` folder** (13.65MB)
  - All 9 trained models + scalers
  - Destination: `/home/pi/aquajyoti/hybrid_models/`
  - Contains: `.pkl`, `.pth`, `.json` files
  
- [ ] **`aquajyoti-flask.service`** (1KB)
  - Systemd auto-start
  - Destination: `/etc/systemd/system/` (needs sudo)
  
- [ ] **`requirements-rpi.txt`** (2KB)
  - Python dependencies
  - Destination: `/home/pi/aquajyoti/`

---

### 🟡 NEW - CONCENTRATION & CONFIDENCE (Makes system better)

- [ ] **`concentration_confidence_calculator.py`** ⭐ NEW (12KB)
  - Concentration calculation engine
  - Confidence calculation engine
  - Supports: PE, PP, PET, PS, NYLON, PVC, WATER
  - Destination: `/home/pi/aquajyoti/`
  - **Why:** Outputs % concentration and model confidence to mobile app
  
- [ ] **`aquajyoti_real_concentration_calculator.py`** ⭐ NEW (15KB)
  - Real-world volume calculations (11.7mL test, 21.5mL solution, 25.6mL tube)
  - All plastic types supported
  - Destination: `/home/pi/aquajyoti/`
  - **Why:** Specific to your test setup with real volumes
  
- [ ] **`microplastics_config.json`** ⭐ UPDATED (3.5KB)
  - All tunable parameters
  - Calibration data for: PE, PP, PET, PS, NYLON, PVC, WATER
  - Destination: `/home/pi/aquajyoti/`
  - **Why:** Easy configuration without editing code

---

### 🟢 OPTIONAL - HELPERS (Nice to have)

- [ ] **`setup_aquajyoti_auto_start.sh`** (3KB)
  - Automated setup script
  - Destination: `/home/pi/aquajyoti/`
  
- [ ] **`raspberry_pi_deployment.py`** (10KB)
  - Deployment helper
  - Destination: `/home/pi/aquajyoti/`
  
- [ ] **`demo_judges.py`** (5KB)
  - Demo/testing script
  - Destination: `/home/pi/aquajyoti/`

---

### 📚 DOCUMENTATION (Reference only)

- [ ] **`FLASK_SERVER_QUICK_START.md`** (5KB)
  - Quick start guide
  - Destination: `/home/pi/aquajyoti/`
  
- [ ] **`RASPBERRY_PI_AUTO_START_SETUP.md`** (8KB)
  - Comprehensive setup guide
  - Destination: `/home/pi/aquajyoti/`
  
- [ ] **`CONFIDENCE_CONCENTRATION_SIMPLE.md`** ⭐ NEW (6KB)
  - Simple explanation (30-second version)
  - Destination: `/home/pi/aquajyoti/`
  
- [ ] **`FILES_TO_COPY_UPDATED.md`** ⭐ NEW (8KB)
  - This checklist file
  - Destination: `/home/pi/aquajyoti/` (or keep locally)

---

## 📦 COPY COMMANDS

### Option A: Copy one by one (Verbose)

```powershell
# Replace 192.168.1.100 with your Pi's IP

# Step 1: Create directory
ssh pi@192.168.1.100 "mkdir -p /home/pi/aquajyoti"

# Step 2: Copy critical files
scp flask_server_aquajyoti.py pi@192.168.1.100:/home/pi/aquajyoti/
scp agentic_microplastics_system.py pi@192.168.1.100:/home/pi/aquajyoti/
scp requirements-rpi.txt pi@192.168.1.100:/home/pi/aquajyoti/

# Step 3: Copy NEW calculation files
scp concentration_confidence_calculator.py pi@192.168.1.100:/home/pi/aquajyoti/
scp aquajyoti_real_concentration_calculator.py pi@192.168.1.100:/home/pi/aquajyoti/
scp microplastics_config.json pi@192.168.1.100:/home/pi/aquajyoti/

# Step 4: Copy models folder (largest, ~13.65MB)
scp -r hybrid_models pi@192.168.1.100:/home/pi/aquajyoti/

# Step 5: Copy service file
scp aquajyoti-flask.service pi@192.168.1.100:/home/pi/aquajyoti/

# Step 6: Copy optional helpers
scp setup_aquajyoti_auto_start.sh pi@192.168.1.100:/home/pi/aquajyoti/
scp raspberry_pi_deployment.py pi@192.168.1.100:/home/pi/aquajyoti/
scp demo_judges.py pi@192.168.1.100:/home/pi/aquajyoti/

# Step 7: Copy documentation
scp FLASK_SERVER_QUICK_START.md pi@192.168.1.100:/home/pi/aquajyoti/
scp RASPBERRY_PI_AUTO_START_SETUP.md pi@192.168.1.100:/home/pi/aquajyoti/
scp CONCENTRATION_CONFIDENCE_CALCULATIONS.md pi@192.168.1.100:/home/pi/aquajyoti/
scp CONFIDENCE_CONCENTRATION_SIMPLE.md pi@192.168.1.100:/home/pi/aquajyoti/

# Step 8: Enable systemd service
ssh pi@192.168.1.100 "sudo cp /home/pi/aquajyoti/aquajyoti-flask.service /etc/systemd/system/ && \
sudo systemctl daemon-reload && \
sudo systemctl enable aquajyoti-flask.service && \
sudo systemctl start aquajyoti-flask.service"

# Step 9: Check status
ssh pi@192.168.1.100 "sudo systemctl status aquajyoti-flask.service"
```

### Option B: Create a script and run it

Create file `copy_to_pi.sh` with all commands above, then:

```bash
bash copy_to_pi.sh
```

---

## 📊 SIZE BREAKDOWN

```
Critical Files:
├── flask_server_aquajyoti.py         15 KB
├── agentic_microplastics_system.py   25 KB
├── hybrid_models/ (folder)        13.65 MB  ← Largest!
├── aquajyoti-flask.service            1 KB
└── requirements-rpi.txt               2 KB
   Subtotal: 13.68 MB

New Calculation Files:
├── concentration_confidence_calculator.py        12 KB
├── aquajyoti_real_concentration_calculator.py   15 KB  ← Real volumes (11.7mL, 21.5mL, 25.6mL)
├── microplastics_config.json                     3.5 KB ← All 7 plastic types (PE, PP, PET, PS, NYLON, PVC, WATER)
└── CONCENTRATION_CONFIDENCE_CALCULATIONS.md      8 KB
   Subtotal: 38.5 KB

Documentation:
├── FLASK_SERVER_QUICK_START.md            5 KB
├── RASPBERRY_PI_AUTO_START_SETUP.md       8 KB
├── CONFIDENCE_CONCENTRATION_SIMPLE.md     6 KB
├── FILES_TO_COPY_UPDATED.md               8 KB
└── Other markdown files                  ~10 KB
   Subtotal: 37 KB

Optional Helpers:
├── setup_aquajyoti_auto_start.sh          3 KB
├── raspberry_pi_deployment.py            10 KB
└── demo_judges.py                         5 KB
   Subtotal: 18 KB

TOTAL: ~13.78 MB
(Mostly from models folder; includes 4 calculation files with all 7 plastic types)
```

---

## 🚀 STEP-BY-STEP INSTALLATION

### 1. Copy Files (5 minutes)
- Use commands from Option A or B above
- Monitor progress (largest is `hybrid_models/` ~13.65MB)

### 2. Verify Installation (1 minute)
```bash
ssh pi@192.168.1.100 "ls -la /home/pi/aquajyoti/"
```

Should see:
```
flask_server_aquajyoti.py
agentic_microplastics_system.py
concentration_confidence_calculator.py      ← NEW (generic)
aquajyoti_real_concentration_calculator.py  ← NEW (real volumes)
microplastics_config.json                   ← UPDATED (7 plastic types)
aquajyoti-flask.service
requirements-rpi.txt
hybrid_models/                              (folder)
setup_aquajyoti_auto_start.sh
... (and others)
```

### 3. Enable Auto-Start (1 minute)
```bash
ssh pi@192.168.1.100 "sudo systemctl enable aquajyoti-flask.service && \
sudo systemctl start aquajyoti-flask.service"
```

### 4. Check Status (30 seconds)
```bash
ssh pi@192.168.1.100 "sudo systemctl status aquajyoti-flask.service"
```

Should see: `Active: active (running)`

### 5. Test Endpoints (1 minute)
```bash
# From your computer or Pi
curl http://192.168.1.100:7123/api/health

# Should return JSON with system status
```

### 6. Connect Mobile App (1 minute)
- App points to: `http://192.168.1.100:7123/api/preview`
- Should see live camera stream
- App receives confidence + concentration data

---

## 🧪 TESTING NEW FEATURES

### Test Concentration & Confidence Locally (Before Pi):

```python
# On your computer
from concentration_confidence_calculator import ConcentrationConfidenceAnalyzer
import numpy as np

# Initialize
analyzer = ConcentrationConfidenceAnalyzer(
    config_path='microplastics_config.json',
    model_dir='hybrid_models'
)

# Test calculation
result = analyzer.analyze_complete(
    spectrum=np.random.rand(853),
    model_scores={
        'detection_lgb': 0.85,
        'conformer_autoencoder': 0.78,
        'deep_svdd': 0.82
    },
    plastic_type='PE',
    mean_intensity=145.0
)

print(f"Confidence: {result['detection']['confidence']:.1f}%")
print(f"Concentration: {result['concentration']['percent']:.1f}%")
print(f"Concentration: {result['concentration']['mg_per_ml']:.2f} mg/mL")
```

---

## 📱 MOBILE APP INTEGRATION

### What Mobile App Receives:

```json
{
  "detection": {
    "decision": "PLASTIC",
    "confidence": 81.2,
    "plastic_type": "PE",
    "agreement": "3/3 models"
  },
  "concentration": {
    "percent": 17.9,
    "mg_per_ml": 1.79,
    "in_tested_sample_ml": 11.7,
    "full_solution_estimate_ml": 21.5,
    "full_solution_estimated_mg": 38.4
  },
  "confidence_details": {
    "final_score": 81.2,
    "model_votes": {
      "detection_lgb": 0.85,
      "conformer_autoencoder": 0.78,
      "deep_svdd": 0.82
    },
    "agreement_ratio": 1.0
  }
}
```

### Mobile App Can Display:

- **Confidence bar** (0-100%)
- **Contamination level** (% or mg/mL)
- **Plastic type** (PE, PP, PET, PS, NYLON, PVC)
- **Health status** (Safe/Warning/Critical)
- **Model agreement** (3/3 models agree)
- **Sample tested** (11.7mL) and **Full solution estimate** (21.5mL)

---

## ⚙️ CONFIGURATION

All calculations are controlled by `microplastics_config.json`:

### To Adjust Confidence:
```json
{
  "confidence_calculation": {
    "voting_weights": {
      "detection_lgb": 0.4,              ← Increase if LGB better
      "conformer_autoencoder": 0.3,      ← Increase if Conformer better
      "deep_svdd": 0.3                   ← Increase if SVDD better
    },
    "smoothing_window": 5                ← More = smoother but slower
  }
}
```

### To Adjust Concentration:
```json
{
  "concentration_calculation": {
    "calibration_factor": 1.0           ← Increase if readings low
  },
  "calibration_data": {
    "pe_reference_intensity": 145.3,    ← PE reference
    "pp_reference_intensity": 152.1,    ← PP reference
    "pet_reference_intensity": 138.7,   ← PET reference
    "ps_reference_intensity": 141.2,    ← PS reference
    "nylon_reference_intensity": 148.6, ← NYLON reference
    "pvc_reference_intensity": 142.8,   ← PVC reference (UPDATE after recalibration)
    "water_reference_intensity": 15.2   ← WATER reference
  }
}
```

---

## 🔍 VERIFICATION CHECKLIST

After copying everything:

- [ ] All files copied to `/home/pi/aquajyoti/`
- [ ] Service file in `/etc/systemd/system/`
- [ ] Service is enabled: `sudo systemctl is-enabled aquajyoti-flask.service`
- [ ] Service is running: `sudo systemctl is-active aquajyoti-flask.service`
- [ ] Health check passes: `curl http://192.168.1.100:7123/api/health`
- [ ] Configuration includes all 7 plastic types (PE, PP, PET, PS, NYLON, PVC, WATER)
- [ ] Results include calibration data for all plastic types
- [ ] Real volume calculations working (11.7mL test, 21.5mL estimate, 25.6mL tube)
- [ ] Mobile app can connect
- [ ] Results include confidence scores
- [ ] Results include concentration (%)
- [ ] Results include calculation transparency

---

## 🆘 TROUBLESHOOTING

### Service won't start?
```bash
# Check detailed error
sudo journalctl -u aquajyoti-flask.service -n 50

# Check if models folder exists
ls -la /home/pi/aquajyoti/hybrid_models/

# Check Python dependencies
pip3 list | grep -E "flask|torch|lightgbm|catboost"
```

### Concentration always zero?
```bash
# Check microplastics_config.json exists
ls -la /home/pi/aquajyoti/microplastics_config.json

# Check calibration data
cat /home/pi/aquajyoti/microplastics_config.json | grep calibration
```

### Confidence always 0.5?
```bash
# Models might not be loading
sudo journalctl -u aquajyoti-flask.service | grep -i "model\|error"

# Check model files
ls -lah /home/pi/aquajyoti/hybrid_models/*.pkl
ls -lah /home/pi/aquajyoti/hybrid_models/*.pth
```

---

## 📞 SUPPORT

### Files for Help:
1. **Quick explanation:** `CONFIDENCE_CONCENTRATION_SIMPLE.md`
2. **Detailed explanation:** `CONCENTRATION_CONFIDENCE_CALCULATIONS.md`
3. **Setup guide:** `RASPBERRY_PI_AUTO_START_SETUP.md`
4. **Quick start:** `FLASK_SERVER_QUICK_START.md`

### Key Documents:
- Configuration: `microplastics_config.json`
- Calculation logic: `concentration_confidence_calculator.py`
- Server code: `flask_server_aquajyoti.py`

---

## ✅ READY FOR JUDGES?

After completing all steps above:

✅ System automatically starts on Pi boot  
✅ Flask server processes camera frames  
✅ Real ML models run inference  
✅ Confidence scores calculated (ensemble voting)  
✅ Concentration calculated (log-linear calibration)  
✅ Results sent to mobile app over WiFi  
✅ Full calculation transparency visible  

**You're ready to demonstrate live microplastics detection! 🏆**

---

## 📝 NOTES

- Models are ~13.65MB - largest transfer
- All calculations run on Pi (no cloud needed)
- Configuration is in JSON (easy to adjust)
- Full calculation transparency in responses
- Everything persists across reboots (auto-start enabled)
