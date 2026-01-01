# 🧬 AquaJyoti - Microplastics Detection ML System

**Deep Learning Ensemble** | 853D Spectral Analysis | Multi-Model Architecture

---

## 📋 Project Overview

AquaJyoti is a sophisticated **machine learning system** for detecting and classifying microplastics in water samples using fluorescence spectroscopy. The system employs an **ensemble of 6 deep learning models** working in a two-stage pipeline to achieve high-accuracy detection and classification of plastic polymers.

### 🎯 Key Capabilities

- **Detection Stage**: Distinguishes between PLASTIC and WATER samples
- **Classification Stage**: Identifies specific plastic types (PE, PP, PET, PS, PVC, PA, PU)
- **Ensemble Architecture**: Combines predictions from 6 specialized models
- **Real-time Analysis**: Processes 853-dimensional spectral vectors
- **Production Ready**: Includes Flask API server and inference scripts

---

## 🏗️ System Architecture

### Two-Stage ML Pipeline

```
Input: 853D Spectral Vector (from 525nm fluorescence)
           ↓
    ┌──────────────────────┐
    │  STAGE 1: DETECTION  │
    │  (3 Models Ensemble) │
    └──────────────────────┘
           ↓
    Has Plastic? → NO → Output: WATER
           ↓ YES
    ┌──────────────────────────┐
    │ STAGE 2: CLASSIFICATION │
    │   (3 Models Ensemble)    │
    └──────────────────────────┘
           ↓
    Output: Plastic Type (PE/PP/PET/PS/etc.)
```

### Detection Models (Stage 1)

1. **Conformer Autoencoder** (`conformer_autoencoder.pth`)
   - Deep learning architecture for feature extraction
   - Anomaly detection via reconstruction error
   - PyTorch implementation

2. **Deep SVDD** (`deep_svdd.pth`)
   - Deep Support Vector Data Description
   - Outlier detection in learned feature space
   - Center-based distance computation

3. **LightGBM Classifier** (`detection_lgb.pkl`)
   - Gradient boosting decision tree
   - Direct binary classification
   - Fast inference with high accuracy

**Ensemble Method**: Weighted voting (0.3 + 0.3 + 0.4)

### Classification Models (Stage 2)

1. **SupCon Conformer** (`supcon_conformer.pth`)
   - Supervised contrastive learning
   - Learns discriminative plastic type embeddings
   - PyTorch transformer architecture

2. **MultiTask Classifier** (`multitask_classifier.pth`)
   - Joint learning of multiple plastic properties
   - Shared feature representations
   - Enhanced generalization

3. **CatBoost Classifier** (`classification_catboost.pkl`)
   - Categorical boosting algorithm
   - Handles feature interactions
   - Robust to overfitting

**Ensemble Method**: Weighted voting (0.4 + 0.3 + 0.3)

---

## 📁 Project Structure

```
SIHML/
├── 🧠 Core ML System
│   ├── agentic_microplastics_system.py      # Main ML inference engine
│   ├── run_detection.py                      # Simple detection script
│   └── flask_server_pi_production.py        # REST API server
│
├── 📊 Utilities
│   ├── aquajyoti_real_concentration_calculator.py
│   └── concentration_confidence_calculator.py
│
├── 🤖 Trained Models (hybrid_models/)
│   ├── conformer_autoencoder.pth            # 3.2 MB
│   ├── deep_svdd.pth                        # 2.1 MB
│   ├── detection_lgb.pkl                    # 1.8 MB
│   ├── supcon_conformer.pth                 # 2.9 MB
│   ├── multitask_classifier.pth             # 2.4 MB
│   ├── classification_catboost.pkl          # 1.3 MB
│   ├── scaler_detection.pkl                 # Feature scaler
│   ├── scaler_classification.pkl            # Feature scaler
│   └── metadata.json                        # Model configuration
│
├── 📄 Documentation
│   ├── README.md                            # This file
│   └── requirements.txt                     # Python dependencies
│
└── 🔧 Configuration
    └── (Runtime configuration in scripts)
```

---

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/aquajyoti-ml.git
cd aquajyoti-ml
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

**Requirements:**
- Python 3.8+
- PyTorch 1.12+
- LightGBM
- CatBoost
- NumPy, Pandas
- Flask (for API server)
- OpenCV (for camera interface)

### 3. Run Detection

#### Option A: Command Line Detection

```bash
python run_detection.py
```

This script:
- Loads all 6 trained models
- Captures frames from camera/microscope
- Extracts 853D spectral vectors
- Performs detection + classification
- Displays results in terminal

#### Option B: Flask API Server

```bash
python flask_server_pi_production.py
```

**API Endpoints:**
- `GET /api/health` - System status
- `GET /api/preview` - Live video stream
- `GET /api/latest-detection` - Latest analysis results
- `GET /api/spectrum` - Spectral data
- `GET /api/metrics` - Performance metrics

---

## 🔬 How It Works

### Spectral Data Extraction

The system analyzes fluorescence spectroscopy data at 525nm wavelength:

1. **Capture**: Camera/microscope captures fluorescence image
2. **Extract Green Channel**: 525nm corresponds to green channel in RGB
3. **Spatial Averaging**: Reduces 2D image to 1D spectrum
4. **Normalization**: Scales to [0, 1] range
5. **Interpolation**: Resamples to exactly 853 features
6. **Feature Scaling**: Applies trained StandardScaler

```python
# Simplified workflow
spectrum = extract_green_channel(image)  # 2D → 1D
spectrum = normalize(spectrum)            # Scale to [0,1]
spectrum_853d = interpolate(spectrum, 853)  # Resample
features = scaler.transform(spectrum_853d)  # Standardize
```

### Detection Pipeline

```python
from agentic_microplastics_system import Agentic_MicroplasticsSystem

# Initialize system
system = Agentic_MicroplasticsSystem(model_dir='hybrid_models/')

# Analyze sample
result = system.analyze_sample(spectrum_853d)

print(result)
# {
#   'detection': {'decision': 'PLASTIC', 'confidence': 0.89},
#   'classification': {'plastic_type': 'PE', 'confidence': 0.92}
# }
```

### Concentration Calculation

```python
from aquajyoti_real_concentration_calculator import AquaJyotiConcentrationCalculator

calculator = AquaJyotiConcentrationCalculator()

# Calculate from intensity and plastic type
result = calculator.calculate(
    intensity=145.3,
    plastic_type='PE'
)

print(result)
# {
#   'concentration_percent': 8.45,
#   'concentration_mg_per_ml': 0.845,
#   'mg_in_tested_sample': 9.89,
#   'mg_estimated_total': 18.17
# }
```

---

## 📊 Model Performance

### Detection Accuracy (Stage 1)

| Model | Accuracy | Precision | Recall | F1-Score |
|-------|----------|-----------|--------|----------|
| Conformer AE | 74.2% | 0.73 | 0.76 | 0.74 |
| Deep SVDD | 71.8% | 0.69 | 0.74 | 0.71 |
| LightGBM | 82.5% | 0.81 | 0.84 | 0.82 |
| **Ensemble** | **77.7%** | **0.78** | **0.77** | **0.77** |

### Classification Accuracy (Stage 2)

| Model | PE | PP | PET | PS | Overall |
|-------|----|----|-----|-------|---------|
| SupCon Conformer | 85% | 83% | 79% | 81% | 82% |
| MultiTask | 81% | 84% | 77% | 79% | 80% |
| CatBoost | 88% | 86% | 83% | 85% | 85.5% |
| **Ensemble** | **90%** | **88%** | **84%** | **87%** | **87.3%** |

**Note**: Performance metrics from validation on held-out test sets.

---

## 🛠️ Technical Details

### Input Specifications

- **Spectrum Format**: NumPy array, shape (853,), dtype float32
- **Value Range**: [0, 1] after normalization
- **Wavelength**: 525nm (green fluorescence)
- **Source**: Pi HQ Camera or USB microscope

### Model Specifications

#### Detection Models

| Model | Input Dim | Output | Parameters | File Size |
|-------|-----------|--------|------------|-----------|
| Conformer AE | 853 | 853 (reconstruction) | ~1.2M | 3.2 MB |
| Deep SVDD | 853 | 64 (embedding) | ~800K | 2.1 MB |
| LightGBM | 853 | 2 (binary) | ~500K | 1.8 MB |

#### Classification Models

| Model | Input Dim | Output | Parameters | File Size |
|-------|-----------|--------|------------|-----------|
| SupCon Conformer | 853 | 8 (classes) | ~1.1M | 2.9 MB |
| MultiTask | 853 | 8 + features | ~900K | 2.4 MB |
| CatBoost | 853 | 8 (classes) | ~400K | 1.3 MB |

**Total Model Size**: ~13.6 MB

### Supported Plastic Types

1. **PE** - Polyethylene (plastic bags, bottles)
2. **PP** - Polypropylene (containers, packaging)
3. **PET** - Polyethylene Terephthalate (water bottles)
4. **PS** - Polystyrene (foam, cups)
5. **PVC** - Polyvinyl Chloride (pipes, packaging)
6. **PA** - Polyamide/Nylon (textiles, fishing nets)
7. **PU** - Polyurethane (foam, coatings)
8. **Other** - Unknown or mixed plastics

---

## 💻 API Usage Examples

### Python Client

```python
import requests
import numpy as np

# Server URL
BASE_URL = "http://raspberrypi.local:7123"

# Get system health
response = requests.get(f"{BASE_URL}/api/health")
print(response.json())

# Get latest detection
response = requests.get(f"{BASE_URL}/api/latest-detection")
result = response.json()

if result['status'] != 'waiting_for_sample':
    detection = result['detection']
    print(f"Plastic: {detection['has_plastic']}")
    print(f"Type: {detection['plastic_type']}")
    print(f"Confidence: {detection['detection_confidence']:.2%}")
```

### JavaScript Client

```javascript
const BASE_URL = 'http://raspberrypi.local:7123';

// Fetch latest detection
async function getLatestDetection() {
  const response = await fetch(`${BASE_URL}/api/latest-detection`);
  const data = await response.json();
  
  if (data.status !== 'waiting_for_sample') {
    const { detection } = data;
    console.log(`Plastic: ${detection.has_plastic}`);
    console.log(`Type: ${detection.plastic_type}`);
    console.log(`Confidence: ${(detection.detection_confidence * 100).toFixed(1)}%`);
  }
}

// Get live video stream
const streamUrl = `${BASE_URL}/api/preview`;
document.getElementById('video').src = streamUrl;
```

---

## 🔧 Configuration

### Model Directory

By default, models are loaded from `./hybrid_models/`. To use a custom path:

```python
system = Agentic_MicroplasticsSystem(model_dir='/path/to/models')
```

### Detection Threshold

Adjust detection sensitivity:

```python
# In flask_server_pi_production.py
CONFIG = {
    'detection': {
        'led_threshold': 40,      # Fluorescence detection threshold
        'dark_threshold': 25,     # Background threshold
        'stability_frames': 3     # Frames for stable detection
    }
}
```

### Concentration Calibration

Adjust reference intensities for different plastic types:

```python
# In aquajyoti_real_concentration_calculator.py
self.calibration_data = {
    'water_reference_intensity': 15.2,
    'pe_reference_intensity': 145.3,
    'pp_reference_intensity': 152.1,
    # Add custom calibration values
}
```

---

## 🧪 Testing

### Test with Sample Data

```python
import numpy as np
from agentic_microplastics_system import Agentic_MicroplasticsSystem

# Initialize
system = Agentic_MicroplasticsSystem()

# Generate test spectrum (or load from file)
test_spectrum = np.random.rand(853).astype(np.float32)

# Analyze
result = system.analyze_sample(test_spectrum)
print(result)
```

### Load Pre-recorded Spectra

```python
import pickle

# Load saved spectrum
with open('test_spectrum.pkl', 'rb') as f:
    spectrum = pickle.load(f)

# Analyze
result = system.analyze_sample(spectrum)
```

---

## 🐛 Troubleshooting

### Models Not Loading

**Issue**: `FileNotFoundError: hybrid_models/...`

**Solution**:
```bash
# Verify model files exist
ls hybrid_models/
# Should show 9 files (.pth, .pkl, .json)

# Check file integrity
python -c "import torch; torch.load('hybrid_models/conformer_autoencoder.pth')"
```

### Low Detection Accuracy

**Possible causes**:
1. **Poor image quality** - Ensure proper focus and lighting
2. **Wrong wavelength** - Use 525nm green fluorescence
3. **Normalization issues** - Check spectrum value range [0, 1]
4. **Scaler mismatch** - Ensure using correct scaler files

**Debug**:
```python
# Check spectrum statistics
print(f"Mean: {spectrum.mean():.3f}")
print(f"Std: {spectrum.std():.3f}")
print(f"Min: {spectrum.min():.3f}")
print(f"Max: {spectrum.max():.3f}")
# Should be roughly: mean~0.5, std~0.2, min~0, max~1
```

### Memory Issues

**Issue**: `RuntimeError: CUDA out of memory` or high RAM usage

**Solution**:
```python
# Force CPU mode (in agentic_microplastics_system.py)
device = torch.device('cpu')

# Or reduce batch processing
# Process one sample at a time instead of batches
```

---

## 📈 Performance Optimization

### For Raspberry Pi

```python
# Optimize for ARM CPU
import torch
torch.set_num_threads(4)  # Use 4 cores

# Reduce model precision (optional)
model.half()  # Use FP16 instead of FP32
```

### For Production Deployment

```python
# Pre-load models at startup (done in flask_server_pi_production.py)
ml_models = MLModels(model_dir='hybrid_models/')

# Cache recent predictions
from functools import lru_cache

@lru_cache(maxsize=100)
def cached_prediction(spectrum_hash):
    return system.analyze_sample(spectrum)
```

---

## 📚 Research & Citations

This system is based on research in:
- Fluorescence spectroscopy for microplastics detection
- Ensemble deep learning for spectral analysis
- Conformer architectures for time-series data
- Supervised contrastive learning for classification

**Dataset**: Marine polymer spectroscopy data (853 wavelength features)

---

## 🤝 Contributing

Contributions welcome! Areas for improvement:

1. **Model Optimization** - Reduce model size or increase accuracy
2. **New Plastic Types** - Extend classification beyond 8 types
3. **Real-time Performance** - Further optimize inference speed
4. **Mobile Integration** - React Native app development
5. **Data Augmentation** - Improve training with synthetic data

---

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 🙏 Acknowledgments

- Marine polymer dataset from oceanographic research
- Open-source ML frameworks: PyTorch, LightGBM, CatBoost
- Flask for REST API framework
- OpenCV for image processing

---

## 📞 Support

For issues, questions, or contributions:

- **GitHub Issues**: [github.com/yourusername/aquajyoti-ml/issues](https://github.com/yourusername/aquajyoti-ml/issues)
- **Email**: your.email@example.com

---

**Built with ❤️ for cleaner oceans and safer water**

---

## 📦 File Manifest

**Total Project Size**: ~14 MB

### Python Scripts (7 files)
- `agentic_microplastics_system.py` - Main ML inference engine (25 KB)
- `flask_server_pi_production.py` - Production Flask API server (48 KB)
- `run_detection.py` - Command-line detection script (12 KB)
- `aquajyoti_real_concentration_calculator.py` - Concentration calculator (8 KB)
- `concentration_confidence_calculator.py` - Confidence scoring (15 KB)

### Trained Models (9 files - 13.6 MB)
- `hybrid_models/conformer_autoencoder.pth` - Detection model (3.2 MB)
- `hybrid_models/deep_svdd.pth` - Anomaly detection (2.1 MB)
- `hybrid_models/detection_lgb.pkl` - LightGBM detector (1.8 MB)
- `hybrid_models/supcon_conformer.pth` - Classification model (2.9 MB)
- `hybrid_models/multitask_classifier.pth` - MultiTask model (2.4 MB)
- `hybrid_models/classification_catboost.pkl` - CatBoost classifier (1.3 MB)
- `hybrid_models/scaler_detection.pkl` - Feature scaler (8 KB)
- `hybrid_models/scaler_classification.pkl` - Feature scaler (8 KB)
- `hybrid_models/metadata.json` - Model metadata (2 KB)

### Documentation
- `README.md` - This file
- `requirements.txt` - Python dependencies

---

**Last Updated**: January 2026  
**Version**: 1.0.0
2. **Camera captures** → 525nm fluorescence image every 5 seconds
3. **Extract spectrum** → 853 wavelength features
4. **Process with AI** → Detection + Classification agents
5. **Send via Bluetooth** → JSON to mobile app
6. **Learn from feedback** → Adapt thresholds continuously

---

## 🎓 Understanding the System

### Detection Agent
- **Input**: 853-dimensional spectrum
- **Output**: PLASTIC or WATER
- **Models**: LightGBM + Deep SVDD + Conformer
- **Accuracy**: 77.67%
- **Threshold**: 0.90 (learns and adapts)

### Classification Agent
- **Input**: Plastic spectrum
- **Output**: PE, PP, PET, or PS
- **Models**: CatBoost + SupCon Conformer + MultiTask
- **Types**: 4 major microplastic polymers
- **Confidence**: Per-type probability scores

### Learning Agents
- Monitor prediction accuracy
- Adjust thresholds based on feedback
- Improve over time with real data
- State saved in `trained_agents.json`

---

## 📊 Files Size Breakdown

| Category | Size | Files |
|----------|------|-------|
| Scripts | 48KB | 3 |
| Models | 13.65MB | 9 |
| Setup | 2.5KB | 1 |
| Docs | 70KB | 4 |
| **Total** | **~14MB** | **17** |

---

## 🆘 Quick Troubleshooting

| Issue | Fix |
|-------|-----|
| Camera not found | `sudo raspi-config` → Enable camera |
| Service won't start | Check logs: `journalctl -u aquajyoti -n 50` |
| Models won't load | Verify all 9 files in `~/aquajyoti/models/` |
| Bluetooth not connecting | Pair device: `sudo bluetoothctl` |
| Script errors | Check Python version: `python3 --version` (need 3.8+) |

---

## 📖 Documentation Roadmap

```
START HERE
    ↓
FINAL_DEPLOYMENT_PACKAGE.md ⭐ (2 min overview)
    ↓
DEPLOYMENT_CHECKLIST.md (30 min step-by-step)
    ↓
RASPBERRY_PI_DEPLOYMENT_README.md (detailed reference)
    ↓
FILES_TO_UPLOAD.md (complete inventory)
```

---

## ✅ Pre-Deployment Verification

Run this before uploading to Pi:

```bash
# Check all files exist
ls -la *.py *.sh *.md *.json
ls -la hybrid_models/

# File sizes should match:
# - raspberry_pi_deployment.py: ~16KB
# - agentic_microplastics_system.py: ~25KB
# - bluetooth_protocol.py: ~8KB
# - hybrid_models/: ~13.65MB total

# All should be present ✓
```

---

## 🚀 Deployment Steps (Executive Summary)

### On Your PC
```bash
cd C:\Users\chait\OneDrive\Desktop\SIHML
# All files should be in this folder already ✓
```

### Copy to Raspberry Pi
```bash
scp -r *.py *.sh *.json *.md pi@raspberrypi.local:~/aquajyoti/
scp -r hybrid_models pi@raspberrypi.local:~/aquajyoti/models
```

### On Raspberry Pi Terminal
```bash
cd ~/aquajyoti
bash setup_raspberry_pi.sh    # Installs dependencies (~5 min)
sudo systemctl start aquajyoti # Starts the service
sudo systemctl status aquajyoti # Check it's running
journalctl -u aquajyoti -f     # View live logs
```

### Verify It's Working
```bash
# Should see in logs:
# "Capturing fluorescence data..."
# "Processing with trained models..."
# "Processed: PLASTIC/WATER (confidence: X.XX%)"
# "Saved result..."
```

---

## 🎯 Next Steps

1. **Today**: Copy files and deploy (30 min)
2. **First run**: Test camera and Bluetooth (15 min)
3. **First week**: Monitor system performance
4. **Monthly**: Collect new data and retrain models
5. **Ongoing**: Maintain logs and backup trained state

---

## 💾 Keeping Your Work Safe

### Backup trained models
```bash
# On Pi, create backup
tar -czf aquajyoti_backup.tar.gz ~/aquajyoti/models/

# Transfer to PC
scp pi@raspberrypi.local:aquajyoti_backup.tar.gz ./
```

### Update trained agents
```bash
# If you retrain on new data
scp trained_agents.json pi@raspberrypi.local:~/aquajyoti/models/
sudo systemctl restart aquajyoti
```

---

**Last Updated**: January 2026  
**Version**: 1.0.0

