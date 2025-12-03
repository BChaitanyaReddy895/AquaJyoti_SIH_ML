"""
Inference script for testing trained microplastics detection and classification models.
Loads all 6 trained models and performs 2-stage prediction with 3-level verification.
"""

import torch
import torch.nn as nn
import numpy as np
import pandas as pd
import pickle
from lightgbm import Booster
from catboost import CatBoostClassifier
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# MODEL ARCHITECTURES (same as training)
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
        encoder_layer = nn.TransformerEncoderLayer(d_model=hidden_dim, nhead=8, dim_feedforward=512, dropout=0.1, batch_first=True)
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=4)
        self.projection = nn.Sequential(nn.Linear(hidden_dim, 64), nn.ReLU(), nn.Linear(64, 32))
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
        encoder_layer = nn.TransformerEncoderLayer(d_model=hidden_dim, nhead=8, dim_feedforward=512, dropout=0.1, batch_first=True)
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=4)
        self.classifier = nn.Sequential(nn.Linear(hidden_dim, 64), nn.ReLU(), nn.Dropout(0.3), nn.Linear(64, num_classes))
        self.reconstructor = nn.Sequential(nn.Linear(hidden_dim, 256), nn.ReLU(), nn.Linear(256, input_dim))
    
    def forward(self, x):
        features = self.transformer(self.embedding(x.unsqueeze(1))).squeeze(1)
        return self.classifier(features), self.reconstructor(features)

# ============================================================================
# INFERENCE CLASS
# ============================================================================

class MicroplasticsInference:
    def __init__(self, model_dir='models_improved_pipeline'):
        self.model_dir = model_dir
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"🖥️  Using device: {self.device}")
        
        # Load metadata
        with open(f'{model_dir}/metadata.pkl', 'rb') as f:
            self.metadata = pickle.load(f)
        
        self.input_dim = self.metadata['input_dim']
        self.polymer_map = self.metadata['polymer_map']
        self.classes = self.metadata['classes']
        
        # Load scaler
        with open(f'{model_dir}/scaler.pkl', 'rb') as f:
            self.scaler = pickle.load(f)
        
        print("\n📦 Loading models...")
        self._load_detection_models()
        self._load_classification_models()
        print("✅ All models loaded successfully!\n")
        
    def _load_detection_models(self):
        """Load all 3 detection models"""
        # 1. Conformer Autoencoder
        self.conformer = ConformerAutoencoder(self.input_dim).to(self.device)
        self.conformer.load_state_dict(torch.load(f'{self.model_dir}/conformer_autoencoder.pth', map_location=self.device))
        self.conformer.eval()
        
        # Calculate threshold (95th percentile of training reconstruction errors)
        # This threshold is typically stored during training, using a default here
        self.conformer_threshold = 0.05  # Adjust based on your training results
        
        # 2. Deep SVDD
        self.deep_svdd = DeepSVDD(self.input_dim).to(self.device)
        self.deep_svdd.load_state_dict(torch.load(f'{self.model_dir}/deep_svdd.pth', map_location=self.device))
        # Note: center and radius should be stored separately, using placeholder
        self.deep_svdd.center = torch.zeros(64).to(self.device)  # Will be loaded from metadata
        self.radius = 10.0  # Will be loaded from metadata
        self.deep_svdd.eval()
        
        # 3. LightGBM
        self.lgbm_detector = Booster(model_file=f'{self.model_dir}/lightgbm_detection.txt')
        
        print("  ✓ Detection models loaded (Conformer, Deep SVDD, LightGBM)")
        
    def _load_classification_models(self):
        """Load all 3 classification models"""
        # 1. SupCon Transformer
        self.supcon = SupConTransformer(self.input_dim, num_classes=2).to(self.device)
        self.supcon.load_state_dict(torch.load(f'{self.model_dir}/supcon_transformer.pth', map_location=self.device))
        self.supcon.eval()
        
        # 2. Multi-Task Transformer
        self.multitask = MultiTaskTransformer(self.input_dim, num_classes=2).to(self.device)
        self.multitask.load_state_dict(torch.load(f'{self.model_dir}/multitask_transformer.pth', map_location=self.device))
        self.multitask.eval()
        
        # 3. CatBoost
        self.catboost = CatBoostClassifier()
        self.catboost.load_model(f'{self.model_dir}/catboost_classifier.cbm')
        
        print("  ✓ Classification models loaded (SupCon, Multi-Task, CatBoost)")
    
    def detect_plastic(self, X_scaled):
        """
        Stage 1: Detect if sample is plastic or non-plastic
        Returns: predictions (0=non-plastic, 1=plastic) and confidence scores
        """
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X_scaled).to(self.device)
            
            # 1. Conformer Autoencoder (anomaly detection)
            reconstructed = self.conformer(X_tensor).cpu().numpy()
            recon_errors = np.mean((X_scaled - reconstructed) ** 2, axis=1)
            conformer_preds = (recon_errors < self.conformer_threshold).astype(int)
            
            # 2. Deep SVDD (outlier detection)
            encoded = self.deep_svdd(X_tensor)
            distances = torch.sqrt(torch.sum((encoded - self.deep_svdd.center) ** 2, dim=1)).cpu().numpy()
            svdd_preds = (distances < self.radius).astype(int)
            
            # 3. LightGBM (direct classification)
            lgbm_probs = self.lgbm_detector.predict(X_scaled)
            lgbm_preds = (lgbm_probs > 0.5).astype(int)
        
        # Weighted ensemble voting (0.3, 0.3, 0.4)
        ensemble_preds = (0.3 * conformer_preds + 0.3 * svdd_preds + 0.4 * lgbm_preds) > 0.5
        
        # Calculate confidence as agreement percentage
        votes = np.stack([conformer_preds, svdd_preds, lgbm_preds], axis=1)
        confidence = np.mean(votes == ensemble_preds[:, None], axis=1)
        
        return ensemble_preds.astype(int), confidence
    
    def classify_polymer(self, X_scaled):
        """
        Stage 2: Classify plastic type (PE or PP)
        Returns: predictions (0=PE, 1=PP) and confidence scores
        """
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
        
        # Weighted ensemble voting (0.4, 0.3, 0.3)
        ensemble_preds = np.round(0.4 * supcon_preds + 0.3 * multitask_preds + 0.3 * catboost_preds).astype(int)
        
        # Calculate confidence as agreement percentage
        votes = np.stack([supcon_preds, multitask_preds, catboost_preds], axis=1)
        confidence = np.mean(votes == ensemble_preds[:, None], axis=1)
        
        return ensemble_preds, confidence
    
    def predict(self, X_raw):
        """
        Complete 2-stage prediction pipeline
        
        Args:
            X_raw: Raw spectral data (n_samples, n_features)
        
        Returns:
            results: List of dicts with prediction results for each sample
        """
        # Scale input
        X_scaled = self.scaler.transform(X_raw)
        
        # Stage 1: Detection
        is_plastic, detection_conf = self.detect_plastic(X_scaled)
        
        results = []
        for i in range(len(X_raw)):
            result = {
                'sample_id': i,
                'is_plastic': bool(is_plastic[i]),
                'detection_confidence': float(detection_conf[i])
            }
            
            # Stage 2: Classification (only if plastic detected)
            if is_plastic[i]:
                polymer_pred, polymer_conf = self.classify_polymer(X_scaled[i:i+1])
                result['polymer_type'] = self.classes[polymer_pred[0]]
                result['classification_confidence'] = float(polymer_conf[0])
            else:
                result['polymer_type'] = 'Non-plastic'
                result['classification_confidence'] = None
            
            results.append(result)
        
        return results

# ============================================================================
# TESTING FUNCTIONS
# ============================================================================

def test_on_csv(csv_path, wavelength='405nm'):
    """Test models on a CSV file with wavelength suffix"""
    print(f"📁 Loading test data from: {csv_path}")
    df = pd.read_csv(csv_path)
    
    # Extract features (all columns except 'Label' or 'Polymer')
    feature_cols = [col for col in df.columns if col not in ['Label', 'Polymer', 'polymer']]
    X_test = df[feature_cols].values
    
    # Get true labels if available
    if 'Polymer' in df.columns:
        y_true = df['Polymer'].values
        has_labels = True
    elif 'polymer' in df.columns:
        y_true = df['polymer'].values
        has_labels = True
    elif 'Label' in df.columns:
        y_true = df['Label'].values
        has_labels = True
    else:
        y_true = None
        has_labels = False
    
    print(f"📊 Test samples: {len(X_test)}, Features: {X_test.shape[1]}")
    
    # Initialize inference
    inferencer = MicroplasticsInference()
    
    # Make predictions
    print("\n🔮 Running predictions...")
    results = inferencer.predict(X_test)
    
    # Display results
    print("\n" + "=" * 80)
    print("PREDICTION RESULTS")
    print("=" * 80)
    
    plastic_count = sum(1 for r in results if r['is_plastic'])
    print(f"\n📊 Summary: {plastic_count}/{len(results)} samples detected as plastic\n")
    
    # Show first 10 predictions
    print("First 10 predictions:")
    print("-" * 80)
    for i, result in enumerate(results[:10]):
        status = "🟢 PLASTIC" if result['is_plastic'] else "🔴 NON-PLASTIC"
        print(f"Sample {i}: {status} (conf: {result['detection_confidence']:.2%})", end="")
        if result['is_plastic']:
            print(f" → {result['polymer_type']} (conf: {result['classification_confidence']:.2%})")
        else:
            print()
    
    # Calculate accuracy if labels available
    if has_labels:
        print("\n" + "=" * 80)
        print("ACCURACY METRICS")
        print("=" * 80)
        
        # Detection accuracy (assuming non-zero labels are plastics)
        if np.all(y_true != 0):  # All samples are plastics
            detection_acc = plastic_count / len(results)
            print(f"\n🔍 Detection Rate: {detection_acc:.2%} (all samples should be plastic)")
        
        # Classification accuracy (for plastic samples)
        plastic_results = [r for r in results if r['is_plastic']]
        if len(plastic_results) > 0 and isinstance(y_true[0], str):
            correct = sum(1 for i, r in enumerate(plastic_results) 
                         if i < len(y_true) and r['polymer_type'] == y_true[i])
            class_acc = correct / len(plastic_results)
            print(f"🧬 Classification Accuracy: {class_acc:.2%}")
    
    return results

def test_on_new_data(data_array):
    """
    Test models on new spectral data (numpy array)
    
    Args:
        data_array: numpy array of shape (n_samples, n_features=853)
    
    Returns:
        results: Prediction results
    """
    print(f"📊 Testing on {len(data_array)} new samples")
    
    # Initialize inference
    inferencer = MicroplasticsInference()
    
    # Make predictions
    results = inferencer.predict(data_array)
    
    # Display results
    print("\n" + "=" * 80)
    print("PREDICTION RESULTS")
    print("=" * 80)
    
    for result in results:
        status = "🟢 PLASTIC" if result['is_plastic'] else "🔴 NON-PLASTIC"
        print(f"\nSample {result['sample_id']}: {status}")
        print(f"  Detection confidence: {result['detection_confidence']:.2%}")
        if result['is_plastic']:
            print(f"  Polymer type: {result['polymer_type']}")
            print(f"  Classification confidence: {result['classification_confidence']:.2%}")
    
    return results

# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("MICROPLASTICS DETECTION & CLASSIFICATION - INFERENCE SCRIPT")
    print("=" * 80)
    print("\nThis script tests your trained models on new data.")
    print("\nAvailable test modes:")
    print("1. Test on marine_polymers.csv (original dataset)")
    print("2. Test on Demo_CSVs (new spectra files)")
    print("3. Test on custom CSV file")
    print("4. Test on numpy array (programmatic use)")
    
    mode = input("\nSelect mode (1-4): ").strip()
    
    if mode == '1':
        # Test on original dataset
        test_on_csv('marine_polymers.csv')
    
    elif mode == '2':
        # Test on demo files
        print("\nAvailable wavelengths: 405nm, 465nm, 525nm")
        wl = input("Select wavelength (405/465/525): ").strip()
        test_on_csv(f'Demo_CSVs/new_spectra_{wl}nm.csv', wavelength=f'{wl}nm')
    
    elif mode == '3':
        # Test on custom file
        csv_path = input("Enter CSV file path: ").strip()
        test_on_csv(csv_path)
    
    elif mode == '4':
        # Example: Test on random data
        print("\n📝 Example: Testing on 5 random samples (853 features each)")
        random_data = np.random.randn(5, 853)
        test_on_new_data(random_data)
    
    else:
        print("❌ Invalid mode selected")
    
    print("\n" + "=" * 80)
    print("✅ Inference complete!")
    print("=" * 80)
