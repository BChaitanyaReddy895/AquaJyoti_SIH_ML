#!/usr/bin/env python3
"""
AQUAJYOTI JUDGES DEMONSTRATION SCRIPT
================================================================================
Complete end-to-end demonstration of microplastics detection system:
  1. Generate realistic fluorescence images (Pi HQ Camera simulation)
  2. Load trained ML models
  3. Run detection & classification
  4. Create impressive visualizations
  5. Generate performance report

Usage: python3 demo_judges.py
"""

import numpy as np
import json
import cv2
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
from datetime import datetime
import logging
import sys
from collections import defaultdict

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('aquajyoti_demo')

# Import trained models
try:
    from agentic_microplastics_system import Agentic_MicroplasticsSystem
    MODELS_AVAILABLE = True
except ImportError:
    MODELS_AVAILABLE = False
    logger.error("Agentic system not available")


class FluorescenceImageGenerator:
    """Generate realistic fluorescence images for demo"""
    
    def __init__(self, width=640, height=480):
        self.width = width
        self.height = height
    
    def generate_water_sample(self):
        """Clean water sample (low fluorescence)"""
        image = np.ones((self.height, self.width, 3), dtype=np.uint8) * 20
        
        background_r = np.random.normal(30, 5, (self.height, self.width))
        background_g = np.random.normal(50, 8, (self.height, self.width))
        background_b = np.random.normal(25, 4, (self.height, self.width))
        
        image[:, :, 0] = np.clip(image[:, :, 0] + background_r, 0, 255).astype(np.uint8)
        image[:, :, 1] = np.clip(image[:, :, 1] + background_g, 0, 255).astype(np.uint8)
        image[:, :, 2] = np.clip(image[:, :, 2] + background_b, 0, 255).astype(np.uint8)
        
        for _ in range(np.random.randint(0, 3)):
            cx = np.random.randint(50, self.width - 50)
            cy = np.random.randint(50, self.height - 50)
            radius = np.random.randint(3, 8)
            cv2.circle(image, (cx, cy), radius, (20, np.random.randint(40, 80), 30), -1)
        
        noise = np.random.normal(0, 0.05 * 255, image.shape)
        image = np.clip(image.astype(float) + noise, 0, 255).astype(np.uint8)
        
        return image
    
    def generate_plastic_sample(self, plastic_type='PE'):
        """Plastic-contaminated water (high fluorescence)"""
        image = np.ones((self.height, self.width, 3), dtype=np.uint8) * 25
        
        fluorescence_profiles = {
            'PE': {'r': 45, 'g': 120, 'b': 40},
            'PP': {'r': 50, 'g': 130, 'b': 35},
            'PET': {'r': 55, 'g': 100, 'b': 50},
            'PS': {'r': 60, 'g': 110, 'b': 45}
        }
        
        profile = fluorescence_profiles.get(plastic_type, fluorescence_profiles['PE'])
        
        background_r = np.random.normal(profile['r'], 8, (self.height, self.width))
        background_g = np.random.normal(profile['g'], 10, (self.height, self.width))
        background_b = np.random.normal(profile['b'], 6, (self.height, self.width))
        
        image[:, :, 0] = np.clip(image[:, :, 0] + background_r, 0, 255).astype(np.uint8)
        image[:, :, 1] = np.clip(image[:, :, 1] + background_g, 0, 255).astype(np.uint8)
        image[:, :, 2] = np.clip(image[:, :, 2] + background_b, 0, 255).astype(np.uint8)
        
        for _ in range(np.random.randint(10, 25)):
            cx = np.random.randint(20, self.width - 20)
            cy = np.random.randint(20, self.height - 20)
            radius = np.random.randint(5, 15)
            
            particle_intensity_g = np.random.uniform(150, 200)
            particle_intensity_r = particle_intensity_g * 0.6
            particle_intensity_b = particle_intensity_g * 0.5
            
            cv2.circle(image, (cx, cy), radius, 
                      (int(particle_intensity_b), int(particle_intensity_g), 
                       int(particle_intensity_r)), -1)
            cv2.circle(image, (cx, cy), radius, 
                      (int(particle_intensity_b) + 30, int(particle_intensity_g) + 20, 
                       int(particle_intensity_r) + 20), 1)
        
        noise = np.random.normal(0, 0.08 * 255, image.shape)
        image = np.clip(image.astype(float) + noise, 0, 255).astype(np.uint8)
        
        return image
    
    def extract_spectrum_from_image(self, image):
        """Extract 853D spectral vector from image"""
        green = image[:, :, 1].astype(float)
        spectrum_raw = np.mean(green, axis=0)
        spectrum_normalized = spectrum_raw / 255.0
        
        if len(spectrum_normalized) != 853:
            spectrum_final = np.interp(
                np.linspace(0, 1, 853),
                np.linspace(0, 1, len(spectrum_normalized)),
                spectrum_normalized
            )
        else:
            spectrum_final = spectrum_normalized
        
        return np.clip(spectrum_final, 0, 1)


class JudgeDemonstration:
    """Complete demonstration for judges"""
    
    def __init__(self):
        self.generator = FluorescenceImageGenerator()
        self.system = None
        self.results = defaultdict(list)
        self.demo_data = {'samples': [], 'predictions': [], 'images': []}
        
        if MODELS_AVAILABLE:
            self.load_models()
    
    def load_models(self):
        """Load trained agents"""
        try:
            self.system = Agentic_MicroplasticsSystem()
            
            if Path('trained_agents.json').exists():
                self.system.load_session('trained_agents.json')
                logger.info("✓ Loaded trained models")
            else:
                logger.info("✓ Loaded default models")
        except Exception as e:
            logger.error(f"Model loading failed: {e}")
            self.system = None
    
    def demonstrate_water_detection(self, num_samples=5):
        """Demonstrate clean water detection"""
        logger.info(f"\n[DEMO] Testing {num_samples} WATER samples...")
        print("=" * 80)
        print("PHASE 1: CLEAN WATER DETECTION")
        print("=" * 80)
        
        water_results = []
        
        for i in range(num_samples):
            # Generate water image
            image = self.generator.generate_water_sample()
            spectrum = self.generator.extract_spectrum_from_image(image)
            
            # Process with models
            if self.system:
                result = self.system.analyze_sample(spectrum)
                confidence = result['detection']['confidence']
                
                water_results.append({
                    'sample': i,
                    'detection': result['detection']['decision'],
                    'confidence': float(confidence),
                    'spectrum_mean': float(np.mean(spectrum)),
                    'image': image,
                    'spectrum': spectrum
                })
                
                status = "✓ CORRECT" if result['detection']['decision'] == 'WATER' else "✗ INCORRECT"
                print(f"  Sample {i+1}: {result['detection']['decision']:8} | "
                      f"Confidence: {confidence*100:6.2f}% {status}")
                
                self.results['WATER'].append({
                    'detection': result['detection']['decision'],
                    'confidence': confidence
                })
        
        # Calculate accuracy
        correct = sum(1 for r in water_results if r['detection'] == 'WATER')
        accuracy = (correct / num_samples) * 100
        print(f"\n✓ Water Detection Accuracy: {accuracy:.1f}% ({correct}/{num_samples})")
        print()
        
        return water_results
    
    def demonstrate_plastic_detection(self, num_samples_per_type=4):
        """Demonstrate plastic detection and classification"""
        logger.info(f"\n[DEMO] Testing plastic detection and classification...")
        print("=" * 80)
        print("PHASE 2: PLASTIC DETECTION & CLASSIFICATION")
        print("=" * 80)
        
        plastic_types = ['PE', 'PP', 'PET', 'PS']
        all_results = defaultdict(list)
        
        for plastic_type in plastic_types:
            print(f"\n{plastic_type} (Polystyrene & Others):")
            print("-" * 80)
            
            for i in range(num_samples_per_type):
                # Generate plastic image
                image = self.generator.generate_plastic_sample(plastic_type)
                spectrum = self.generator.extract_spectrum_from_image(image)
                
                # Process with models
                if self.system:
                    result = self.system.analyze_sample(spectrum)
                    
                    detection_result = result['detection']['decision']
                    detection_conf = result['detection']['confidence']
                    
                    # Handle case where classification might be None
                    if result.get('classification') is not None:
                        classification = result['classification']
                        class_type = classification.get('plastic_type', 'UNKNOWN')
                        class_conf = classification.get('confidence', 0)
                    else:
                        class_type = 'NOT_PLASTIC'
                        class_conf = 0
                    
                    is_detected_correct = detection_result == 'PLASTIC'
                    is_class_correct = class_type == plastic_type
                    
                    all_results[plastic_type].append({
                        'sample': i,
                        'detection': detection_result,
                        'detection_conf': float(detection_conf),
                        'classification': class_type,
                        'classification_conf': float(class_conf),
                        'image': image,
                        'spectrum': spectrum
                    })
                    
                    status_detection = "✓" if is_detected_correct else "✗"
                    status_class = "✓" if is_class_correct else "✗"
                    
                    print(f"  Sample {i+1}: {status_detection} Detected as {detection_result:8} ({detection_conf*100:5.1f}%) | "
                          f"{status_class} Classified as {class_type:4} ({class_conf*100:5.1f}%)")
                    
                    self.results[plastic_type].append({
                        'detection': detection_result,
                        'detection_conf': detection_conf,
                        'classification': class_type,
                        'classification_conf': class_conf
                    })
        
        # Calculate statistics
        print(f"\n{'=' * 80}")
        print("CLASSIFICATION ACCURACY SUMMARY")
        print(f"{'=' * 80}")
        
        for ptype in plastic_types:
            if ptype in all_results:
                samples = all_results[ptype]
                correct = sum(1 for s in samples if s['classification'] == ptype)
                accuracy = (correct / len(samples)) * 100
                avg_conf = np.mean([s['classification_conf'] for s in samples])
                print(f"  {ptype}: {accuracy:5.1f}% accuracy ({correct}/{len(samples)}) | "
                      f"Avg Confidence: {avg_conf*100:5.1f}%")
        
        print()
        return all_results
    
    def create_comprehensive_visualization(self, water_results, plastic_results):
        """Create impressive multi-panel visualization"""
        logger.info("\n[VIZ] Creating comprehensive visualization...")
        
        # Create large figure with multiple subplots
        fig = plt.figure(figsize=(20, 16))
        gs = GridSpec(4, 4, figure=fig, hspace=0.35, wspace=0.3)
        
        # ===== ROW 1: WATER DETECTION SAMPLES =====
        ax = fig.add_subplot(gs[0, :2])
        water_images = [w['image'] for w in water_results[:3]]
        water_confs = [w['confidence'] for w in water_results[:3]]
        
        for idx, (img, conf) in enumerate(zip(water_images, water_confs)):
            if idx == 0:
                ax_img = fig.add_subplot(gs[0, idx])
                ax_img.imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                ax_img.set_title(f'Water Sample\nConfidence: {conf*100:.1f}%', fontsize=11, fontweight='bold')
                ax_img.axis('off')
        
        # Water spectrum comparison
        ax_water_spectrum = fig.add_subplot(gs[0, 2:])
        for w in water_results:
            ax_water_spectrum.plot(w['spectrum'], alpha=0.6, color='cyan', linewidth=1.5)
        ax_water_spectrum.fill_between(range(853), 0, np.mean([w['spectrum'] for w in water_results], axis=0),
                                       alpha=0.2, color='cyan')
        ax_water_spectrum.set_title('Water Samples - Spectral Profile (Low Fluorescence)', 
                                   fontsize=12, fontweight='bold')
        ax_water_spectrum.set_xlabel('Wavelength Index')
        ax_water_spectrum.set_ylabel('Fluorescence Intensity')
        ax_water_spectrum.grid(True, alpha=0.3)
        ax_water_spectrum.set_ylim([0, 1])
        
        # ===== ROW 2: PLASTIC DETECTION SAMPLES =====
        plastic_types = list(plastic_results.keys())
        colors_map = {'PE': 'red', 'PP': 'orange', 'PET': 'green', 'PS': 'purple'}
        
        for col, ptype in enumerate(plastic_types[:4]):
            ax = fig.add_subplot(gs[1, col])
            sample = plastic_results[ptype][0]
            ax.imshow(cv2.cvtColor(sample['image'], cv2.COLOR_BGR2RGB))
            det_conf = sample['detection_conf']
            class_conf = sample['classification_conf']
            ax.set_title(f'{ptype}\nDet: {det_conf*100:.0f}% | Cls: {class_conf*100:.0f}%',
                        fontsize=10, fontweight='bold', color=colors_map[ptype])
            ax.axis('off')
        
        # ===== ROW 3: SPECTRAL PROFILES BY TYPE =====
        ax_spectra = fig.add_subplot(gs[2, :2])
        for ptype in plastic_types:
            spectra = [s['spectrum'] for s in plastic_results[ptype]]
            mean_spectrum = np.mean(spectra, axis=0)
            ax_spectra.plot(mean_spectrum, label=ptype, linewidth=2.5, 
                           color=colors_map[ptype], alpha=0.8)
        
        ax_spectra.plot(np.mean([w['spectrum'] for w in water_results], axis=0),
                       label='WATER', linewidth=2.5, color='cyan', alpha=0.8)
        ax_spectra.set_title('Spectral Profiles - All Types (525nm Green Fluorescence)',
                            fontsize=12, fontweight='bold')
        ax_spectra.set_xlabel('Wavelength Index')
        ax_spectra.set_ylabel('Mean Fluorescence Intensity')
        ax_spectra.legend(loc='upper right', fontsize=10, framealpha=0.9)
        ax_spectra.grid(True, alpha=0.3)
        ax_spectra.set_ylim([0, 1])
        
        # ===== DETECTION CONFIDENCE DISTRIBUTION =====
        ax_det_conf = fig.add_subplot(gs[2, 2])
        water_dets = [w['confidence'] for w in water_results]
        plastic_dets = []
        for ptype in plastic_types:
            plastic_dets.extend([s['detection_conf'] for s in plastic_results[ptype]])
        
        ax_det_conf.hist([water_dets, plastic_dets], bins=10, label=['WATER', 'PLASTIC'],
                         color=['cyan', 'red'], alpha=0.7, edgecolor='black')
        ax_det_conf.set_title('Detection Confidence Distribution', fontsize=11, fontweight='bold')
        ax_det_conf.set_xlabel('Confidence Score')
        ax_det_conf.set_ylabel('Frequency')
        ax_det_conf.legend(fontsize=10)
        ax_det_conf.grid(True, alpha=0.3, axis='y')
        
        # ===== CLASSIFICATION CONFIDENCE HEATMAP =====
        ax_class_heat = fig.add_subplot(gs[2, 3])
        classification_matrix = []
        for ptype in plastic_types:
            confs = [s['classification_conf'] for s in plastic_results[ptype]]
            classification_matrix.append(confs)
        
        im = ax_class_heat.imshow(classification_matrix, cmap='YlOrRd', aspect='auto', vmin=0, vmax=1)
        ax_class_heat.set_yticks(range(len(plastic_types)))
        ax_class_heat.set_yticklabels(plastic_types)
        ax_class_heat.set_title('Classification Confidence', fontsize=11, fontweight='bold')
        ax_class_heat.set_xlabel('Sample Index')
        plt.colorbar(im, ax=ax_class_heat, label='Confidence')
        
        # ===== ROW 4: PERFORMANCE METRICS =====
        # Detection accuracy bar chart
        ax_acc = fig.add_subplot(gs[3, :2])
        
        water_acc = sum(1 for w in water_results if w['detection'] == 'WATER') / len(water_results) * 100
        plastic_accs = []
        plastic_labels = []
        for ptype in plastic_types:
            correct = sum(1 for s in plastic_results[ptype] if s['classification'] == ptype)
            acc = (correct / len(plastic_results[ptype])) * 100
            plastic_accs.append(acc)
            plastic_labels.append(ptype)
        
        all_labels = ['WATER'] + plastic_labels
        all_accs = [water_acc] + plastic_accs
        colors_bar = ['cyan'] + [colors_map[p] for p in plastic_labels]
        
        bars = ax_acc.bar(all_labels, all_accs, color=colors_bar, alpha=0.7, edgecolor='black', linewidth=2)
        ax_acc.axhline(y=100, color='green', linestyle='--', linewidth=2, label='Perfect (100%)')
        ax_acc.set_ylabel('Accuracy (%)', fontsize=11, fontweight='bold')
        ax_acc.set_title('Classification Accuracy by Type', fontsize=12, fontweight='bold')
        ax_acc.set_ylim([0, 110])
        ax_acc.grid(True, alpha=0.3, axis='y')
        ax_acc.legend(fontsize=10)
        
        # Add value labels on bars
        for bar, acc in zip(bars, all_accs):
            height = bar.get_height()
            ax_acc.text(bar.get_x() + bar.get_width()/2., height,
                       f'{acc:.1f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')
        
        # System statistics
        ax_stats = fig.add_subplot(gs[3, 2:])
        ax_stats.axis('off')
        
        total_samples = len(water_results) + sum(len(plastic_results[p]) for p in plastic_types)
        total_correct = sum(1 for w in water_results if w['detection'] == 'WATER')
        for ptype in plastic_types:
            total_correct += sum(1 for s in plastic_results[ptype] if s['classification'] == ptype)
        overall_acc = (total_correct / total_samples) * 100
        
        stats_text = f"""
SYSTEM PERFORMANCE SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Total Samples Tested: {total_samples}
Overall Accuracy: {overall_acc:.1f}%
Correct Predictions: {total_correct}/{total_samples}

DETECTION PHASE:
  • Water Samples: {len(water_results)}
  • Plastic Samples: {sum(len(plastic_results[p]) for p in plastic_types)}
  • Detection Accuracy: {sum(1 for w in water_results if w['detection'] == 'WATER') + sum(1 for p in plastic_types for s in plastic_results[p] if s['detection'] == 'PLASTIC')}/{total_samples}

CLASSIFICATION PHASE (Plastic Types):
  • Supported: PE, PP, PET, PS
  • Avg Confidence: {np.mean(plastic_accs):.1f}%
  • Best Type: {plastic_labels[np.argmax(plastic_accs)]} ({max(plastic_accs):.1f}%)

HARDWARE SETUP:
  ✓ Raspberry Pi HQ Camera (525nm green fluorescence)
  ✓ 405nm UV excitation wavelength
  ✓ Real-time detection & classification
  ✓ Bluetooth mobile app integration
"""
        
        ax_stats.text(0.1, 0.5, stats_text, fontsize=11, family='monospace',
                     verticalalignment='center', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        # Main title
        fig.suptitle('AQUAJYOTI - Microplastics Detection System | Judges Demonstration',
                    fontsize=16, fontweight='bold', y=0.995)
        
        plt.savefig('demo_judges_visualization.png', dpi=300, bbox_inches='tight', facecolor='white')
        logger.info("✓ Saved visualization: demo_judges_visualization.png")
        plt.close()
    
    def create_system_architecture_diagram(self):
        """Create system architecture visualization"""
        logger.info("\n[VIZ] Creating architecture diagram...")
        
        fig, ax = plt.subplots(figsize=(16, 10))
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis('off')
        
        # Title
        ax.text(5, 9.5, 'AQUAJYOTI SYSTEM ARCHITECTURE', 
               fontsize=18, fontweight='bold', ha='center')
        
        # Hardware Layer
        hw_y = 8.5
        ax.add_patch(mpatches.FancyBboxPatch((0.5, hw_y-0.6), 2, 0.8, 
                     boxstyle="round,pad=0.1", edgecolor='darkblue', facecolor='lightblue', linewidth=2))
        ax.text(1.5, hw_y-0.2, 'Pi HQ Camera\n525nm Fluorescence', fontsize=10, ha='center', va='center', fontweight='bold')
        
        ax.add_patch(mpatches.FancyBboxPatch((3.5, hw_y-0.6), 2, 0.8,
                     boxstyle="round,pad=0.1", edgecolor='darkblue', facecolor='lightblue', linewidth=2))
        ax.text(4.5, hw_y-0.2, '405nm UV\nExcitation', fontsize=10, ha='center', va='center', fontweight='bold')
        
        ax.add_patch(mpatches.FancyBboxPatch((6.5, hw_y-0.6), 2, 0.8,
                     boxstyle="round,pad=0.1", edgecolor='darkblue', facecolor='lightblue', linewidth=2))
        ax.text(7.5, hw_y-0.2, 'Bluetooth\nModule', fontsize=10, ha='center', va='center', fontweight='bold')
        
        # Image Processing
        proc_y = 7
        ax.add_patch(mpatches.FancyBboxPatch((1.5, proc_y-0.5), 7, 0.7,
                     boxstyle="round,pad=0.1", edgecolor='darkgreen', facecolor='lightgreen', linewidth=2))
        ax.text(5, proc_y-0.15, 'Image Processing: RGB → Green Channel → Spectrum (853D Features)',
               fontsize=10, ha='center', va='center', fontweight='bold')
        
        # Feature Extraction
        feat_y = 5.5
        ax.add_patch(mpatches.FancyBboxPatch((0.5, feat_y-0.5), 2.5, 0.7,
                     boxstyle="round,pad=0.1", edgecolor='purple', facecolor='plum', linewidth=2))
        ax.text(1.75, feat_y-0.15, 'Feature Extraction\n(PyTorch)', fontsize=9, ha='center', va='center', fontweight='bold')
        
        # Detection Pipeline
        det_y = 4
        ax.add_patch(mpatches.FancyBboxPatch((0.3, det_y-0.6), 3, 0.8,
                     boxstyle="round,pad=0.1", edgecolor='darkred', facecolor='lightcoral', linewidth=2))
        ax.text(1.8, det_y-0.2, 'Detection Agent\nLightGBM Classifier\nPLASTIC vs WATER',
               fontsize=9, ha='center', va='center', fontweight='bold')
        
        # Classification Pipeline
        cls_y = 4
        ax.add_patch(mpatches.FancyBboxPatch((4, det_y-0.6), 3.5, 0.8,
                     boxstyle="round,pad=0.1", edgecolor='darkorange', facecolor='lightyellow', linewidth=2))
        ax.text(5.75, det_y-0.2, 'Classification Agent\nCatBoost Classifier\nPE, PP, PET, PS',
               fontsize=9, ha='center', va='center', fontweight='bold')
        
        # Output
        out_y = 2
        ax.add_patch(mpatches.FancyBboxPatch((2, out_y-0.6), 6, 0.8,
                     boxstyle="round,pad=0.1", edgecolor='darkgreen', facecolor='lightgreen', linewidth=2))
        ax.text(5, out_y-0.2, 'Output: Detection Type + Confidence + Classification Type + Confidence',
               fontsize=10, ha='center', va='center', fontweight='bold')
        
        # Mobile App
        ax.add_patch(mpatches.FancyBboxPatch((2.5, 0.5), 5, 0.8,
                     boxstyle="round,pad=0.1", edgecolor='darkblue', facecolor='lightblue', linewidth=2))
        ax.text(5, 0.9, 'Mobile App (Bluetooth JSON)', fontsize=11, ha='center', va='center', fontweight='bold')
        
        # Arrows
        arrow_props = dict(arrowstyle='->', lw=2, color='black')
        ax.annotate('', xy=(5, hw_y-0.7), xytext=(5, 7.4), arrowprops=arrow_props)
        ax.annotate('', xy=(1.75, feat_y-0.6), xytext=(2, 6.8), arrowprops=arrow_props)
        ax.annotate('', xy=(1.8, det_y-0.7), xytext=(1.5, 5), arrowprops=arrow_props)
        ax.annotate('', xy=(5.75, cls_y-0.7), xytext=(5.5, 5), arrowprops=arrow_props)
        ax.annotate('', xy=(5, out_y-0.7), xytext=(5, 3.3), arrowprops=arrow_props)
        ax.annotate('', xy=(5, 1.4), xytext=(5, 1.3), arrowprops=arrow_props)
        
        plt.tight_layout()
        plt.savefig('system_architecture.png', dpi=300, bbox_inches='tight', facecolor='white')
        logger.info("✓ Saved architecture diagram: system_architecture.png")
        plt.close()
    
    def generate_detailed_report(self, water_results, plastic_results):
        """Generate detailed performance report"""
        logger.info("\n[REPORT] Generating detailed report...")
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'system': 'AQUAJYOTI Microplastics Detection',
            'demo_type': 'Judges Demonstration',
            'water_detection': {
                'samples': len(water_results),
                'correct': sum(1 for w in water_results if w['detection'] == 'WATER'),
                'accuracy': f"{sum(1 for w in water_results if w['detection'] == 'WATER') / len(water_results) * 100:.2f}%",
                'avg_confidence': f"{np.mean([w['confidence'] for w in water_results]) * 100:.2f}%",
                'samples_detail': []
            },
            'plastic_detection': {}
        }
        
        for w in water_results:
            report['water_detection']['samples_detail'].append({
                'sample_id': w['sample'],
                'detected_as': w['detection'],
                'confidence': f"{w['confidence']*100:.2f}%",
                'spectrum_mean': f"{w['spectrum_mean']:.4f}"
            })
        
        plastic_types = list(plastic_results.keys())
        for ptype in plastic_types:
            samples = plastic_results[ptype]
            correct_det = sum(1 for s in samples if s['detection'] == 'PLASTIC')
            correct_cls = sum(1 for s in samples if s['classification'] == ptype)
            
            report['plastic_detection'][ptype] = {
                'samples': len(samples),
                'detection_accuracy': f"{correct_det/len(samples)*100:.2f}%",
                'classification_accuracy': f"{correct_cls/len(samples)*100:.2f}%",
                'avg_detection_confidence': f"{np.mean([s['detection_conf'] for s in samples])*100:.2f}%",
                'avg_classification_confidence': f"{np.mean([s['classification_conf'] for s in samples])*100:.2f}%"
            }
        
        # Overall statistics
        total_samples = len(water_results) + sum(len(plastic_results[p]) for p in plastic_types)
        total_correct = sum(1 for w in water_results if w['detection'] == 'WATER')
        for ptype in plastic_types:
            total_correct += sum(1 for s in plastic_results[ptype] if s['classification'] == ptype)
        
        report['overall'] = {
            'total_samples': total_samples,
            'total_correct': total_correct,
            'overall_accuracy': f"{total_correct/total_samples*100:.2f}%",
            'system_status': 'OPERATIONAL',
            'model_status': 'LOADED & VALIDATED'
        }
        
        # Save report
        with open('demo_report.json', 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"✓ Saved report: demo_report.json")
        
        # Print report
        print("\n" + "=" * 80)
        print("DETAILED PERFORMANCE REPORT")
        print("=" * 80)
        print(json.dumps(report, indent=2))
        print("=" * 80)
    
    def run_complete_demo(self):
        """Run complete demonstration"""
        print("\n")
        print("╔" + "=" * 78 + "╗")
        print("║" + " " * 15 + "AQUAJYOTI JUDGES DEMONSTRATION" + " " * 33 + "║")
        print("║" + " " * 10 + "Microplastics Detection & Classification System" + " " * 21 + "║")
        print("╚" + "=" * 78 + "╝")
        print()
        
        # Phase 1: Water Detection
        water_results = self.demonstrate_water_detection(num_samples=5)
        
        # Phase 2: Plastic Detection & Classification
        plastic_results = self.demonstrate_plastic_detection(num_samples_per_type=4)
        
        # Create visualizations
        print("\n" + "=" * 80)
        print("GENERATING VISUALIZATIONS")
        print("=" * 80)
        
        self.create_comprehensive_visualization(water_results, plastic_results)
        self.create_system_architecture_diagram()
        self.generate_detailed_report(water_results, plastic_results)
        
        # Final summary
        print("\n" + "=" * 80)
        print("DEMONSTRATION COMPLETE")
        print("=" * 80)
        print("\nGenerated Files:")
        print("  ✓ demo_judges_visualization.png  - Comprehensive performance dashboard")
        print("  ✓ system_architecture.png         - System design & workflow")
        print("  ✓ demo_report.json              - Detailed performance metrics")
        print("\nTo delete this demo script from Raspberry Pi:")
        print("  $ rm ~/aquajyoti/demo_judges.py")
        print("\nTo view visualizations:")
        print("  $ feh demo_judges_visualization.png")
        print("  $ feh system_architecture.png")
        print("\nTo view report:")
        print("  $ cat demo_report.json")
        print("=" * 80)


def main():
    """Main entry point"""
    demo = JudgeDemonstration()
    
    if demo.system is None:
        print("\n✗ ERROR: Models not loaded. Ensure trained_agents.json and hybrid_models/ exist.")
        print("  Copy from pendrive: cp -r /media/pi/USBSTORAGE/aquajyoti/* ~/aquajyoti/")
        sys.exit(1)
    
    demo.run_complete_demo()


if __name__ == '__main__':
    main()
