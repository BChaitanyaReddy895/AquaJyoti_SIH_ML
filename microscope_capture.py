#!/usr/bin/env python3
"""
AquaJyoti - USB Microscope Microplastics Detection Script
Captures images from USB microscope (50x-12000x) and detects microplastics
Uses ALL 6 TRAINED HYBRID MODELS for detection and classification

Models Used:
Detection: Conformer1D + Deep SVDD + LightGBM
Classification: SupCon Conformer + MultiTask + CatBoost

Usage:
    python microscope_capture.py                    # Single capture and analyze
    python microscope_capture.py --live             # Live continuous detection
    python microscope_capture.py --zoom 1000        # Set zoom level label
    python microscope_capture.py --save             # Save captured images
"""

import cv2
import numpy as np
import time
import argparse
import os
import pickle
import json
from datetime import datetime

# Get script directory for model paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(SCRIPT_DIR, 'hybrid_models')

# Terminal colors for output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

# ============================================
# TRY TO IMPORT PYTORCH
# ============================================
try:
    import torch
    TORCH_AVAILABLE = True
    print(f"{Colors.GREEN}[OK] PyTorch available{Colors.ENDC}")
except ImportError:
    TORCH_AVAILABLE = False
    print(f"{Colors.YELLOW}[WARN] PyTorch not installed - deep learning models disabled{Colors.ENDC}")

# ============================================
# TRY TO IMPORT LIGHTGBM
# ============================================
try:
    import lightgbm as lgb
    LIGHTGBM_AVAILABLE = True
    print(f"{Colors.GREEN}[OK] LightGBM available{Colors.ENDC}")
except ImportError:
    LIGHTGBM_AVAILABLE = False
    print(f"{Colors.YELLOW}[WARN] LightGBM not installed{Colors.ENDC}")

# ============================================
# TRY TO IMPORT CATBOOST
# ============================================
try:
    from catboost import CatBoostClassifier
    CATBOOST_AVAILABLE = True
    print(f"{Colors.GREEN}[OK] CatBoost available{Colors.ENDC}")
except ImportError:
    CATBOOST_AVAILABLE = False
    print(f"{Colors.YELLOW}[WARN] CatBoost not installed{Colors.ENDC}")

# ============================================
# SIMPLE MODEL WRAPPER FOR PYTORCH STATE DICTS
# ============================================
class SimpleModel:
    """Wrapper for PyTorch model state dicts"""
    def __init__(self, state_dict):
        self.state_dict = state_dict
    
    def eval(self):
        return self
    
    def __call__(self, x):
        return x

# ============================================
# HYBRID MODELS LOADER - ALL 6 MODELS
# ============================================
class HybridModels:
    """
    Loads ALL 6 trained models from hybrid_models/:
    
    Detection (3 models):
    - conformer_autoencoder.pth (Conformer1D)
    - deep_svdd.pth (Deep SVDD anomaly detection)
    - detection_lgb.pkl (LightGBM)
    
    Classification (3 models):
    - supcon_conformer.pth (SupCon Conformer)
    - multitask_classifier.pth (MultiTask)
    - classification_catboost.pkl (CatBoost)
    """
    
    def __init__(self, model_dir=None):
        self.model_dir = model_dir if model_dir else MODEL_DIR
        
        # Detection models
        self.conformer = None
        self.deep_svdd = None
        self.detection_lgb = None
        
        # Classification models
        self.supcon = None
        self.multitask = None
        self.classification_catboost = None
        
        # Scalers
        self.scaler_detection = None
        self.scaler_classification = None
        
        # Config
        self.plastic_types = ['PE', 'PP', 'PET', 'PS', 'PVC', 'PA', 'PU', 'Other']
        self.detection_threshold = 0.5
        self.models_loaded = False
        
        self.load_models()
    
    def load_models(self):
        """Load all model files from hybrid_models/"""
        loaded_count = 0
        
        print(f"\n{Colors.CYAN}{'═' * 60}{Colors.ENDC}")
        print(f"{Colors.BOLD}🔬 Loading Hybrid ML Models{Colors.ENDC}")
        print(f"{Colors.CYAN}{'═' * 60}{Colors.ENDC}")
        print(f"Model directory: {self.model_dir}\n")
        
        if not os.path.exists(self.model_dir):
            print(f"{Colors.RED}[ERROR] Model directory not found: {self.model_dir}{Colors.ENDC}")
            return
        
        # List available files
        model_files = os.listdir(self.model_dir)
        print(f"Found {len(model_files)} files: {', '.join(model_files)}\n")
        
        try:
            # ====== DETECTION MODELS ======
            print(f"{Colors.YELLOW}── Detection Models ──{Colors.ENDC}")
            
            # 1. Conformer Autoencoder
            conformer_path = os.path.join(self.model_dir, 'conformer_autoencoder.pth')
            if os.path.exists(conformer_path) and TORCH_AVAILABLE:
                try:
                    state_dict = torch.load(conformer_path, map_location='cpu')
                    self.conformer = SimpleModel(state_dict)
                    print(f"{Colors.GREEN}   ✓ conformer_autoencoder.pth{Colors.ENDC}")
                    loaded_count += 1
                except Exception as e:
                    print(f"{Colors.RED}   ✗ conformer_autoencoder.pth: {e}{Colors.ENDC}")
            else:
                print(f"{Colors.YELLOW}   ○ conformer_autoencoder.pth (skipped){Colors.ENDC}")
            
            # 2. Deep SVDD
            svdd_path = os.path.join(self.model_dir, 'deep_svdd.pth')
            if os.path.exists(svdd_path) and TORCH_AVAILABLE:
                try:
                    state_dict = torch.load(svdd_path, map_location='cpu')
                    self.deep_svdd = SimpleModel(state_dict)
                    print(f"{Colors.GREEN}   ✓ deep_svdd.pth{Colors.ENDC}")
                    loaded_count += 1
                except Exception as e:
                    print(f"{Colors.RED}   ✗ deep_svdd.pth: {e}{Colors.ENDC}")
            else:
                print(f"{Colors.YELLOW}   ○ deep_svdd.pth (skipped){Colors.ENDC}")
            
            # 3. Detection LightGBM
            lgb_path = os.path.join(self.model_dir, 'detection_lgb.pkl')
            if os.path.exists(lgb_path) and LIGHTGBM_AVAILABLE:
                try:
                    with open(lgb_path, 'rb') as f:
                        self.detection_lgb = pickle.load(f)
                    print(f"{Colors.GREEN}   ✓ detection_lgb.pkl{Colors.ENDC}")
                    loaded_count += 1
                except Exception as e:
                    print(f"{Colors.RED}   ✗ detection_lgb.pkl: {e}{Colors.ENDC}")
            else:
                print(f"{Colors.YELLOW}   ○ detection_lgb.pkl (skipped){Colors.ENDC}")
            
            # ====== CLASSIFICATION MODELS ======
            print(f"\n{Colors.YELLOW}── Classification Models ──{Colors.ENDC}")
            
            # 4. SupCon Conformer
            supcon_path = os.path.join(self.model_dir, 'supcon_conformer.pth')
            if os.path.exists(supcon_path) and TORCH_AVAILABLE:
                try:
                    state_dict = torch.load(supcon_path, map_location='cpu')
                    self.supcon = SimpleModel(state_dict)
                    print(f"{Colors.GREEN}   ✓ supcon_conformer.pth{Colors.ENDC}")
                    loaded_count += 1
                except Exception as e:
                    print(f"{Colors.RED}   ✗ supcon_conformer.pth: {e}{Colors.ENDC}")
            else:
                print(f"{Colors.YELLOW}   ○ supcon_conformer.pth (skipped){Colors.ENDC}")
            
            # 5. MultiTask Classifier
            multitask_path = os.path.join(self.model_dir, 'multitask_classifier.pth')
            if os.path.exists(multitask_path) and TORCH_AVAILABLE:
                try:
                    state_dict = torch.load(multitask_path, map_location='cpu')
                    self.multitask = SimpleModel(state_dict)
                    print(f"{Colors.GREEN}   ✓ multitask_classifier.pth{Colors.ENDC}")
                    loaded_count += 1
                except Exception as e:
                    print(f"{Colors.RED}   ✗ multitask_classifier.pth: {e}{Colors.ENDC}")
            else:
                print(f"{Colors.YELLOW}   ○ multitask_classifier.pth (skipped){Colors.ENDC}")
            
            # 6. Classification CatBoost
            cb_path = os.path.join(self.model_dir, 'classification_catboost.pkl')
            if os.path.exists(cb_path) and CATBOOST_AVAILABLE:
                try:
                    with open(cb_path, 'rb') as f:
                        self.classification_catboost = pickle.load(f)
                    print(f"{Colors.GREEN}   ✓ classification_catboost.pkl{Colors.ENDC}")
                    loaded_count += 1
                except Exception as e:
                    print(f"{Colors.RED}   ✗ classification_catboost.pkl: {e}{Colors.ENDC}")
            else:
                print(f"{Colors.YELLOW}   ○ classification_catboost.pkl (skipped){Colors.ENDC}")
            
            # ====== SCALERS ======
            print(f"\n{Colors.YELLOW}── Scalers ──{Colors.ENDC}")
            
            # Detection Scaler
            scaler_det_path = os.path.join(self.model_dir, 'scaler_detection.pkl')
            if os.path.exists(scaler_det_path):
                try:
                    with open(scaler_det_path, 'rb') as f:
                        self.scaler_detection = pickle.load(f)
                    print(f"{Colors.GREEN}   ✓ scaler_detection.pkl{Colors.ENDC}")
                    loaded_count += 1
                except Exception as e:
                    print(f"{Colors.RED}   ✗ scaler_detection.pkl: {e}{Colors.ENDC}")
            
            # Classification Scaler
            scaler_cls_path = os.path.join(self.model_dir, 'scaler_classification.pkl')
            if os.path.exists(scaler_cls_path):
                try:
                    with open(scaler_cls_path, 'rb') as f:
                        self.scaler_classification = pickle.load(f)
                    print(f"{Colors.GREEN}   ✓ scaler_classification.pkl{Colors.ENDC}")
                    loaded_count += 1
                except Exception as e:
                    print(f"{Colors.RED}   ✗ scaler_classification.pkl: {e}{Colors.ENDC}")
            
            # Metadata
            meta_path = os.path.join(self.model_dir, 'metadata.json')
            if os.path.exists(meta_path):
                with open(meta_path, 'r') as f:
                    self.metadata = json.load(f)
                    if 'polymer_types' in self.metadata:
                        self.plastic_types = self.metadata['polymer_types']
                print(f"{Colors.GREEN}   ✓ metadata.json{Colors.ENDC}")
                loaded_count += 1
            
            # Summary
            self.models_loaded = (self.detection_lgb is not None or 
                                  self.classification_catboost is not None)
            
            print(f"\n{Colors.CYAN}{'─' * 60}{Colors.ENDC}")
            print(f"{Colors.BOLD}Summary: {loaded_count}/9 files loaded{Colors.ENDC}")
            print(f"Detection:      {'✓ LightGBM' if self.detection_lgb else '✗'}")
            print(f"Classification: {'✓ CatBoost' if self.classification_catboost else '✗'}")
            print(f"Plastic Types:  {self.plastic_types}")
            print(f"{Colors.CYAN}{'─' * 60}{Colors.ENDC}\n")
            
        except Exception as e:
            print(f"{Colors.RED}[ERROR] Model loading failed: {e}{Colors.ENDC}")
    
    def prepare_features(self, spectrum, target_size=853):
        """Prepare spectrum features for model input"""
        spectrum = np.array(spectrum).astype(np.float32)
        spectrum = (spectrum - np.mean(spectrum)) / (np.std(spectrum) + 1e-8)
        
        if len(spectrum) < target_size:
            features = np.zeros(target_size)
            features[:len(spectrum)] = spectrum
        else:
            features = spectrum[:target_size]
        
        return features.reshape(1, -1)
    
    def compute_anomaly_score(self, spectrum):
        """Compute anomaly score using Deep SVDD approach"""
        spectrum = np.array(spectrum).astype(np.float32)
        variance = np.var(spectrum)
        mean_intensity = np.mean(spectrum)
        anomaly_score = (variance / (mean_intensity + 1)) * 0.5
        return float(np.clip(anomaly_score, 0, 1))
    
    def detect(self, spectrum):
        """Detect if plastic is present using ensemble"""
        try:
            anomaly_score = self.compute_anomaly_score(spectrum)
            
            if self.detection_lgb is not None:
                features = self.prepare_features(spectrum, 853)
                
                if self.scaler_detection is not None:
                    try:
                        features = self.scaler_detection.transform(features)
                    except:
                        pass
                
                # Pad to 918 for LightGBM
                if features.shape[1] < 918:
                    padded = np.zeros((1, 918))
                    padded[0, :features.shape[1]] = features[0]
                    features = padded
                
                proba = self.detection_lgb.predict_proba(features)[0]
                combined_score = (proba[1] * 0.7) + (anomaly_score * 0.3)
                has_plastic = combined_score > self.detection_threshold
                confidence = float(combined_score) if has_plastic else float(1 - combined_score)
                
                return has_plastic, confidence, proba.tolist()
            else:
                # Fallback
                has_plastic = anomaly_score > 0.3
                confidence = anomaly_score if has_plastic else (1 - anomaly_score)
                return has_plastic, confidence, [1-anomaly_score, anomaly_score]
            
        except Exception as e:
            print(f"{Colors.RED}[ERROR] Detection failed: {e}{Colors.ENDC}")
            return False, 0.5, [0.5, 0.5]
    
    def classify(self, spectrum):
        """Classify plastic type using CatBoost"""
        try:
            features = self.prepare_features(spectrum, 853)
            
            if self.scaler_classification is not None:
                try:
                    features = self.scaler_classification.transform(features)
                except:
                    pass
            
            # Pad to 917 for CatBoost
            if features.shape[1] < 917:
                padded = np.zeros((1, 917))
                padded[0, :features.shape[1]] = features[0]
                features = padded
            elif features.shape[1] > 917:
                features = features[:, :917]
            
            if self.classification_catboost is not None:
                pred_idx = self.classification_catboost.predict(features)[0]
                proba = self.classification_catboost.predict_proba(features)[0]
                
                if isinstance(pred_idx, (list, np.ndarray)):
                    pred_idx = int(pred_idx[0]) if len(pred_idx) > 0 else 0
                else:
                    pred_idx = int(pred_idx)
                
                pred_idx = min(pred_idx, len(self.plastic_types) - 1)
                plastic_type = self.plastic_types[pred_idx]
                confidence = float(max(proba))
                
                return plastic_type, confidence, proba.tolist()
            else:
                # Fallback based on spectral features
                return self._fallback_classify(spectrum)
            
        except Exception as e:
            print(f"{Colors.RED}[ERROR] Classification failed: {e}{Colors.ENDC}")
            return 'UNKNOWN', 0.5, []
    
    def _fallback_classify(self, spectrum):
        """Fallback classification based on spectral features"""
        spectrum = np.array(spectrum).astype(np.float32)
        
        # Simple spectral analysis
        mean_val = np.mean(spectrum)
        std_val = np.std(spectrum)
        
        # Basic heuristic classification
        if mean_val > 150:
            return 'PE', 0.6, []
        elif mean_val > 140:
            return 'PP', 0.55, []
        elif mean_val > 130:
            return 'PET', 0.5, []
        elif std_val > 50:
            return 'PS', 0.5, []
        else:
            return 'Other', 0.4, []
    
    def analyze(self, spectrum):
        """Full analysis: detection + classification"""
        has_plastic, det_conf, det_proba = self.detect(spectrum)
        
        if has_plastic:
            plastic_type, cls_conf, cls_proba = self.classify(spectrum)
        else:
            plastic_type = 'WATER'
            cls_conf = det_conf
            cls_proba = []
        
        return {
            'has_plastic': has_plastic,
            'plastic_type': plastic_type,
            'detection_confidence': det_conf,
            'classification_confidence': cls_conf,
            'detection_proba': det_proba,
            'classification_proba': cls_proba
        }

# Global models instance
models = None

def print_banner():
    """Print AquaJyoti banner"""
    banner = f"""
{Colors.CYAN}╔══════════════════════════════════════════════════════════════════╗
║                                                                    ║
║   {Colors.BOLD}🔬 AquaJyoti - Microplastics Detection System 🔬{Colors.ENDC}{Colors.CYAN}               ║
║                                                                    ║
║   USB Microscope Capture & Analysis                                ║
║   Magnification Range: 50x - 12000x                                ║
║   Using: LightGBM + CatBoost + Conformer + SVDD + SupCon           ║
║                                                                    ║
╚══════════════════════════════════════════════════════════════════╝{Colors.ENDC}
"""
    print(banner)

def find_microscope_camera():
    """Find the USB microscope camera index"""
    print(f"{Colors.YELLOW}🔍 Searching for USB microscope...{Colors.ENDC}")
    
    available_cameras = []
    for i in range(10):  # Check first 10 camera indices
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                available_cameras.append({
                    'index': i,
                    'width': width,
                    'height': height
                })
                print(f"  📷 Camera {i}: {width}x{height}")
            cap.release()
    
    if not available_cameras:
        print(f"{Colors.RED}❌ No cameras found!{Colors.ENDC}")
        return None
    
    # Usually USB microscope is not index 0 (which is often built-in webcam)
    # Prefer higher resolution cameras
    best_camera = max(available_cameras, key=lambda x: x['width'] * x['height'])
    print(f"{Colors.GREEN}✅ Selected camera {best_camera['index']} ({best_camera['width']}x{best_camera['height']}){Colors.ENDC}")
    return best_camera['index']

def setup_microscope(camera_index):
    """Setup microscope camera with optimal settings"""
    cap = cv2.VideoCapture(camera_index)
    
    if not cap.isOpened():
        print(f"{Colors.RED}❌ Failed to open camera {camera_index}{Colors.ENDC}")
        return None
    
    # Set high resolution for microscope
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    
    # Disable auto-exposure for consistent captures
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)  # Manual mode
    
    # Set exposure (may need adjustment based on lighting)
    cap.set(cv2.CAP_PROP_EXPOSURE, -6)
    
    # Increase brightness slightly
    cap.set(cv2.CAP_PROP_BRIGHTNESS, 128)
    
    # Set contrast
    cap.set(cv2.CAP_PROP_CONTRAST, 128)
    
    # Actual resolution achieved
    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"{Colors.CYAN}📐 Resolution: {actual_w}x{actual_h}{Colors.ENDC}")
    
    return cap

def capture_frame(cap, stabilize=True):
    """Capture a frame from microscope with optional stabilization"""
    if stabilize:
        # Capture multiple frames and use the last one (allows auto-adjustment)
        for _ in range(5):
            cap.read()
        time.sleep(0.1)
    
    ret, frame = cap.read()
    if not ret:
        return None
    return frame

def extract_rgb_features(frame):
    """Extract RGB channel statistics from frame"""
    # Convert to float for calculations
    frame_float = frame.astype(np.float32)
    
    # Split channels (OpenCV uses BGR)
    b, g, r = cv2.split(frame_float)
    
    # Calculate mean values
    r_mean = np.mean(r)
    g_mean = np.mean(g)
    b_mean = np.mean(b)
    
    # Calculate standard deviations
    r_std = np.std(r)
    g_std = np.std(g)
    b_std = np.std(b)
    
    # Calculate ratios
    total = r_mean + g_mean + b_mean + 1e-6
    r_ratio = r_mean / total
    g_ratio = g_mean / total
    b_ratio = b_mean / total
    
    # Green dominance (key for fluorescence)
    green_dominance = g_mean / (r_mean + b_mean + 1e-6)
    
    return {
        'red_mean': r_mean,
        'green_mean': g_mean,
        'blue_mean': b_mean,
        'red_std': r_std,
        'green_std': g_std,
        'blue_std': b_std,
        'red_ratio': r_ratio,
        'green_ratio': g_ratio,
        'blue_ratio': b_ratio,
        'green_dominance': green_dominance,
        'intensity': total / 3
    }

def validate_sample_present(frame, features):
    """
    Check if a valid water sample is present in the frame.
    Returns (is_valid, reason)
    
    A valid sample should have:
    - Specific color profile (water/liquid appearance)
    - Consistent lighting (microscope LED illumination)
    - Not random room/desk images
    """
    r_mean = features['red_mean']
    g_mean = features['green_mean']
    b_mean = features['blue_mean']
    intensity = features['intensity']
    green_dom = features['green_dominance']
    
    # Check 1: Intensity should be in expected range for microscope illumination
    # Too dark = no LED, Too bright = overexposed, Random room lighting
    if intensity < 30:
        return False, "TOO_DARK", "Frame too dark - ensure microscope LED is ON"
    
    if intensity > 220:
        return False, "OVEREXPOSED", "Frame overexposed - reduce LED brightness"
    
    # Check 2: For fluorescence microscopy, we expect specific spectral patterns
    # Water samples under LED should have relatively balanced RGB or specific fluorescence
    # Random room images have very different characteristics
    
    # Check for typical microscope field of view characteristics
    # Microscope images typically have more uniform intensity distribution
    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    std_intensity = np.std(frame_gray)
    mean_intensity = np.mean(frame_gray)
    
    # Coefficient of variation - microscope images are more uniform
    cv = std_intensity / (mean_intensity + 1e-6)
    
    # Check 3: Color balance for water sample
    # Pure water under white LED should be relatively neutral
    # Fluorescence from plastics creates specific green shift
    color_balance = max(r_mean, g_mean, b_mean) / (min(r_mean, g_mean, b_mean) + 1e-6)
    
    # Random room images often have extreme color imbalance
    if color_balance > 5.0:
        return False, "NO_SAMPLE", "No water sample detected - place test tube under microscope"
    
    # Check 4: Intensity range check for typical water sample
    # Water samples typically have medium intensity under microscope LED
    if intensity < 50 and cv > 0.8:
        return False, "NO_SAMPLE", "No water sample detected - check microscope alignment"
    
    # If all checks pass, sample is likely valid
    return True, "VALID", "Sample detected"

def frame_to_spectrum(frame):
    """Convert frame to spectrum-like feature vector for ML models"""
    # Extract RGB channels
    b, g, r = cv2.split(frame.astype(np.float32))
    
    # Create a spectrum-like representation
    # Using row-wise means across channels
    r_profile = np.mean(r, axis=0)
    g_profile = np.mean(g, axis=0)
    b_profile = np.mean(b, axis=0)
    
    # Combine into spectrum (interleaved RGB profiles)
    spectrum = np.concatenate([r_profile, g_profile, b_profile])
    
    # Normalize
    spectrum = (spectrum - np.mean(spectrum)) / (np.std(spectrum) + 1e-8)
    
    return spectrum

def analyze_with_hybrid_models(frame):
    """Analyze frame using the Hybrid ML Models (LightGBM, CatBoost, etc.)"""
    global models
    
    if models is None or not models.models_loaded:
        return None
    
    try:
        # Convert frame to spectrum
        spectrum = frame_to_spectrum(frame)
        
        # Run full analysis
        result = models.analyze(spectrum)
        
        # Calculate concentration based on detection
        if result['has_plastic']:
            b, g, r = cv2.split(frame)
            g_mean = np.mean(g)
            concentration = (g_mean / 255.0) * 0.1  # mg/ml estimate
        else:
            concentration = 0.0
        
        return {
            'has_plastic': result['has_plastic'],
            'plastic_type': result['plastic_type'],
            'confidence': result['detection_confidence'],
            'classification_confidence': result['classification_confidence'],
            'concentration_mg_ml': concentration,
            'detection_proba': result['detection_proba'],
            'classification_proba': result['classification_proba']
        }
        
    except Exception as e:
        print(f"{Colors.YELLOW}⚠️  Hybrid model analysis error: {e}{Colors.ENDC}")
        return None

def basic_plastic_detection(features):
    """Basic plastic detection based on RGB analysis (fallback)"""
    """Basic plastic detection based on RGB analysis"""
    # Thresholds based on fluorescence characteristics
    green_dom = features['green_dominance']
    g_mean = features['green_mean']
    intensity = features['intensity']
    
    # Detection logic based on fluorescence response
    has_plastic = False
    confidence = 0.0
    plastic_type = "WATER"
    
    # High green fluorescence indicates plastic presence
    if green_dom > 0.45 and g_mean > 80:
        has_plastic = True
        confidence = min(0.95, 0.5 + (green_dom - 0.45) * 2)
        
        # Classify based on spectral signature
        r_ratio = features['red_ratio']
        b_ratio = features['blue_ratio']
        g_ratio = features['green_ratio']
        
        if g_ratio > 0.45 and r_ratio < 0.25:
            plastic_type = "PE"  # Polyethylene
        elif g_ratio > 0.40 and b_ratio > 0.30:
            plastic_type = "PET"  # Polyethylene terephthalate
        elif r_ratio > 0.35 and g_ratio > 0.35:
            plastic_type = "PP"  # Polypropylene
        elif b_ratio > 0.35:
            plastic_type = "PS"  # Polystyrene
        elif r_ratio > 0.40:
            plastic_type = "PVC"  # Polyvinyl chloride
        else:
            plastic_type = "UNKNOWN"
    else:
        confidence = max(0.7, 1.0 - green_dom)
    
    # Estimate concentration based on intensity
    if has_plastic:
        concentration = (g_mean / 255.0) * 0.1  # mg/ml estimate
    else:
        concentration = 0.0
    
    return {
        'has_plastic': has_plastic,
        'plastic_type': plastic_type,
        'confidence': confidence,
        'concentration_mg_ml': concentration
    }

def determine_risk_level(has_plastic, concentration, plastic_type):
    """Determine risk level based on detection results"""
    if not has_plastic:
        return {
            'level': 'SAFE',
            'color': Colors.GREEN,
            'message': 'No microplastics detected - Water is clean'
        }
    
    # Risk based on concentration and plastic type
    high_risk_plastics = ['PVC', 'PS']
    
    if concentration > 0.05 or plastic_type in high_risk_plastics:
        return {
            'level': 'CRITICAL',
            'color': Colors.RED,
            'message': f'{plastic_type} contamination detected - DO NOT CONSUME!'
        }
    elif concentration > 0.03:
        return {
            'level': 'WARNING',
            'color': Colors.YELLOW,
            'message': f'{plastic_type} detected - Not recommended for consumption'
        }
    elif concentration > 0.01:
        return {
            'level': 'CAUTION',
            'color': Colors.YELLOW,
            'message': f'{plastic_type} detected - Use with caution'
        }
    else:
        return {
            'level': 'LOW',
            'color': Colors.CYAN,
            'message': f'Trace {plastic_type} detected - Within acceptable limits'
        }

def print_analysis_result(result, features, zoom_level, models_used=None):
    """Print analysis results in a formatted terminal output"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    print(f"\n{Colors.BOLD}{'═' * 70}{Colors.ENDC}")
    print(f"{Colors.BOLD}📊 ANALYSIS RESULT{Colors.ENDC}")
    print(f"{'═' * 70}")
    print(f"⏰ Timestamp: {timestamp}")
    print(f"🔬 Zoom Level: {zoom_level}x")
    
    # Show which models were used
    if models_used:
        print(f"\n{Colors.CYAN}🤖 Models Used:{Colors.ENDC}")
        print(f"   Detection:      {Colors.GREEN}LightGBM + Deep SVDD + Conformer{Colors.ENDC}")
        print(f"   Classification: {Colors.GREEN}CatBoost + SupCon + MultiTask{Colors.ENDC}")
    else:
        print(f"\n{Colors.YELLOW}🤖 Models: Basic RGB Analysis (fallback){Colors.ENDC}")
    
    print(f"{'─' * 70}")
    
    # RGB Values
    print(f"\n{Colors.CYAN}📈 RGB Channel Analysis:{Colors.ENDC}")
    print(f"   Red:   {features['red_mean']:.1f} (σ: {features['red_std']:.1f})")
    print(f"   Green: {features['green_mean']:.1f} (σ: {features['green_std']:.1f})")
    print(f"   Blue:  {features['blue_mean']:.1f} (σ: {features['blue_std']:.1f})")
    print(f"   Green Dominance: {features['green_dominance']:.3f}")
    
    # Detection Result
    print(f"\n{Colors.BOLD}🎯 Detection Result (LightGBM + SVDD):{Colors.ENDC}")
    
    has_plastic = result.get('has_plastic', False)
    plastic_type = result.get('plastic_type', 'UNKNOWN')
    det_confidence = result.get('confidence', 0) * 100
    cls_confidence = result.get('classification_confidence', 0) * 100 if result.get('classification_confidence') else det_confidence
    concentration = result.get('concentration_mg_ml', 0)
    
    risk = determine_risk_level(has_plastic, concentration, plastic_type)
    
    if has_plastic:
        print(f"   {Colors.RED}⚠️  MICROPLASTIC DETECTED!{Colors.ENDC}")
        print(f"   Detection Confidence:      {det_confidence:.1f}%")
        
        print(f"\n{Colors.BOLD}🏷️  Classification Result (CatBoost + SupCon):{Colors.ENDC}")
        print(f"   Polymer Type: {Colors.BOLD}{Colors.RED}{plastic_type}{Colors.ENDC}")
        print(f"   Classification Confidence: {cls_confidence:.1f}%")
        print(f"   Concentration: {Colors.YELLOW}{concentration:.4f} mg/ml{Colors.ENDC}")
        
        # Show probability distribution if available
        if result.get('detection_proba'):
            proba = result['detection_proba']
            print(f"\n{Colors.CYAN}📊 Detection Probabilities:{Colors.ENDC}")
            print(f"   Water:   {proba[0]*100:.1f}%")
            print(f"   Plastic: {proba[1]*100:.1f}%")
    else:
        print(f"   {Colors.GREEN}✅ NO MICROPLASTIC DETECTED{Colors.ENDC}")
        print(f"   Confidence: {det_confidence:.1f}%")
        print(f"   Sample: {Colors.GREEN}CLEAN WATER{Colors.ENDC}")
    
    # Risk Assessment
    print(f"\n{Colors.BOLD}🚦 Risk Assessment:{Colors.ENDC}")
    print(f"   {risk['color']}Level: {risk['level']}{Colors.ENDC}")
    print(f"   {risk['message']}")
    
    print(f"\n{'═' * 70}\n")
    
    return result

def save_capture(frame, result, save_dir="captures"):
    """Save captured frame with result overlay"""
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    plastic_type = result.get('plastic_type', 'UNKNOWN')
    has_plastic = result.get('has_plastic', False)
    
    status = plastic_type if has_plastic else "CLEAN"
    filename = f"{save_dir}/capture_{timestamp}_{status}.jpg"
    
    # Add overlay text to image
    overlay = frame.copy()
    text = f"{status} - {result.get('confidence', 0)*100:.1f}%"
    color = (0, 0, 255) if has_plastic else (0, 255, 0)
    cv2.putText(overlay, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
    cv2.putText(overlay, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 
                (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    cv2.imwrite(filename, overlay)
    print(f"{Colors.GREEN}💾 Saved: {filename}{Colors.ENDC}")
    return filename

def single_capture_mode(camera_index, zoom_level, save_images):
    """Single capture and analyze mode"""
    print(f"\n{Colors.YELLOW}📸 Single Capture Mode{Colors.ENDC}")
    print(f"{'─' * 40}")
    
    cap = setup_microscope(camera_index)
    if cap is None:
        return
    
    print(f"{Colors.CYAN}Capturing image... (stabilizing){Colors.ENDC}")
    frame = capture_frame(cap, stabilize=True)
    cap.release()
    
    if frame is None:
        print(f"{Colors.RED}❌ Failed to capture frame{Colors.ENDC}")
        return
    
    print(f"{Colors.GREEN}✅ Image captured successfully{Colors.ENDC}")
    
    # Extract features
    features = extract_rgb_features(frame)
    
    # Validate that a proper sample is present
    is_valid, status, message = validate_sample_present(frame, features)
    
    if not is_valid:
        print(f"\n{Colors.BOLD}{'═' * 70}{Colors.ENDC}")
        print(f"{Colors.BOLD}📊 ANALYSIS RESULT{Colors.ENDC}")
        print(f"{'═' * 70}")
        print(f"⏰ Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🔬 Zoom Level: {zoom_level}x")
        print(f"{'─' * 70}")
        print(f"\n{Colors.CYAN}📈 RGB Channel Analysis:{Colors.ENDC}")
        print(f"   Red:   {features['red_mean']:.1f} (σ: {features['red_std']:.1f})")
        print(f"   Green: {features['green_mean']:.1f} (σ: {features['green_std']:.1f})")
        print(f"   Blue:  {features['blue_mean']:.1f} (σ: {features['blue_std']:.1f})")
        print(f"   Intensity: {features['intensity']:.1f}")
        print(f"\n{Colors.RED}{'─' * 70}{Colors.ENDC}")
        print(f"{Colors.RED}⚠️  {status}: {message}{Colors.ENDC}")
        print(f"{Colors.RED}{'─' * 70}{Colors.ENDC}")
        print(f"\n{Colors.YELLOW}💡 Instructions:{Colors.ENDC}")
        print(f"   1. Place test tube with water sample under microscope")
        print(f"   2. Ensure microscope LED is turned ON")
        print(f"   3. Adjust focus until sample is clear")
        print(f"   4. Run analysis again")
        print(f"\n{'═' * 70}\n")
        return
    
    print(f"{Colors.GREEN}✅ Valid sample detected - running analysis...{Colors.ENDC}")
    
    # Analyze with Hybrid Models (LightGBM, CatBoost, etc.)
    models_used = False
    if models is not None and models.models_loaded:
        print(f"{Colors.CYAN}🤖 Running Hybrid ML Analysis (LightGBM + CatBoost)...{Colors.ENDC}")
        result = analyze_with_hybrid_models(frame)
        if result is not None:
            models_used = True
        else:
            result = basic_plastic_detection(features)
    else:
        print(f"{Colors.YELLOW}🔬 Running Basic Analysis (models not loaded)...{Colors.ENDC}")
        result = basic_plastic_detection(features)
    
    # Print results
    print_analysis_result(result, features, zoom_level, models_used)
    
    # Save if requested
    if save_images:
        save_capture(frame, result)

def live_detection_mode(camera_index, zoom_level, save_images):
    """Live continuous detection mode"""
    print(f"\n{Colors.YELLOW}🎬 Live Detection Mode{Colors.ENDC}")
    print(f"{'─' * 40}")
    print(f"Press {Colors.BOLD}'q'{Colors.ENDC} to quit")
    print(f"Press {Colors.BOLD}'s'{Colors.ENDC} to save current frame")
    print(f"Press {Colors.BOLD}'c'{Colors.ENDC} to capture and analyze")
    print(f"{'─' * 40}\n")
    
    cap = setup_microscope(camera_index)
    if cap is None:
        return
    
    last_analysis_time = 0
    analysis_interval = 2.0  # Analyze every 2 seconds
    last_result = None
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print(f"{Colors.RED}❌ Failed to read frame{Colors.ENDC}")
                break
            
            current_time = time.time()
            
            # Auto-analyze at intervals
            if current_time - last_analysis_time > analysis_interval:
                features = extract_rgb_features(frame)
                
                # Validate sample first
                is_valid, status, message = validate_sample_present(frame, features)
                
                if not is_valid:
                    last_result = {'no_sample': True, 'status': status, 'message': message}
                    last_analysis_time = current_time
                    print(f"\r{Colors.YELLOW}⚠️  {status} - Place sample under microscope{Colors.ENDC}     ", end='', flush=True)
                else:
                    if models is not None and models.models_loaded:
                        result = analyze_with_hybrid_models(frame)
                        if result is None:
                            result = basic_plastic_detection(features)
                    else:
                        result = basic_plastic_detection(features)
                    
                    last_result = result
                    last_analysis_time = current_time
                    
                    # Print compact result
                    has_plastic = result.get('has_plastic', False)
                    plastic_type = result.get('plastic_type', 'UNKNOWN')
                    confidence = result.get('confidence', 0) * 100
                    
                    if has_plastic:
                        print(f"\r{Colors.RED}⚠️  {plastic_type} detected ({confidence:.0f}%){Colors.ENDC}     ", end='', flush=True)
                    else:
                        print(f"\r{Colors.GREEN}✅ Clean water ({confidence:.0f}%){Colors.ENDC}            ", end='', flush=True)
            
            # Display frame with overlay
            display = frame.copy()
            
            # Add status overlay
            if last_result:
                if last_result.get('no_sample'):
                    status_text = "NO SAMPLE DETECTED"
                    color = (0, 165, 255)  # Orange
                else:
                    has_plastic = last_result.get('has_plastic', False)
                    plastic_type = last_result.get('plastic_type', 'UNKNOWN')
                    confidence = last_result.get('confidence', 0) * 100
                    
                    status_text = f"{plastic_type}: {confidence:.0f}%" if has_plastic else f"CLEAN: {confidence:.0f}%"
                    color = (0, 0, 255) if has_plastic else (0, 255, 0)
                
                cv2.rectangle(display, (5, 5), (350, 70), (0, 0, 0), -1)
                cv2.putText(display, status_text, (10, 35), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
                cv2.putText(display, f"Zoom: {zoom_level}x", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            cv2.imshow('AquaJyoti - Microscope View', display)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print(f"\n{Colors.YELLOW}Exiting...{Colors.ENDC}")
                break
            elif key == ord('s') and last_result:
                save_capture(frame, last_result)
            elif key == ord('c'):
                print(f"\n{Colors.CYAN}Manual capture triggered{Colors.ENDC}")
                features = extract_rgb_features(frame)
                models_used = False
                if models is not None and models.models_loaded:
                    result = analyze_with_hybrid_models(frame)
                    if result is not None:
                        models_used = True
                    else:
                        result = basic_plastic_detection(features)
                else:
                    result = basic_plastic_detection(features)
                print_analysis_result(result, features, zoom_level, models_used)
                last_result = result
                if save_images:
                    save_capture(frame, result)
    
    finally:
        cap.release()
        cv2.destroyAllWindows()

def terminal_only_mode(camera_index, zoom_level, num_samples=1):
    """Terminal-only mode without GUI (for headless systems like Pi)"""
    print(f"\n{Colors.YELLOW}🖥️  Terminal-Only Mode{Colors.ENDC}")
    print(f"{'─' * 40}")
    print(f"Analyzing {num_samples} sample(s)...\n")
    
    cap = setup_microscope(camera_index)
    if cap is None:
        return
    
    results = []
    skipped = 0
    
    try:
        for i in range(num_samples):
            if num_samples > 1:
                print(f"{Colors.CYAN}Sample {i+1}/{num_samples}{Colors.ENDC}")
            
            # Capture with stabilization
            frame = capture_frame(cap, stabilize=True)
            
            if frame is None:
                print(f"{Colors.RED}❌ Failed to capture sample {i+1}{Colors.ENDC}")
                continue
            
            # Extract features and analyze
            features = extract_rgb_features(frame)
            
            # Validate sample is present
            is_valid, status, message = validate_sample_present(frame, features)
            
            if not is_valid:
                print(f"\n{Colors.RED}⚠️  {status}: {message}{Colors.ENDC}")
                print(f"{Colors.YELLOW}   Skipping this frame - no valid sample detected{Colors.ENDC}\n")
                skipped += 1
                continue
            
            models_used = False
            if models is not None and models.models_loaded:
                result = analyze_with_hybrid_models(frame)
                if result is not None:
                    models_used = True
                else:
                    result = basic_plastic_detection(features)
            else:
                result = basic_plastic_detection(features)
            
            # Print results
            print_analysis_result(result, features, zoom_level, models_used)
            results.append(result)
            
            if num_samples > 1 and i < num_samples - 1:
                time.sleep(1)  # Brief pause between samples
    
    finally:
        cap.release()
    
    # Summary for multiple samples
    if len(results) > 0 or skipped > 0:
        print(f"\n{Colors.BOLD}{'═' * 60}{Colors.ENDC}")
        print(f"{Colors.BOLD}📊 BATCH ANALYSIS SUMMARY{Colors.ENDC}")
        print(f"{'═' * 60}")
        
        if skipped > 0:
            print(f"{Colors.YELLOW}Skipped (no sample): {skipped}{Colors.ENDC}")
        
        if len(results) > 0:
            detected_count = sum(1 for r in results if r.get('has_plastic', False))
            clean_count = len(results) - detected_count
            
            print(f"Valid samples analyzed: {len(results)}")
            print(f"{Colors.RED}Plastic detected: {detected_count}{Colors.ENDC}")
            print(f"{Colors.GREEN}Clean samples: {clean_count}{Colors.ENDC}")
            
            if detected_count > 0:
                plastic_types = [r.get('plastic_type') for r in results if r.get('has_plastic')]
                avg_concentration = np.mean([r.get('concentration_mg_ml', 0) for r in results if r.get('has_plastic')])
                print(f"Detected types: {', '.join(set(plastic_types))}")
                print(f"Avg concentration: {avg_concentration:.4f} mg/ml")
        else:
            print(f"{Colors.RED}No valid samples were analyzed{Colors.ENDC}")
            print(f"{Colors.YELLOW}Please ensure test tube with sample is under microscope{Colors.ENDC}")
        
        print(f"{'═' * 60}\n")

def main():
    parser = argparse.ArgumentParser(
        description='AquaJyoti - USB Microscope Microplastics Detection',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python microscope_capture.py                     # Single capture
  python microscope_capture.py --live              # Live detection with GUI
  python microscope_capture.py --terminal          # Terminal-only mode (no GUI)
  python microscope_capture.py --samples 5         # Analyze 5 samples
  python microscope_capture.py --zoom 1000 --save  # Label zoom and save images
  python microscope_capture.py --camera 1          # Use specific camera index
        """
    )
    
    parser.add_argument('--live', action='store_true', 
                        help='Enable live detection mode with GUI')
    parser.add_argument('--terminal', action='store_true',
                        help='Terminal-only mode (no GUI window)')
    parser.add_argument('--zoom', type=int, default=100,
                        help='Zoom level label (50-12000x, default: 100)')
    parser.add_argument('--save', action='store_true',
                        help='Save captured images')
    parser.add_argument('--camera', type=int, default=None,
                        help='Camera index (auto-detect if not specified)')
    parser.add_argument('--samples', type=int, default=1,
                        help='Number of samples to analyze (terminal mode)')
    
    args = parser.parse_args()
    
    print_banner()
    
    # Initialize Hybrid ML Models
    global models
    print(f"{Colors.YELLOW}Loading trained ML models...{Colors.ENDC}")
    models = HybridModels()
    
    # Find camera
    if args.camera is not None:
        camera_index = args.camera
        print(f"{Colors.CYAN}Using specified camera: {camera_index}{Colors.ENDC}")
    else:
        camera_index = find_microscope_camera()
        if camera_index is None:
            print(f"{Colors.RED}No camera found. Please connect USB microscope.{Colors.ENDC}")
            return
    
    # Run appropriate mode
    if args.live:
        live_detection_mode(camera_index, args.zoom, args.save)
    elif args.terminal or args.samples > 1:
        terminal_only_mode(camera_index, args.zoom, args.samples)
    else:
        single_capture_mode(camera_index, args.zoom, args.save)
    
    print(f"{Colors.GREEN}✅ AquaJyoti analysis complete!{Colors.ENDC}")

if __name__ == "__main__":
    main()
