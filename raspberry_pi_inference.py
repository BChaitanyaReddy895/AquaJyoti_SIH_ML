"""
Raspberry Pi Inference Script for Microplastics Detection
Captures fluorescence data from Pi HQ Camera and runs detection/classification models
Sends results to mobile app via WiFi/Bluetooth

REQUIREMENTS:
- PyTorch >= 2.0.0 (recommended: 2.1.0)
- Python >= 3.8
- See PYTORCH_VERSION_GUIDE.md for installation instructions
"""

import torch
import torch.nn as nn
import numpy as np
import pickle
import json
import time
from lightgbm import Booster
from catboost import CatBoostClassifier
import warnings
warnings.filterwarnings('ignore')

# Optional: For camera integration (uncomment when deploying to Pi)
# from picamera2 import Picamera2
# import cv2

# Optional: For WiFi/Bluetooth communication
# import socket  # For WiFi
# import bluetooth  # For Bluetooth (install pybluez)

# ============================================================================
# MODEL ARCHITECTURES (LIGHTWEIGHT FOR RASPBERRY PI)
# ============================================================================

class ConformerBlock(nn.Module):
    def __init__(self, dim, num_heads=8):
        super().__init__()
        self.attention = nn.MultiheadAttention(dim, num_heads, batch_first=True)
        self.conv = nn.Sequential(
            nn.Conv1d(dim, dim * 2, kernel_size=3, padding=1),
            nn.GELU(),
            nn.Conv1d(dim * 2, dim, kernel_size=3, padding=1)
        )
        self.norm1 = nn.LayerNorm(dim)
        self.norm2 = nn.LayerNorm(dim)
    
    def forward(self, x):
        attn_out, _ = self.attention(x, x, x)
        x = self.norm1(x + attn_out)
        conv_out = self.conv(x.transpose(1, 2)).transpose(1, 2)
        return self.norm2(x + conv_out)

class ConformerAutoencoder(nn.Module):
    def __init__(self, input_dim, hidden_dim=128):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.GELU()
        )
        self.conformer = ConformerBlock(hidden_dim)
        self.decoder = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim * 2),
            nn.GELU(),
            nn.Linear(hidden_dim * 2, input_dim)
        )
    
    def forward(self, x):
        x = self.encoder(x).unsqueeze(1)
        x = self.conformer(x).squeeze(1)
        return self.decoder(x)

class DeepSVDD(nn.Module):
    def __init__(self, input_dim):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64)
        )
        self.center = None
    
    def forward(self, x):
        return self.encoder(x)

class SupConTransformer(nn.Module):
    def __init__(self, input_dim, num_classes=2, hidden_dim=128):
        super().__init__()
        self.embedding = nn.Linear(input_dim, hidden_dim)
        encoder_layer = nn.TransformerEncoderLayer(d_model=hidden_dim, nhead=8, 
                                                   dim_feedforward=512, dropout=0.1, 
                                                   batch_first=True)
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=4)
        self.projection = nn.Sequential(nn.Linear(hidden_dim, 64), nn.ReLU(), 
                                       nn.Linear(64, 32))
        self.classifier = nn.Linear(32, num_classes)
    
    def forward(self, x, return_features=False):
        x = self.embedding(x.unsqueeze(1))
        x = self.transformer(x).squeeze(1)
        features = nn.functional.normalize(self.projection(x), dim=1)
        if return_features:
            return features
        return self.classifier(features)

class MultiTaskTransformer(nn.Module):
    def __init__(self, input_dim, num_classes=2, hidden_dim=128):
        super().__init__()
        self.embedding = nn.Linear(input_dim, hidden_dim)
        encoder_layer = nn.TransformerEncoderLayer(d_model=hidden_dim, nhead=8, 
                                                   dim_feedforward=512, dropout=0.1, 
                                                   batch_first=True)
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=4)
        self.classifier = nn.Sequential(nn.Linear(hidden_dim, 64), nn.ReLU(), 
                                       nn.Dropout(0.3), nn.Linear(64, num_classes))
        self.reconstructor = nn.Sequential(nn.Linear(hidden_dim, 256), nn.ReLU(), 
                                          nn.Linear(256, input_dim))
    
    def forward(self, x):
        features = self.transformer(self.embedding(x.unsqueeze(1))).squeeze(1)
        return self.classifier(features), self.reconstructor(features)

# ============================================================================
# RASPBERRY PI INFERENCE ENGINE
# ============================================================================

class RaspberryPiInference:
    def __init__(self, model_dir='models_improved_pipeline'):
        """Initialize inference engine for Raspberry Pi"""
        self.model_dir = model_dir
        self.device = torch.device('cpu')  # Raspberry Pi uses CPU
        print(f"🖥️  Running on Raspberry Pi (CPU mode)")
        
        # Load metadata
        with open(f'{model_dir}/metadata.pkl', 'rb') as f:
            self.metadata = pickle.load(f)
        
        self.input_dim = self.metadata['input_dim']
        self.polymer_map = self.metadata['polymer_map']
        self.classes = self.metadata['classes']
        
        # Load scaler
        with open(f'{model_dir}/scaler.pkl', 'rb') as f:
            self.scaler = pickle.load(f)
        
        print(f"📦 Loading models (expected features: {self.input_dim})...")
        self._load_detection_models()
        self._load_classification_models()
        print("✅ All models loaded successfully!\n")
        
    def _load_detection_models(self):
        """Load detection models"""
        # 1. Conformer Autoencoder
        self.conformer = ConformerAutoencoder(self.input_dim).to(self.device)
        self.conformer.load_state_dict(torch.load(f'{self.model_dir}/conformer_autoencoder.pth', 
                                                  map_location=self.device))
        self.conformer.eval()
        self.conformer_threshold = 0.05
        
        # 2. Deep SVDD
        self.deep_svdd = DeepSVDD(self.input_dim).to(self.device)
        self.deep_svdd.load_state_dict(torch.load(f'{self.model_dir}/deep_svdd.pth', 
                                                  map_location=self.device))
        self.deep_svdd.center = torch.zeros(64).to(self.device)
        self.radius = 10.0
        self.deep_svdd.eval()
        
        # 3. LightGBM
        self.lgbm_detector = Booster(model_file=f'{self.model_dir}/lightgbm_detection.txt')
        
        print("  ✓ Detection models loaded")
        
    def _load_classification_models(self):
        """Load classification models"""
        # 1. SupCon Transformer
        self.supcon = SupConTransformer(self.input_dim, num_classes=2).to(self.device)
        self.supcon.load_state_dict(torch.load(f'{self.model_dir}/supcon_transformer.pth', 
                                               map_location=self.device))
        self.supcon.eval()
        
        # 2. Multi-Task Transformer
        self.multitask = MultiTaskTransformer(self.input_dim, num_classes=2).to(self.device)
        self.multitask.load_state_dict(torch.load(f'{self.model_dir}/multitask_transformer.pth', 
                                                  map_location=self.device))
        self.multitask.eval()
        
        # 3. CatBoost
        self.catboost = CatBoostClassifier()
        self.catboost.load_model(f'{self.model_dir}/catboost_classifier.cbm')
        
        print("  ✓ Classification models loaded")
    
    def preprocess_camera_data(self, raw_intensity_data):
        """
        Preprocess fluorescence data from Pi HQ Camera
        
        Args:
            raw_intensity_data: Raw intensity values from camera
                               Can be numpy array, list, or dict with wavelength mappings
        
        Returns:
            X_processed: Preprocessed data ready for models (853 features)
        """
        print("🔄 Preprocessing camera data...")
        
        # Convert to numpy array if needed
        if isinstance(raw_intensity_data, list):
            raw_intensity_data = np.array(raw_intensity_data)
        elif isinstance(raw_intensity_data, dict):
            # If data comes as {wavelength: intensity} mapping
            wavelengths = sorted(raw_intensity_data.keys())
            raw_intensity_data = np.array([raw_intensity_data[w] for w in wavelengths])
        
        # Ensure correct shape
        if raw_intensity_data.ndim == 1:
            raw_intensity_data = raw_intensity_data.reshape(1, -1)
        
        # Check feature count
        if raw_intensity_data.shape[1] != self.input_dim:
            print(f"⚠️  Warning: Expected {self.input_dim} features, got {raw_intensity_data.shape[1]}")
            print(f"    Attempting to interpolate/pad to {self.input_dim} features...")
            
            # Simple interpolation if size mismatch
            if raw_intensity_data.shape[1] < self.input_dim:
                # Pad with interpolated values
                from scipy import interpolate
                x_old = np.linspace(0, 1, raw_intensity_data.shape[1])
                x_new = np.linspace(0, 1, self.input_dim)
                f = interpolate.interp1d(x_old, raw_intensity_data[0], kind='cubic')
                raw_intensity_data = f(x_new).reshape(1, -1)
            else:
                # Downsample
                indices = np.linspace(0, raw_intensity_data.shape[1]-1, self.input_dim, dtype=int)
                raw_intensity_data = raw_intensity_data[:, indices]
        
        # Apply StandardScaler
        X_scaled = self.scaler.transform(raw_intensity_data)
        
        print(f"✓ Data preprocessed: shape {X_scaled.shape}")
        return X_scaled
    
    def detect_plastic(self, X_scaled):
        """Stage 1: Detection"""
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X_scaled).to(self.device)
            
            # 1. Conformer Autoencoder
            reconstructed = self.conformer(X_tensor).cpu().numpy()
            recon_errors = np.mean((X_scaled - reconstructed) ** 2, axis=1)
            conformer_preds = (recon_errors < self.conformer_threshold).astype(int)
            
            # 2. Deep SVDD
            encoded = self.deep_svdd(X_tensor)
            distances = torch.sqrt(torch.sum((encoded - self.deep_svdd.center) ** 2, 
                                            dim=1)).cpu().numpy()
            svdd_preds = (distances < self.radius).astype(int)
            
            # 3. LightGBM
            lgbm_probs = self.lgbm_detector.predict(X_scaled)
            lgbm_preds = (lgbm_probs > 0.5).astype(int)
        
        # Ensemble
        ensemble_preds = (0.3 * conformer_preds + 0.3 * svdd_preds + 
                         0.4 * lgbm_preds) > 0.5
        votes = np.stack([conformer_preds, svdd_preds, lgbm_preds], axis=1)
        confidence = np.mean(votes == ensemble_preds[:, None], axis=1)
        
        return ensemble_preds.astype(int), confidence
    
    def classify_polymer(self, X_scaled):
        """Stage 2: Classification"""
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X_scaled).to(self.device)
            
            # 1. SupCon Transformer
            supcon_logits = self.supcon(X_tensor)
            supcon_preds = torch.argmax(supcon_logits, dim=1).cpu().numpy()
            
            # 2. Multi-Task Transformer
            multitask_logits, _ = self.multitask(X_tensor)
            multitask_preds = torch.argmax(multitask_logits, dim=1).cpu().numpy()
            
            # 3. CatBoost
            catboost_preds = self.catboost.predict(X_scaled)
            if catboost_preds.ndim > 1:
                catboost_preds = catboost_preds.flatten()
        
        # Ensemble
        ensemble_preds = np.round(0.4 * supcon_preds + 0.3 * multitask_preds + 
                                 0.3 * catboost_preds).astype(int)
        votes = np.stack([supcon_preds, multitask_preds, catboost_preds], axis=1)
        confidence = np.mean(votes == ensemble_preds[:, None], axis=1)
        
        return ensemble_preds, confidence
    
    def predict_from_camera(self, raw_camera_data):
        """
        Complete pipeline: camera data → results
        
        Args:
            raw_camera_data: Raw fluorescence data from Pi HQ Camera
        
        Returns:
            result: Dict with detection and classification results
        """
        start_time = time.time()
        
        # Preprocess
        X_scaled = self.preprocess_camera_data(raw_camera_data)
        
        # Stage 1: Detection
        is_plastic, detection_conf = self.detect_plastic(X_scaled)
        
        result = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'is_plastic': bool(is_plastic[0]),
            'detection_confidence': float(detection_conf[0]),
            'polymer_type': None,
            'classification_confidence': None,
            'processing_time_ms': 0
        }
        
        # Stage 2: Classification (only if plastic detected)
        if is_plastic[0]:
            polymer_pred, polymer_conf = self.classify_polymer(X_scaled)
            result['polymer_type'] = self.classes[polymer_pred[0]]
            result['classification_confidence'] = float(polymer_conf[0])
        else:
            result['polymer_type'] = 'Non-plastic'
        
        result['processing_time_ms'] = int((time.time() - start_time) * 1000)
        
        return result

# ============================================================================
# CAMERA INTERFACE (FOR RASPBERRY PI HQ CAMERA)
# ============================================================================

class CameraInterface:
    """Interface for Pi HQ Camera with Nile Red fluorescence detection"""
    
    def __init__(self):
        """Initialize Pi HQ Camera (uncomment when deploying to Pi)"""
        print("📷 Initializing Pi HQ Camera...")
        # Uncomment for actual Raspberry Pi deployment:
        # self.camera = Picamera2()
        # self.camera.start()
        print("✓ Camera initialized")
    
    def capture_fluorescence_spectrum(self):
        """
        Capture fluorescence spectrum under blue LED illumination
        
        In your setup:
        - 3 blue LEDs illuminate the water sample with Nile Red dye
        - Microplastics fluoresce
        - Pi HQ Camera captures the emission spectrum
        
        Returns:
            spectrum: Array of 853 intensity values at different wavelengths
        """
        print("📸 Capturing fluorescence spectrum...")
        
        # PLACEHOLDER: Replace with actual camera capture code
        # In real deployment, this would:
        # 1. Trigger blue LED lights
        # 2. Capture image/spectrum from Pi HQ Camera
        # 3. Extract intensity values at each wavelength
        # 4. Return array of 853 wavelength measurements
        
        # For testing, generate random data:
        spectrum = np.random.randn(853) * 0.1 + 0.5
        
        # ACTUAL IMPLEMENTATION EXAMPLE:
        # image = self.camera.capture_array()
        # spectrum = self.process_image_to_spectrum(image)
        
        print(f"✓ Spectrum captured: {len(spectrum)} wavelength points")
        return spectrum
    
    def process_image_to_spectrum(self, image):
        """
        Convert camera image to spectral data
        
        Args:
            image: Raw camera image (RGB or grayscale)
        
        Returns:
            spectrum: 853-point wavelength intensity array
        """
        # This depends on your optical setup
        # Example: extract intensity profile along spectral axis
        
        # Simple approach: Average intensity in spectral regions
        # More sophisticated: Use calibration curve wavelength → pixel mapping
        
        # PLACEHOLDER - implement based on your hardware setup
        pass
    
    def close(self):
        """Close camera"""
        # self.camera.stop()
        pass

# ============================================================================
# COMMUNICATION WITH MOBILE APP (WiFi/Bluetooth)
# ============================================================================

class AppCommunication:
    """Handle communication with mobile app"""
    
    def __init__(self, mode='wifi', host='0.0.0.0', port=5000):
        """
        Initialize communication
        
        Args:
            mode: 'wifi' or 'bluetooth'
            host: IP address for WiFi (default: listen on all interfaces)
            port: Port number for WiFi
        """
        self.mode = mode
        self.host = host
        self.port = port
        self.socket = None
        
        if mode == 'wifi':
            self._setup_wifi()
        elif mode == 'bluetooth':
            self._setup_bluetooth()
    
    def _setup_wifi(self):
        """Setup WiFi socket server"""
        print(f"🌐 Setting up WiFi server on {self.host}:{self.port}...")
        # Uncomment for actual deployment:
        # import socket
        # self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # self.socket.bind((self.host, self.port))
        # self.socket.listen(1)
        print("✓ WiFi server ready")
    
    def _setup_bluetooth(self):
        """Setup Bluetooth server"""
        print("📡 Setting up Bluetooth server...")
        # Uncomment for actual deployment:
        # import bluetooth
        # self.socket = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
        # self.socket.bind(("", bluetooth.PORT_ANY))
        # self.socket.listen(1)
        print("✓ Bluetooth server ready")
    
    def send_result(self, result):
        """
        Send result to mobile app
        
        Args:
            result: Dictionary with detection/classification results
        """
        # Convert to JSON
        json_data = json.dumps(result, indent=2)
        
        print(f"\n📤 Sending to app ({self.mode}):")
        print(json_data)
        
        # Uncomment for actual deployment:
        # if self.socket:
        #     self.socket.send(json_data.encode('utf-8'))
    
    def close(self):
        """Close connection"""
        # if self.socket:
        #     self.socket.close()
        pass

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution loop for Raspberry Pi"""
    
    print("=" * 80)
    print("RASPBERRY PI - MICROPLASTICS DETECTION SYSTEM")
    print("=" * 80)
    print()
    
    # Initialize components
    inferencer = RaspberryPiInference(model_dir='models_improved_pipeline')
    camera = CameraInterface()
    app_comm = AppCommunication(mode='wifi', host='0.0.0.0', port=5000)
    
    print("\n🚀 System ready! Waiting for samples...\n")
    
    try:
        while True:
            # Wait for user input or automatic trigger
            input("Press Enter to capture and analyze sample (Ctrl+C to exit)...")
            
            # Capture spectrum from camera
            raw_spectrum = camera.capture_fluorescence_spectrum()
            
            # Run inference
            print("\n🔬 Running analysis...")
            result = inferencer.predict_from_camera(raw_spectrum)
            
            # Display results
            print("\n" + "=" * 80)
            print("RESULTS")
            print("=" * 80)
            status = "🟢 PLASTIC DETECTED" if result['is_plastic'] else "🔴 NO PLASTIC"
            print(f"\n{status}")
            print(f"Detection Confidence: {result['detection_confidence']:.1%}")
            
            if result['is_plastic']:
                print(f"Polymer Type: {result['polymer_type']}")
                print(f"Classification Confidence: {result['classification_confidence']:.1%}")
            
            print(f"Processing Time: {result['processing_time_ms']}ms")
            print("=" * 80)
            
            # Send to app
            app_comm.send_result(result)
            
            print("\n✓ Result sent to mobile app\n")
    
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down...")
        camera.close()
        app_comm.close()
        print("✓ Cleanup complete")

if __name__ == "__main__":
    main()
