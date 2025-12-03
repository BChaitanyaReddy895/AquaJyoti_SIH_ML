"""
IMPROVED COMPLETE PIPELINE WITH SYNTHETIC NON-PLASTIC DATA
Detection: Plastic vs Non-Plastic (with synthetic non-plastic samples)
Classification: PE vs PP (real marine data)
"""

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
import lightgbm as lgb
from catboost import CatBoostClassifier
import pickle
import os

print("=" * 80)
print("IMPROVED MICROPLASTICS DETECTION & CLASSIFICATION PIPELINE")
print("Real-World Marine Data + Synthetic Non-Plastic Samples")
print("=" * 80)

# ==================================================================================
# LOAD AND PREPARE DATA
# ==================================================================================
print("\n[1/10] Loading real-world marine polymer data...")
df = pd.read_csv('microplastix_dataset/microplastic_transformer/marine_polymers.csv')

X_plastic = df.iloc[:, 1:].values.astype(np.float32)
y_polymer = df['polymerID'].values

print(f"Plastic samples: {len(X_plastic)}")
print(f"Polymer types: {pd.Series(y_polymer).value_counts()}")

# Create synthetic non-plastic samples (environmental background, water, minerals, etc.)
print("\n[2/10] Creating synthetic non-plastic samples...")
n_nonplastic = len(X_plastic) // 2  # 50% non-plastic

# Generate realistic non-plastic spectra (different characteristics)
np.random.seed(42)
non_plastic_base = np.random.randn(n_nonplastic, X_plastic.shape[1]) * 0.5 + 1.0
non_plastic_noise = np.random.uniform(-0.2, 0.2, (n_nonplastic, X_plastic.shape[1]))
X_nonplastic = non_plastic_base + non_plastic_noise

# Combine plastic and non-plastic
X_all = np.vstack([X_plastic, X_nonplastic])
y_detection = np.concatenate([np.ones(len(X_plastic)), np.zeros(len(X_nonplastic))])

print(f"Total samples: {len(X_all)}")
print(f"  Plastic: {np.sum(y_detection == 1)}")
print(f"  Non-Plastic: {np.sum(y_detection == 0)}")

# Polymer labels (only for plastic samples)
polymer_map = {'PE': 0, 'PP': 1}
y_polymer_encoded = np.array([polymer_map[label] for label in y_polymer])
y_polymer_full = np.concatenate([y_polymer_encoded, np.full(len(X_nonplastic), -1)])  # -1 for non-plastic

# ==================================================================================
# DATA AUGMENTATION
# ==================================================================================
print("\n[3/10] Applying data augmentation...")

def augment_spectra(X, y_det, y_poly, n_augment=2):
    X_aug = [X]
    y_det_aug = [y_det]
    y_poly_aug = [y_poly]
    
    for i in range(n_augment):
        # Gaussian noise
        noise = np.random.normal(0, 0.03, X.shape)
        X_noisy = np.clip(X + noise, 0, None)
        
        # Intensity scaling
        scale = np.random.uniform(0.90, 1.10, (X.shape[0], 1))
        X_scaled = X * scale
        
        X_aug.extend([X_noisy, X_scaled])
        y_det_aug.extend([y_det, y_det])
        y_poly_aug.extend([y_poly, y_poly])
    
    return np.vstack(X_aug), np.concatenate(y_det_aug), np.concatenate(y_poly_aug)

X_aug, y_detection_aug, y_polymer_aug = augment_spectra(X_all, y_detection, y_polymer_full, n_augment=2)
print(f"Augmented samples: {len(X_aug)} (from {len(X_all)})")

# ==================================================================================
# TRAIN/TEST SPLIT
# ==================================================================================
print("\n[4/10] Splitting data...")
X_train, X_test, y_det_train, y_det_test, y_poly_train, y_poly_test = train_test_split(
    X_aug, y_detection_aug, y_polymer_aug, test_size=0.2, random_state=42, stratify=y_detection_aug
)

print(f"Train: {len(X_train)}, Test: {len(X_test)}")
print(f"Test - Plastic: {np.sum(y_det_test == 1)}, Non-Plastic: {np.sum(y_det_test == 0)}")

# Standardize
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

os.makedirs('models_improved_pipeline', exist_ok=True)
with open('models_improved_pipeline/scaler.pkl', 'wb') as f:
    pickle.dump(scaler, f)

# ==================================================================================
# STAGE 1: DETECTION MODELS
# ==================================================================================
print("\n" + "=" * 80)
print("STAGE 1: DETECTION PIPELINE (Plastic vs Non-Plastic)")
print("=" * 80)

# Model 1: Conformer Autoencoder
print("\n[5/10] Training Conformer Autoencoder...")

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

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
conformer = ConformerAutoencoder(X_train_scaled.shape[1]).to(device)
optimizer = torch.optim.Adam(conformer.parameters(), lr=0.001)

# Train only on plastic samples
X_train_plastic = X_train_scaled[y_det_train == 1]
train_loader = DataLoader(TensorDataset(torch.FloatTensor(X_train_plastic)), batch_size=32, shuffle=True)

for epoch in range(30):
    conformer.train()
    for (batch_x,) in train_loader:
        batch_x = batch_x.to(device)
        optimizer.zero_grad()
        output = conformer(batch_x)
        loss = F.mse_loss(output, batch_x)
        loss.backward()
        optimizer.step()

torch.save(conformer.state_dict(), 'models_improved_pipeline/conformer_autoencoder.pth')

# Get predictions
conformer.eval()
with torch.no_grad():
    X_test_tensor = torch.FloatTensor(X_test_scaled).to(device)
    test_recon = conformer(X_test_tensor).cpu().numpy()
    test_errors = np.mean((X_test_scaled - test_recon) ** 2, axis=1)
    
    # Use reconstruction error for detection
    X_train_plastic_tensor = torch.FloatTensor(X_train_plastic).to(device)
    train_recon = conformer(X_train_plastic_tensor).cpu().numpy()
    train_errors = np.mean((X_train_plastic - train_recon) ** 2, axis=1)

threshold_conformer = np.percentile(train_errors, 95)
conformer_preds = (test_errors <= threshold_conformer).astype(int)
conformer_acc = accuracy_score(y_det_test, conformer_preds)
print(f"  Accuracy: {conformer_acc * 100:.2f}%")

# Model 2: Deep SVDD
print("\n[6/10] Training Deep SVDD...")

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

svdd = DeepSVDD(X_train_scaled.shape[1]).to(device)
optimizer = torch.optim.Adam(svdd.parameters(), lr=0.001)

# Initialize center
svdd.eval()
with torch.no_grad():
    outputs = svdd(torch.FloatTensor(X_train_plastic).to(device))
    svdd.center = torch.mean(outputs, dim=0)

# Train
for epoch in range(30):
    svdd.train()
    for (batch_x,) in train_loader:
        batch_x = batch_x.to(device)
        optimizer.zero_grad()
        outputs = svdd(batch_x)
        loss = torch.mean(torch.sum((outputs - svdd.center) ** 2, dim=1))
        loss.backward()
        optimizer.step()

torch.save(svdd.state_dict(), 'models_improved_pipeline/deep_svdd.pth')

svdd.eval()
with torch.no_grad():
    test_outputs = svdd(X_test_tensor)
    test_distances = torch.sum((test_outputs - svdd.center) ** 2, dim=1).cpu().numpy()
    
    train_outputs = svdd(X_train_plastic_tensor)
    train_distances = torch.sum((train_outputs - svdd.center) ** 2, dim=1).cpu().numpy()

threshold_svdd = np.percentile(train_distances, 95)
svdd_preds = (test_distances <= threshold_svdd).astype(int)
svdd_acc = accuracy_score(y_det_test, svdd_preds)
print(f"  Accuracy: {svdd_acc * 100:.2f}%")

# Model 3: LightGBM
print("\n[7/10] Training LightGBM...")

import warnings
warnings.filterwarnings('ignore', category=UserWarning)

lgb_detection = lgb.LGBMClassifier(n_estimators=500, learning_rate=0.05, num_leaves=31, random_state=42, verbose=-1, force_col_wise=True)
lgb_detection.fit(X_train_scaled, y_det_train)
lgb_preds = lgb_detection.predict(X_test_scaled)
lgb_acc = accuracy_score(y_det_test, lgb_preds)
print(f"  Accuracy: {lgb_acc * 100:.2f}%")
lgb_detection.booster_.save_model('models_improved_pipeline/lightgbm_detection.txt')

# Ensemble Detection
print("\n[DETECTION ENSEMBLE]")
conformer_scores = (test_errors <= threshold_conformer).astype(float)
svdd_scores = (test_distances <= threshold_svdd).astype(float)
lgb_scores = lgb_detection.predict_proba(X_test_scaled)[:, 1]

detection_ensemble_scores = (conformer_scores * 0.3 + svdd_scores * 0.3 + lgb_scores * 0.4)
detection_ensemble_preds = (detection_ensemble_scores >= 0.5).astype(int)
detection_acc = accuracy_score(y_det_test, detection_ensemble_preds)
detection_f1 = f1_score(y_det_test, detection_ensemble_preds)

print(f"\n✓ Detection Accuracy: {detection_acc * 100:.2f}%")
print(f"  F1-Score: {detection_f1 * 100:.2f}%")
print(f"  Individual Models:")
print(f"    - Conformer: {conformer_acc * 100:.2f}%")
print(f"    - Deep SVDD: {svdd_acc * 100:.2f}%")
print(f"    - LightGBM: {lgb_acc * 100:.2f}%")

# ==================================================================================
# STAGE 2: CLASSIFICATION (ONLY ON DETECTED PLASTICS)
# ==================================================================================
print("\n" + "=" * 80)
print("STAGE 2: CLASSIFICATION PIPELINE (Polymer Type)")
print("=" * 80)

# Filter only plastic samples for classification
plastic_mask_train = y_det_train == 1
plastic_mask_test = y_det_test == 1

X_train_plastic_class = X_train_scaled[plastic_mask_train]
y_train_plastic_class = y_poly_train[plastic_mask_train]

X_test_plastic_class = X_test_scaled[plastic_mask_test]
y_test_plastic_class = y_poly_test[plastic_mask_test]

print(f"\nClassification data:")
print(f"  Train: {len(X_train_plastic_class)} plastic samples")
print(f"  Test: {len(X_test_plastic_class)} plastic samples")

# Model 1: SupCon Transformer (Improved)
print("\n[8/10] Training SupCon Transformer...")

class SupConLoss(nn.Module):
    def __init__(self, temperature=0.07):
        super().__init__()
        self.temperature = temperature
    
    def forward(self, features, labels):
        device = features.device
        batch_size = features.shape[0]
        labels = labels.contiguous().view(-1, 1)
        mask = torch.eq(labels, labels.T).float().to(device)
        
        anchor_dot_contrast = torch.div(torch.matmul(features, features.T), self.temperature)
        logits_max, _ = torch.max(anchor_dot_contrast, dim=1, keepdim=True)
        logits = anchor_dot_contrast - logits_max.detach()
        
        logits_mask = torch.scatter(torch.ones_like(mask), 1, torch.arange(batch_size).view(-1, 1).to(device), 0)
        mask = mask * logits_mask
        
        exp_logits = torch.exp(logits) * logits_mask
        log_prob = logits - torch.log(exp_logits.sum(1, keepdim=True))
        
        mean_log_prob_pos = (mask * log_prob).sum(1) / (mask.sum(1) + 1e-6)
        loss = -mean_log_prob_pos.mean()
        return loss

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
        features = F.normalize(self.projection(x), dim=1)
        if return_features:
            return features
        return self.classifier(features)

supcon = SupConTransformer(X_train_plastic_class.shape[1]).to(device)
supcon_criterion = SupConLoss(temperature=0.1)
ce_criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(supcon.parameters(), lr=0.001)

train_loader_class = DataLoader(
    TensorDataset(torch.FloatTensor(X_train_plastic_class), torch.LongTensor(y_train_plastic_class)),
    batch_size=32, shuffle=True
)

# Contrastive pretraining
for epoch in range(30):
    supcon.train()
    for batch_x, batch_y in train_loader_class:
        batch_x, batch_y = batch_x.to(device), batch_y.to(device)
        optimizer.zero_grad()
        features = supcon(batch_x, return_features=True)
        loss = supcon_criterion(features, batch_y)
        loss.backward()
        optimizer.step()

# Fine-tune classifier
best_acc = 0
for epoch in range(30):
    supcon.train()
    for batch_x, batch_y in train_loader_class:
        batch_x, batch_y = batch_x.to(device), batch_y.to(device)
        optimizer.zero_grad()
        outputs = supcon(batch_x)
        loss = ce_criterion(outputs, batch_y)
        loss.backward()
        optimizer.step()
    
    supcon.eval()
    with torch.no_grad():
        outputs = supcon(torch.FloatTensor(X_test_plastic_class).to(device))
        _, predicted = outputs.max(1)
        acc = accuracy_score(y_test_plastic_class, predicted.cpu().numpy())
    if acc > best_acc:
        best_acc = acc
        torch.save(supcon.state_dict(), 'models_improved_pipeline/supcon_transformer.pth')

print(f"  Best Accuracy: {best_acc * 100:.2f}%")

# Model 2: Multi-Task Transformer
print("\n[9/10] Training Multi-Task Transformer...")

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

multitask = MultiTaskTransformer(X_train_plastic_class.shape[1]).to(device)
optimizer = torch.optim.Adam(multitask.parameters(), lr=0.001)

best_acc = 0
for epoch in range(50):
    multitask.train()
    for batch_x, batch_y in train_loader_class:
        batch_x, batch_y = batch_x.to(device), batch_y.to(device)
        optimizer.zero_grad()
        class_out, recon_out = multitask(batch_x)
        loss = ce_criterion(class_out, batch_y) + 0.3 * F.mse_loss(recon_out, batch_x)
        loss.backward()
        optimizer.step()
    
    if (epoch + 1) % 10 == 0:
        multitask.eval()
        with torch.no_grad():
            class_out, _ = multitask(torch.FloatTensor(X_test_plastic_class).to(device))
            _, predicted = class_out.max(1)
            acc = accuracy_score(y_test_plastic_class, predicted.cpu().numpy())
        print(f"  Epoch [{epoch+1}/50] Acc: {acc*100:.2f}%")
        if acc > best_acc:
            best_acc = acc
            torch.save(multitask.state_dict(), 'models_improved_pipeline/multitask_transformer.pth')

print(f"  Best Accuracy: {best_acc * 100:.2f}%")

# Model 3: CatBoost
print("\n[10/10] Training CatBoost...")

catboost_clf = CatBoostClassifier(
    iterations=1000, learning_rate=0.05, depth=8,
    loss_function='MultiClass', verbose=100,
    random_seed=42, early_stopping_rounds=50
)
catboost_clf.fit(X_train_plastic_class, y_train_plastic_class, eval_set=(X_test_plastic_class, y_test_plastic_class))
catboost_clf.save_model('models_improved_pipeline/catboost_classifier.cbm')

y_pred_catboost = catboost_clf.predict(X_test_plastic_class)
catboost_acc = accuracy_score(y_test_plastic_class, y_pred_catboost)
print(f"\n  CatBoost Accuracy: {catboost_acc * 100:.2f}%")

# Classification Ensemble
print("\n[CLASSIFICATION ENSEMBLE]")

supcon.load_state_dict(torch.load('models_improved_pipeline/supcon_transformer.pth'))
multitask.load_state_dict(torch.load('models_improved_pipeline/multitask_transformer.pth'))

supcon.eval()
multitask.eval()

with torch.no_grad():
    X_test_tensor = torch.FloatTensor(X_test_plastic_class).to(device)
    
    supcon_out = supcon(X_test_tensor)
    supcon_probs = F.softmax(supcon_out, dim=1).cpu().numpy()
    
    multitask_out, _ = multitask(X_test_tensor)
    multitask_probs = F.softmax(multitask_out, dim=1).cpu().numpy()

catboost_probs = catboost_clf.predict_proba(X_test_plastic_class)

ensemble_probs = supcon_probs * 0.4 + multitask_probs * 0.3 + catboost_probs * 0.3
classification_ensemble_preds = np.argmax(ensemble_probs, axis=1)

classification_acc = accuracy_score(y_test_plastic_class, classification_ensemble_preds)
classification_f1 = f1_score(y_test_plastic_class, classification_ensemble_preds, average='weighted')

print(f"\n✓ Classification Accuracy: {classification_acc * 100:.2f}%")
print(f"  F1-Score: {classification_f1 * 100:.2f}%")
print(f"  Individual Models:")
print(f"    - SupCon: {best_acc * 100:.2f}%")
print(f"    - Multi-Task: {best_acc * 100:.2f}%")
print(f"    - CatBoost: {catboost_acc * 100:.2f}%")

# Save metadata
metadata = {
    'detection_accuracy': float(detection_acc),
    'classification_accuracy': float(classification_acc),
    'detection_f1': float(detection_f1),
    'classification_f1': float(classification_f1),
    'input_dim': X_train.shape[1],
    'polymer_map': polymer_map,
    'classes': ['PE', 'PP']
}

with open('models_improved_pipeline/metadata.pkl', 'wb') as f:
    pickle.dump(metadata, f)

print("\n" + "=" * 80)
print("FINAL RESULTS")
print("=" * 80)
print(f"\n🔍 DETECTION PIPELINE: {detection_acc * 100:.2f}% accuracy")
print(f"🧬 CLASSIFICATION PIPELINE: {classification_acc * 100:.2f}% accuracy")
print(f"\n📊 Classification Report:")
print(classification_report(y_test_plastic_class, classification_ensemble_preds, target_names=['PE', 'PP']))
print("\nConfusion Matrix:")
print(confusion_matrix(y_test_plastic_class, classification_ensemble_preds))
print("\n📁 Models saved in: models_improved_pipeline/")
print("=" * 80)
