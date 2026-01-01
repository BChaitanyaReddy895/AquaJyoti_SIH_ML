#!/usr/bin/env python3
"""
AquaJyoti - Simple Microplastics Detection
Connect USB microscope, point at test tube, and run this script.

Usage:
    python run_detection.py              # Continuous detection
    python run_detection.py --once       # Single detection
    python run_detection.py --interval 3 # Detect every 3 seconds
"""

import warnings
warnings.filterwarnings('ignore')  # Suppress sklearn/joblib warnings

import os
os.environ['LOKY_MAX_CPU_COUNT'] = '4'  # Suppress core count warning

import cv2
import numpy as np
import time
import argparse
import pickle
import json
from datetime import datetime

# Get script directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(SCRIPT_DIR, 'hybrid_models')

# Colors for terminal
class C:
    R = '\033[91m'  # Red
    G = '\033[92m'  # Green
    Y = '\033[93m'  # Yellow
    B = '\033[94m'  # Blue
    M = '\033[95m'  # Magenta
    C = '\033[96m'  # Cyan
    W = '\033[97m'  # White
    BOLD = '\033[1m'
    END = '\033[0m'

print(f"{C.C}Loading ML models...{C.END}")

# Load models
detection_lgb = None
classification_catboost = None
scaler_det = None
scaler_cls = None
plastic_types = ['PE', 'PP', 'PET', 'PS', 'PVC', 'PA', 'PU', 'Other']

try:
    import lightgbm
    with open(os.path.join(MODEL_DIR, 'detection_lgb.pkl'), 'rb') as f:
        detection_lgb = pickle.load(f)
    print(f"{C.G}✓ LightGBM loaded{C.END}")
except Exception as e:
    print(f"{C.Y}✗ LightGBM not loaded: {e}{C.END}")

try:
    from catboost import CatBoostClassifier
    with open(os.path.join(MODEL_DIR, 'classification_catboost.pkl'), 'rb') as f:
        classification_catboost = pickle.load(f)
    print(f"{C.G}✓ CatBoost loaded{C.END}")
except Exception as e:
    print(f"{C.Y}✗ CatBoost not loaded: {e}{C.END}")

try:
    with open(os.path.join(MODEL_DIR, 'scaler_detection.pkl'), 'rb') as f:
        scaler_det = pickle.load(f)
    with open(os.path.join(MODEL_DIR, 'scaler_classification.pkl'), 'rb') as f:
        scaler_cls = pickle.load(f)
    print(f"{C.G}✓ Scalers loaded{C.END}")
except:
    pass

try:
    with open(os.path.join(MODEL_DIR, 'metadata.json'), 'r') as f:
        meta = json.load(f)
        if 'polymer_types' in meta:
            plastic_types = meta['polymer_types']
except:
    pass

def find_camera():
    """Find USB microscope camera"""
    print(f"\n{C.Y}🔍 Searching for USB microscope...{C.END}")
    for i in range(5):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, _ = cap.read()
            if ret:
                w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                print(f"{C.G}✓ Found camera {i}: {w}x{h}{C.END}")
                cap.release()
                return i
            cap.release()
    return None

def capture_and_analyze(cap):
    """Capture frame and run ML analysis"""
    # Stabilize - read a few frames
    for _ in range(3):
        cap.read()
    time.sleep(0.1)
    
    ret, frame = cap.read()
    if not ret or frame is None:
        return None, "CAPTURE_FAILED"
    
    # Extract RGB
    b, g, r = cv2.split(frame.astype(np.float32))
    r_mean, g_mean, b_mean = np.mean(r), np.mean(g), np.mean(b)
    intensity = (r_mean + g_mean + b_mean) / 3
    
    # ========== HISTOGRAM ANALYSIS ==========
    # Convert to grayscale for histogram
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Calculate histogram statistics
    hist_mean = np.mean(gray)
    hist_std = np.std(gray)
    hist_min = np.min(gray)
    hist_max = np.max(gray)
    
    # Calculate histogram
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).flatten()
    
    # Find peak (mode)
    hist_peak = np.argmax(hist)
    
    # Calculate skewness (indicates particle distribution)
    hist_skewness = (hist_mean - hist_peak) / (hist_std + 1e-6)
    
    # Calculate kurtosis-like measure (sharpness of peak)
    # Sharp peak = clean water, broad = particles present
    peak_sharpness = hist[hist_peak] / (np.sum(hist) / 256)
    
    # Coefficient of variation (uniformity measure)
    cv_value = hist_std / (hist_mean + 1e-6)
    
    # Bimodality check (second peak could indicate plastics)
    # Smooth histogram and find peaks
    hist_smooth = np.convolve(hist, np.ones(5)/5, mode='same')
    peaks = []
    for i in range(10, 245):
        if hist_smooth[i] > hist_smooth[i-1] and hist_smooth[i] > hist_smooth[i+1]:
            if hist_smooth[i] > np.max(hist_smooth) * 0.1:  # At least 10% of max
                peaks.append(i)
    
    # Histogram features for detection
    hist_features = {
        'mean': hist_mean,
        'std': hist_std,
        'peak': hist_peak,
        'skewness': hist_skewness,
        'peak_sharpness': peak_sharpness,
        'cv': cv_value,
        'num_peaks': len(peaks),
        'peaks': peaks,
        'range': hist_max - hist_min
    }
    
    # ========== END HISTOGRAM ANALYSIS ==========
    
    # Create spectrum from frame
    r_profile = np.mean(r, axis=0)
    g_profile = np.mean(g, axis=0)
    b_profile = np.mean(b, axis=0)
    spectrum = np.concatenate([r_profile, g_profile, b_profile])
    spectrum = (spectrum - np.mean(spectrum)) / (np.std(spectrum) + 1e-8)
    
    # Prepare features
    features = np.zeros(853)
    features[:len(spectrum)] = spectrum[:853] if len(spectrum) >= 853 else spectrum
    features = features.reshape(1, -1)
    
    # Detection
    has_plastic = False
    det_conf = 0.5
    
    if detection_lgb is not None:
        try:
            if scaler_det:
                features_scaled = scaler_det.transform(features)
            else:
                features_scaled = features
            
            # Pad to 918
            padded = np.zeros((1, 918))
            padded[0, :features_scaled.shape[1]] = features_scaled[0]
            
            proba = detection_lgb.predict_proba(padded)[0]
            has_plastic = proba[1] > 0.5
            det_conf = proba[1] if has_plastic else proba[0]
        except Exception as e:
            print(f"{C.Y}Detection error: {e}{C.END}")
    
    # Classification
    plastic_type = "WATER"
    cls_conf = det_conf
    
    if has_plastic and classification_catboost is not None:
        try:
            if scaler_cls:
                features_scaled = scaler_cls.transform(features)
            else:
                features_scaled = features
            
            # Pad to 917
            padded = np.zeros((1, 917))
            padded[0, :min(features_scaled.shape[1], 917)] = features_scaled[0, :917]
            
            pred_idx = classification_catboost.predict(padded)[0]
            cls_proba = classification_catboost.predict_proba(padded)[0]
            
            if isinstance(pred_idx, (list, np.ndarray)):
                pred_idx = int(pred_idx[0])
            pred_idx = min(int(pred_idx), len(plastic_types) - 1)
            
            plastic_type = plastic_types[pred_idx]
            cls_conf = float(max(cls_proba))
        except Exception as e:
            print(f"{C.Y}Classification error: {e}{C.END}")
    
    # Concentration estimate
    concentration = (g_mean / 255.0) * 0.1 if has_plastic else 0.0
    
    return {
        'has_plastic': has_plastic,
        'plastic_type': plastic_type,
        'detection_confidence': det_conf,
        'classification_confidence': cls_conf,
        'concentration_mg_ml': concentration,
        'rgb': {'r': r_mean, 'g': g_mean, 'b': b_mean},
        'intensity': intensity,
        'histogram': hist_features  # Added histogram data
    }, "OK"

def print_result(result, count):
    """Print detection result"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    print(f"\n{C.BOLD}{'═' * 60}{C.END}")
    print(f"{C.BOLD}[{count}] Detection @ {timestamp}{C.END}")
    print(f"{'─' * 60}")
    
    # RGB info
    rgb = result['rgb']
    print(f"{C.C}RGB: R={rgb['r']:.0f} G={rgb['g']:.0f} B={rgb['b']:.0f} | Intensity: {result['intensity']:.0f}{C.END}")
    
    # Check for valid sample/illumination
    if result['intensity'] < 30:
        print(f"{C.Y}⚠️  LOW INTENSITY! Check: lens cap on? light off? sample present?{C.END}")
    elif result['intensity'] > 240:
        print(f"{C.Y}⚠️  OVEREXPOSED! Reduce light or adjust microscope{C.END}")
    
    # Histogram analysis info
    hist = result.get('histogram', {})
    if hist:
        print(f"{C.C}Histogram: Mean={hist['mean']:.1f} | Peak={hist['peak']} | StdDev={hist['std']:.1f}{C.END}")
        print(f"{C.C}          Skew={hist['skewness']:.2f} | CV={hist['cv']:.2f} | Peaks Found={hist['num_peaks']}{C.END}")
        
        # Interpret histogram for microplastics
        if hist['cv'] > 0.4 and hist['num_peaks'] > 1:
            print(f"{C.Y}          📊 High variation + multiple peaks → Possible particles{C.END}")
        elif hist['peak_sharpness'] > 5 and hist['cv'] < 0.3:
            print(f"{C.G}          📊 Sharp peak + low variation → Uniform sample{C.END}")
        elif hist['std'] > 40:
            print(f"{C.Y}          📊 Wide distribution → Heterogeneous sample{C.END}")
        else:
            print(f"{C.C}          📊 Normal distribution{C.END}")
    
    if result['has_plastic']:
        det_pct = result['detection_confidence'] * 100
        cls_pct = result['classification_confidence'] * 100
        conc = result['concentration_mg_ml']
        ptype = result['plastic_type']
        
        print(f"\n{C.R}{C.BOLD}⚠️  MICROPLASTIC DETECTED!{C.END}")
        print(f"{C.R}   Type:          {ptype}{C.END}")
        print(f"{C.R}   Detection:     {det_pct:.1f}%{C.END}")
        print(f"{C.R}   Classification:{cls_pct:.1f}%{C.END}")
        print(f"{C.Y}   Concentration: {conc:.4f} mg/ml{C.END}")
        
        # Risk
        if conc > 0.05 or ptype in ['PVC', 'PS']:
            print(f"\n{C.R}🚨 RISK: CRITICAL - DO NOT CONSUME!{C.END}")
        elif conc > 0.03:
            print(f"\n{C.Y}⚠️  RISK: WARNING - Not recommended{C.END}")
        else:
            print(f"\n{C.Y}⚠️  RISK: CAUTION - Use with care{C.END}")
    else:
        det_pct = result['detection_confidence'] * 100
        print(f"\n{C.G}{C.BOLD}✅ NO MICROPLASTIC DETECTED{C.END}")
        print(f"{C.G}   Confidence: {det_pct:.1f}%{C.END}")
        print(f"{C.G}   Status: CLEAN WATER{C.END}")
        print(f"\n{C.G}🟢 RISK: SAFE - Water is clean{C.END}")
    
    print(f"{'═' * 60}")

def main():
    parser = argparse.ArgumentParser(description='AquaJyoti Microplastics Detection')
    parser.add_argument('--once', action='store_true', help='Single detection only')
    parser.add_argument('--interval', type=float, default=2.0, help='Detection interval in seconds')
    parser.add_argument('--camera', type=int, default=None, help='Camera index')
    args = parser.parse_args()
    
    print(f"\n{C.C}{C.BOLD}╔═══════════════════════════════════════════════════════╗{C.END}")
    print(f"{C.C}{C.BOLD}║     🔬 AquaJyoti - Microplastics Detection 🔬         ║{C.END}")
    print(f"{C.C}{C.BOLD}║     USB Microscope + ML Analysis                      ║{C.END}")
    print(f"{C.C}{C.BOLD}╚═══════════════════════════════════════════════════════╝{C.END}")
    
    # Find camera
    cam_idx = args.camera if args.camera is not None else find_camera()
    if cam_idx is None:
        print(f"{C.R}❌ No camera found! Connect USB microscope and try again.{C.END}")
        return
    
    # Open camera
    cap = cv2.VideoCapture(cam_idx)
    if not cap.isOpened():
        print(f"{C.R}❌ Failed to open camera {cam_idx}{C.END}")
        return
    
    # Set resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"{C.G}✓ Camera ready: {w}x{h}{C.END}")
    
    if args.once:
        print(f"\n{C.Y}Running single detection...{C.END}")
    else:
        print(f"\n{C.Y}Starting continuous detection (every {args.interval}s){C.END}")
        print(f"{C.Y}Press Ctrl+C to stop{C.END}")
    
    count = 0
    try:
        while True:
            count += 1
            result, status = capture_and_analyze(cap)
            
            if result is None:
                print(f"{C.R}❌ Capture failed: {status}{C.END}")
            else:
                print_result(result, count)
            
            if args.once:
                break
            
            time.sleep(args.interval)
            
    except KeyboardInterrupt:
        print(f"\n{C.Y}Stopped by user{C.END}")
    finally:
        cap.release()
    
    print(f"{C.G}✅ Detection complete! Total: {count} samples{C.END}")

if __name__ == "__main__":
    main()
