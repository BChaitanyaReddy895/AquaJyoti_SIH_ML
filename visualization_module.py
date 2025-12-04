"""
Visualization Module for Microplastics Detection App
Generates app-friendly visualizations showing model outputs with confidence gauges,
ensemble breakdowns, and water quality indicators
"""

import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for server use
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle, Wedge, Arc
import numpy as np
import json
from datetime import datetime
import os

class MicroplasticsVisualizer:
    """Generate visualizations for microplastics detection results"""
    
    def __init__(self, output_dir='visualizations'):
        """Initialize visualizer"""
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Color scheme (material design)
        self.colors = {
            'plastic': '#FF5252',      # Red
            'non_plastic': '#4CAF50',  # Green
            'confidence_high': '#2196F3',  # Blue
            'confidence_med': '#FF9800',   # Orange
            'confidence_low': '#F44336',   # Deep Red
            'pe': '#E91E63',           # Pink (Polyethylene)
            'pp': '#9C27B0',           # Purple (Polypropylene)
            'bg_light': '#F5F5F5',
            'text_dark': '#212121'
        }
    
    def create_gauge_chart(self, confidence, title="Confidence", filename='gauge.png'):
        """
        Create a circular gauge chart showing confidence level
        
        Args:
            confidence: Float 0-1
            title: Chart title
            filename: Output filename
        """
        fig, ax = plt.subplots(figsize=(6, 6), facecolor='white')
        ax.set_xlim(-1.5, 1.5)
        ax.set_ylim(-1.5, 1.5)
        ax.axis('off')
        
        # Background circle
        circle_bg = plt.Circle((0, 0), 1.2, color=self.colors['bg_light'], zorder=1)
        ax.add_patch(circle_bg)
        
        # Gauge background arc
        theta = np.linspace(np.pi, 2*np.pi, 100)
        x = 1.0 * np.cos(theta)
        y = 1.0 * np.sin(theta)
        ax.plot(x, y, color='#E0E0E0', linewidth=30, solid_capstyle='round', zorder=2)
        
        # Confidence color mapping
        if confidence >= 0.9:
            color = self.colors['confidence_high']  # Blue
            status = "EXCELLENT"
        elif confidence >= 0.75:
            color = self.colors['confidence_med']   # Orange
            status = "GOOD"
        else:
            color = self.colors['confidence_low']   # Red
            status = "FAIR"
        
        # Gauge filled arc (based on confidence)
        angle = np.pi + (confidence * np.pi)  # 0 confidence = pi, 1 confidence = 2*pi
        theta_fill = np.linspace(np.pi, angle, 100)
        x_fill = 1.0 * np.cos(theta_fill)
        y_fill = 1.0 * np.sin(theta_fill)
        ax.plot(x_fill, y_fill, color=color, linewidth=30, solid_capstyle='round', zorder=3)
        
        # Center circle (white)
        circle_center = plt.Circle((0, 0), 0.7, color='white', zorder=4)
        ax.add_patch(circle_center)
        
        # Confidence percentage text
        ax.text(0, 0.1, f'{confidence*100:.1f}%', 
               fontsize=48, fontweight='bold', ha='center', va='center',
               color=color, zorder=5)
        
        ax.text(0, -0.3, status, 
               fontsize=18, ha='center', va='center',
               color=self.colors['text_dark'], fontweight='bold', zorder=5)
        
        # Title
        ax.text(0, 1.35, title, 
               fontsize=16, ha='center', va='bottom',
               color=self.colors['text_dark'], fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/{filename}', dpi=150, bbox_inches='tight', 
                   facecolor='white', edgecolor='none')
        plt.close()
        
        return f'{self.output_dir}/{filename}'
    
    def create_detection_result_card(self, is_plastic, detection_conf, filename='detection_card.png'):
        """
        Create a card showing detection result
        
        Args:
            is_plastic: Boolean - whether plastic detected
            detection_conf: Float 0-1 - detection confidence
            filename: Output filename
        """
        fig, ax = plt.subplots(figsize=(8, 6), facecolor='white')
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis('off')
        
        # Card background
        if is_plastic:
            bg_color = '#FFEBEE'  # Light red
            border_color = self.colors['plastic']
            status = "🟢 PLASTIC DETECTED"
            icon = "⚠️"
        else:
            bg_color = '#E8F5E9'  # Light green
            border_color = self.colors['non_plastic']
            status = "🔴 NO PLASTIC"
            icon = "✅"
        
        # Draw card with border
        card = Rectangle((0.5, 0.5), 9, 9, 
                        facecolor=bg_color, edgecolor=border_color,
                        linewidth=4, zorder=1)
        ax.add_patch(card)
        
        # Icon and status
        ax.text(5, 8, icon, fontsize=60, ha='center', va='center', zorder=2)
        ax.text(5, 6.5, status, fontsize=24, fontweight='bold', 
               ha='center', va='center', color=border_color, zorder=2)
        
        # Confidence bar
        bar_width = 8
        bar_height = 0.8
        bar_x = 1
        bar_y = 4.5
        
        # Background bar
        bar_bg = Rectangle((bar_x, bar_y), bar_width, bar_height,
                          facecolor='#E0E0E0', zorder=2)
        ax.add_patch(bar_bg)
        
        # Filled bar
        bar_fill = Rectangle((bar_x, bar_y), bar_width * detection_conf, bar_height,
                            facecolor=border_color, zorder=3)
        ax.add_patch(bar_fill)
        
        # Confidence text
        ax.text(bar_x - 0.5, bar_y + bar_height/2, "Confidence:", 
               fontsize=12, va='center', fontweight='bold')
        ax.text(bar_x + bar_width + 0.5, bar_y + bar_height/2, f'{detection_conf*100:.1f}%',
               fontsize=12, va='center', fontweight='bold', color=border_color)
        
        # Message at bottom
        if is_plastic:
            message = "Water sample contains microplastics"
            recommendation = "Further analysis required"
        else:
            message = "Water sample is clean"
            recommendation = "No microplastics detected"
        
        ax.text(5, 2.5, message, fontsize=13, ha='center', va='center',
               color=self.colors['text_dark'])
        ax.text(5, 1.5, recommendation, fontsize=11, ha='center', va='center',
               color='#666666', style='italic')
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/{filename}', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close()
        
        return f'{self.output_dir}/{filename}'
    
    def create_classification_card(self, polymer_type, classification_conf, filename='classification_card.png'):
        """
        Create a card showing classification result (PE or PP)
        
        Args:
            polymer_type: String - "PE" or "PP"
            classification_conf: Float 0-1 - classification confidence
            filename: Output filename
        """
        fig, ax = plt.subplots(figsize=(8, 6), facecolor='white')
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis('off')
        
        # Card background
        if polymer_type == "PE":
            bg_color = '#F3E5F5'  # Light pink
            border_color = self.colors['pe']
            polymer_name = "Polyethylene (PE)"
            description = "Common in plastic bags, films, and containers"
        elif polymer_type == "PP":
            bg_color = '#EDE7F6'  # Light purple
            border_color = self.colors['pp']
            polymer_name = "Polypropylene (PP)"
            description = "Found in car parts, packaging, and appliances"
        else:
            bg_color = '#F5F5F5'
            border_color = '#999999'
            polymer_name = polymer_type
            description = "Unknown polymer type"
        
        # Draw card
        card = Rectangle((0.5, 0.5), 9, 9,
                        facecolor=bg_color, edgecolor=border_color,
                        linewidth=4, zorder=1)
        ax.add_patch(card)
        
        # Polymer icon
        ax.text(5, 8, "🧬", fontsize=50, ha='center', va='center', zorder=2)
        
        # Polymer type
        ax.text(5, 6.8, "Polymer Type", fontsize=14, ha='center', va='top',
               color='#999999', fontweight='bold', zorder=2)
        ax.text(5, 6.2, polymer_name, fontsize=22, ha='center', va='center',
               color=border_color, fontweight='bold', zorder=2)
        
        # Confidence bar
        bar_width = 8
        bar_height = 0.8
        bar_x = 1
        bar_y = 4.8
        
        # Background
        bar_bg = Rectangle((bar_x, bar_y), bar_width, bar_height,
                          facecolor='#E0E0E0', zorder=2)
        ax.add_patch(bar_bg)
        
        # Filled
        bar_fill = Rectangle((bar_x, bar_y), bar_width * classification_conf, bar_height,
                            facecolor=border_color, zorder=3)
        ax.add_patch(bar_fill)
        
        ax.text(bar_x - 0.5, bar_y + bar_height/2, "Confidence:",
               fontsize=11, va='center', fontweight='bold')
        ax.text(bar_x + bar_width + 0.5, bar_y + bar_height/2, f'{classification_conf*100:.1f}%',
               fontsize=11, va='center', fontweight='bold', color=border_color)
        
        # Description
        ax.text(5, 3.5, description, fontsize=11, ha='center', va='center',
               color=self.colors['text_dark'], style='italic', wrap=True)
        
        # Impact info
        if polymer_type == "PE":
            impact = "Environmental persistence: High\nBiodegradation time: 20-30 years"
        elif polymer_type == "PP":
            impact = "Environmental persistence: Very High\nBiodegradation time: 50+ years"
        else:
            impact = "Properties unknown"
        
        ax.text(5, 1.5, impact, fontsize=9, ha='center', va='center',
               color='#666666', family='monospace')
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/{filename}', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close()
        
        return f'{self.output_dir}/{filename}'
    
    def create_ensemble_breakdown(self, detection_models, classification_models, 
                                 filename='ensemble_breakdown.png'):
        """
        Show how each model voted (ensemble transparency)
        
        Args:
            detection_models: Dict with model names and predictions
            classification_models: Dict with model names and predictions
            filename: Output filename
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), facecolor='white')
        
        # Detection Models
        models_det = list(detection_models.keys())
        preds_det = list(detection_models.values())
        colors_det = [self.colors['plastic'] if p == 1 else self.colors['non_plastic'] for p in preds_det]
        
        bars1 = ax1.barh(models_det, preds_det, color=colors_det, edgecolor='black', linewidth=2)
        ax1.set_xlim(0, 1.2)
        ax1.set_xlabel('Prediction (0=Non-Plastic, 1=Plastic)', fontsize=11, fontweight='bold')
        ax1.set_title('Detection Model Votes', fontsize=13, fontweight='bold', pad=15)
        ax1.set_xticks([0, 0.5, 1])
        ax1.set_xticklabels(['Non-Plastic', 'Uncertain', 'Plastic'])
        ax1.grid(axis='x', alpha=0.3, linestyle='--')
        
        # Add value labels
        for i, (bar, val) in enumerate(zip(bars1, preds_det)):
            label = "🟢 Plastic" if val == 1 else "🔴 Non-Plastic"
            ax1.text(val + 0.05, i, label, va='center', fontsize=10, fontweight='bold')
        
        # Classification Models
        models_class = list(classification_models.keys())
        preds_class = list(classification_models.values())
        colors_class = [self.colors['pe'] if p == 0 else self.colors['pp'] for p in preds_class]
        
        bars2 = ax2.barh(models_class, preds_class, color=colors_class, edgecolor='black', linewidth=2)
        ax2.set_xlim(0, 1.2)
        ax2.set_xlabel('Prediction (0=PE, 1=PP)', fontsize=11, fontweight='bold')
        ax2.set_title('Classification Model Votes', fontsize=13, fontweight='bold', pad=15)
        ax2.set_xticks([0, 0.5, 1])
        ax2.set_xticklabels(['PE', 'Uncertain', 'PP'])
        ax2.grid(axis='x', alpha=0.3, linestyle='--')
        
        # Add value labels
        for i, (bar, val) in enumerate(zip(bars2, preds_class)):
            label = "🧬 PE" if val == 0 else "🧬 PP"
            ax2.text(val + 0.05, i, label, va='center', fontsize=10, fontweight='bold')
        
        plt.suptitle('Model Ensemble Breakdown - Individual Votes', 
                    fontsize=15, fontweight='bold', y=1.00)
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/{filename}', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close()
        
        return f'{self.output_dir}/{filename}'
    
    def create_water_quality_indicator(self, plastic_count, severity='low', 
                                     filename='water_quality.png'):
        """
        Create water quality indicator showing contamination level
        
        Args:
            plastic_count: Number of plastic particles detected
            severity: 'low', 'medium', 'high', 'critical'
            filename: Output filename
        """
        fig, ax = plt.subplots(figsize=(10, 8), facecolor='white')
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis('off')
        
        # Severity mapping
        severity_map = {
            'low': {'color': '#4CAF50', 'label': 'SAFE', 'emoji': '✅'},
            'medium': {'color': '#FF9800', 'label': 'CAUTION', 'emoji': '⚠️'},
            'high': {'color': '#F44336', 'label': 'WARNING', 'emoji': '⛔'},
            'critical': {'color': '#B71C1C', 'label': 'CRITICAL', 'emoji': '🚨'}
        }
        
        sev = severity_map.get(severity, severity_map['low'])
        
        # Title
        ax.text(5, 9.5, "Water Quality Assessment", fontsize=18, ha='center', va='top',
               fontweight='bold', color=self.colors['text_dark'])
        
        # Large severity indicator
        circle = plt.Circle((5, 7), 1.2, color=sev['color'], alpha=0.2, zorder=1)
        ax.add_patch(circle)
        ax.text(5, 7, sev['emoji'], fontsize=60, ha='center', va='center', zorder=2)
        
        # Status
        ax.text(5, 5.5, "Status:", fontsize=13, ha='center', va='top',
               fontweight='bold', color='#666666')
        ax.text(5, 5, sev['label'], fontsize=22, ha='center', va='top',
               fontweight='bold', color=sev['color'])
        
        # Contamination level bar
        ax.text(1, 3.8, "Contamination:", fontsize=12, ha='left', va='top',
               fontweight='bold', color=self.colors['text_dark'])
        
        # Scale from 0-100
        if severity == 'low':
            contamination = 15
        elif severity == 'medium':
            contamination = 45
        elif severity == 'high':
            contamination = 75
        else:
            contamination = 95
        
        # Background bar
        bar_bg = Rectangle((1, 3.2), 8, 0.4, facecolor='#E0E0E0', zorder=1)
        ax.add_patch(bar_bg)
        
        # Filled bar
        bar_fill = Rectangle((1, 3.2), (8 * contamination / 100), 0.4,
                            facecolor=sev['color'], zorder=2)
        ax.add_patch(bar_fill)
        
        ax.text(9.3, 3.4, f'{contamination}%', fontsize=11, ha='left', va='center',
               fontweight='bold', color=sev['color'])
        
        # Plastic particles info
        ax.text(1, 2.3, f"Detected: {plastic_count} particles", fontsize=12, 
               ha='left', va='top', color=self.colors['text_dark'], fontweight='bold')
        
        # Recommendation
        if severity == 'low':
            rec = "✓ Safe for consumption\n✓ No treatment needed"
        elif severity == 'medium':
            rec = "⚠ Not recommended for drinking\n⚠ Consider treatment"
        elif severity == 'high':
            rec = "✗ Unsafe for any use\n✗ Treatment required"
        else:
            rec = "✗ Severely contaminated\n✗ Immediate action needed"
        
        ax.text(1, 1.3, "Recommendation:", fontsize=11, ha='left', va='top',
               fontweight='bold', color='#666666')
        ax.text(1, 0.8, rec, fontsize=10, ha='left', va='top',
               color=self.colors['text_dark'], family='monospace')
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/{filename}', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close()
        
        return f'{self.output_dir}/{filename}'
    
    def create_history_chart(self, history_data, filename='history_chart.png'):
        """
        Create a history chart of past detections
        
        Args:
            history_data: List of dicts with 'timestamp', 'is_plastic', 'confidence'
            filename: Output filename
        """
        if not history_data or len(history_data) == 0:
            return None
        
        fig, ax = plt.subplots(figsize=(12, 6), facecolor='white')
        
        # Extract data
        timestamps = [h['timestamp'] if isinstance(h['timestamp'], str) 
                     else h['timestamp'].strftime('%H:%M') for h in history_data]
        confidences = [h['confidence'] for h in history_data]
        is_plastics = [h['is_plastic'] for h in history_data]
        
        # Create points
        colors = [self.colors['plastic'] if p else self.colors['non_plastic'] for p in is_plastics]
        
        # Plot
        ax.scatter(range(len(timestamps)), confidences, s=200, c=colors, 
                  edgecolors='black', linewidths=2, alpha=0.7, zorder=2)
        
        # Line connecting points
        ax.plot(range(len(timestamps)), confidences, 'k--', alpha=0.3, zorder=1)
        
        # Formatting
        ax.set_ylim(0, 1.1)
        ax.set_ylabel('Detection Confidence', fontsize=12, fontweight='bold')
        ax.set_xlabel('Sample #', fontsize=12, fontweight='bold')
        ax.set_title('Detection History', fontsize=14, fontweight='bold', pad=15)
        ax.set_xticks(range(len(timestamps)))
        ax.set_xticklabels(range(1, len(timestamps) + 1))
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_yticklabels(['0%', '25%', '50%', '75%', '100%'])
        
        # Legend
        plastic_patch = mpatches.Patch(color=self.colors['plastic'], label='Plastic Detected')
        clean_patch = mpatches.Patch(color=self.colors['non_plastic'], label='No Plastic')
        ax.legend(handles=[plastic_patch, clean_patch], loc='upper left', fontsize=10)
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/{filename}', dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        plt.close()
        
        return f'{self.output_dir}/{filename}'
    
    def create_complete_report(self, result, history_data=None):
        """
        Generate all visualizations for a complete report
        
        Args:
            result: Dict with detection and classification results
            history_data: Optional list of historical results
        
        Returns:
            Dict with paths to all generated images
        """
        report = {}
        
        # Detection result card
        report['detection_card'] = self.create_detection_result_card(
            result['is_plastic'],
            result['detection_confidence'],
            'detection_card.png'
        )
        
        # Detection confidence gauge
        report['detection_gauge'] = self.create_gauge_chart(
            result['detection_confidence'],
            'Detection Confidence',
            'detection_gauge.png'
        )
        
        # Classification (if plastic detected)
        if result['is_plastic']:
            report['classification_card'] = self.create_classification_card(
                result['polymer_type'],
                result['classification_confidence'],
                'classification_card.png'
            )
            report['classification_gauge'] = self.create_gauge_chart(
                result['classification_confidence'],
                'Classification Confidence',
                'classification_gauge.png'
            )
        
        # Water quality indicator
        if result['detection_confidence'] > 0.9:
            severity = 'critical' if result['is_plastic'] else 'low'
        elif result['detection_confidence'] > 0.75:
            severity = 'high' if result['is_plastic'] else 'medium'
        else:
            severity = 'medium' if result['is_plastic'] else 'low'
        
        report['water_quality'] = self.create_water_quality_indicator(
            1 if result['is_plastic'] else 0,
            severity,
            'water_quality.png'
        )
        
        # History (if available)
        if history_data and len(history_data) > 0:
            report['history'] = self.create_history_chart(
                history_data,
                'history_chart.png'
            )
        
        return report

# ============================================================================
# TEST & DEMO
# ============================================================================

if __name__ == "__main__":
    print("🎨 Creating sample visualizations...")
    
    # Initialize visualizer
    viz = MicroplasticsVisualizer(output_dir='visualizations')
    
    # Sample result 1: Plastic detected (PE)
    result1 = {
        'is_plastic': True,
        'detection_confidence': 0.989,
        'polymer_type': 'PE',
        'classification_confidence': 0.978
    }
    
    print("\n📊 Generating Report 1 (Plastic Detected - PE)...")
    report1 = viz.create_complete_report(result1)
    for key, path in report1.items():
        print(f"  ✓ {key}: {path}")
    
    # Sample result 2: No plastic
    result2 = {
        'is_plastic': False,
        'detection_confidence': 0.912,
        'polymer_type': 'Non-plastic',
        'classification_confidence': None
    }
    
    print("\n📊 Generating Report 2 (No Plastic)...")
    report2 = viz.create_complete_report(result2)
    for key, path in report2.items():
        print(f"  ✓ {key}: {path}")
    
    # Sample result 3: Plastic detected (PP)
    result3 = {
        'is_plastic': True,
        'detection_confidence': 0.975,
        'polymer_type': 'PP',
        'classification_confidence': 0.968
    }
    
    print("\n📊 Generating Report 3 (Plastic Detected - PP)...")
    report3 = viz.create_complete_report(result3)
    for key, path in report3.items():
        print(f"  ✓ {key}: {path}")
    
    # Ensemble breakdown
    print("\n📊 Generating Ensemble Breakdown...")
    detection_models = {
        'Conformer': 1,
        'Deep SVDD': 1,
        'LightGBM': 1
    }
    classification_models = {
        'SupCon': 0,  # PE
        'Multi-Task': 0,  # PE
        'CatBoost': 0  # PE
    }
    ensemble_path = viz.create_ensemble_breakdown(detection_models, classification_models)
    print(f"  ✓ Ensemble breakdown: {ensemble_path}")
    
    # History chart
    print("\n📊 Generating History Chart...")
    history = [
        {'timestamp': '10:30', 'is_plastic': True, 'confidence': 0.95},
        {'timestamp': '10:31', 'is_plastic': True, 'confidence': 0.92},
        {'timestamp': '10:32', 'is_plastic': False, 'confidence': 0.88},
        {'timestamp': '10:33', 'is_plastic': True, 'confidence': 0.97},
    ]
    history_path = viz.create_history_chart(history)
    print(f"  ✓ History chart: {history_path}")
    
    print("\n✅ All visualizations generated successfully!")
    print(f"\n📁 Check the 'visualizations/' folder for PNG images")
