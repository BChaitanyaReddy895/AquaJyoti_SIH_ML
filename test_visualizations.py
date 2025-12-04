"""
Test script to demonstrate visualization generation
Generates sample visualizations showing all features
"""

import sys
import os
from datetime import datetime, timedelta

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from visualization_module import MicroplasticsVisualizer
from visualization_export import VisualizationExporter

def test_visualizations():
    """Generate comprehensive test visualizations"""
    
    print("=" * 60)
    print("🎨 MICROPLASTICS DETECTION APP - VISUALIZATION TEST")
    print("=" * 60)
    
    # Initialize
    visualizer = MicroplasticsVisualizer(output_dir='visualizations')
    exporter = VisualizationExporter(visualization_dir='visualizations')
    
    # ===== TEST 1: Plastic Detected (PE) =====
    print("\n" + "="*60)
    print("TEST 1: Plastic Detected (Polyethylene - PE)")
    print("="*60)
    
    result_pe = {
        'is_plastic': True,
        'detection_confidence': 0.989,
        'polymer_type': 'PE',
        'classification_confidence': 0.978,
        'processing_time_ms': 420
    }
    
    report_pe = visualizer.create_complete_report(result_pe)
    print("\n📊 Generated visualizations:")
    for key, path in report_pe.items():
        print(f"  ✓ {key:25} → {path}")
    
    print("\n📋 JSON Output:")
    json_pe = exporter.export_result_json(result_pe, report_pe)
    print(json_pe[:400] + "...\n")
    
    print("📱 App Payload:")
    payload_pe = exporter.export_app_payload(result_pe, report_pe)
    import json
    print(json.dumps(payload_pe, indent=2)[:300] + "...\n")
    
    # ===== TEST 2: No Plastic (Clean Water) =====
    print("\n" + "="*60)
    print("TEST 2: No Plastic (Clean Water - Safe)")
    print("="*60)
    
    result_clean = {
        'is_plastic': False,
        'detection_confidence': 0.912,
        'polymer_type': 'N/A',
        'classification_confidence': None,
        'processing_time_ms': 380
    }
    
    report_clean = visualizer.create_complete_report(result_clean)
    print("\n📊 Generated visualizations:")
    for key, path in report_clean.items():
        print(f"  ✓ {key:25} → {path}")
    
    # ===== TEST 3: Plastic Detected (PP) =====
    print("\n" + "="*60)
    print("TEST 3: Plastic Detected (Polypropylene - PP)")
    print("="*60)
    
    result_pp = {
        'is_plastic': True,
        'detection_confidence': 0.975,
        'polymer_type': 'PP',
        'classification_confidence': 0.968,
        'processing_time_ms': 450
    }
    
    report_pp = visualizer.create_complete_report(result_pp)
    print("\n📊 Generated visualizations:")
    for key, path in report_pp.items():
        print(f"  ✓ {key:25} → {path}")
    
    # ===== TEST 4: Ensemble Breakdown =====
    print("\n" + "="*60)
    print("TEST 4: Model Ensemble Breakdown")
    print("="*60)
    
    detection_votes = {
        'Conformer': 1,      # Detected plastic
        'Deep SVDD': 1,      # Detected plastic
        'LightGBM': 1        # Detected plastic (100% acc)
    }
    
    classification_votes = {
        'SupCon': 0,         # Predicted PE
        'Multi-Task': 0,     # Predicted PE
        'CatBoost': 0        # Predicted PE (highest acc)
    }
    
    ensemble_path = visualizer.create_ensemble_breakdown(
        detection_votes,
        classification_votes,
        'ensemble_breakdown_test.png'
    )
    print(f"\n📊 Ensemble breakdown: {ensemble_path}")
    print("\nDetection Model Votes:")
    for model, vote in detection_votes.items():
        status = "🟢 PLASTIC" if vote == 1 else "🔴 NON-PLASTIC"
        print(f"  • {model:20} → {status}")
    
    print("\nClassification Model Votes:")
    for model, vote in classification_votes.items():
        polymer = "🧬 PE" if vote == 0 else "🧬 PP"
        print(f"  • {model:20} → {polymer}")
    
    # ===== TEST 5: History Chart =====
    print("\n" + "="*60)
    print("TEST 5: Detection History Chart")
    print("="*60)
    
    history = []
    base_time = datetime.now()
    
    scenarios = [
        (True, 0.95),   # Plastic - high confidence
        (True, 0.92),   # Plastic - good confidence
        (False, 0.88),  # Clean - medium confidence
        (True, 0.97),   # Plastic - very high confidence
        (False, 0.91),  # Clean - good confidence
        (True, 0.94),   # Plastic - high confidence
    ]
    
    for i, (is_plastic, conf) in enumerate(scenarios):
        history.append({
            'timestamp': (base_time + timedelta(minutes=i)).strftime('%H:%M'),
            'is_plastic': is_plastic,
            'confidence': conf
        })
    
    history_path = visualizer.create_history_chart(history, 'history_test.png')
    print(f"\n📊 History chart: {history_path}")
    print("\nSample readings:")
    for i, h in enumerate(history, 1):
        status = "🟢 PLASTIC" if h['is_plastic'] else "🔴 CLEAN"
        print(f"  {i}. [{h['timestamp']}] {status} - {h['confidence']*100:.1f}% confidence")
    
    # ===== TEST 6: CSV Export =====
    print("\n" + "="*60)
    print("TEST 6: CSV Export for Analysis")
    print("="*60)
    
    all_results = [
        {**result_pe, 'timestamp': '2025-12-04 10:30:00'},
        {**result_clean, 'timestamp': '2025-12-04 10:31:00'},
        {**result_pp, 'timestamp': '2025-12-04 10:32:00'},
    ]
    
    csv_path = exporter.create_csv_export(all_results, 'test_results.csv')
    print(f"\n📊 CSV export: {csv_path}")
    print("\nExported data preview:")
    for result in all_results:
        print(f"  • {result.get('timestamp', 'N/A')}: ", end="")
        if result['is_plastic']:
            print(f"🟢 {result['polymer_type']} ({result['classification_confidence']*100:.1f}%)")
        else:
            print(f"🔴 CLEAN")
    
    # ===== SUMMARY =====
    print("\n" + "="*60)
    print("✅ VISUALIZATION TEST COMPLETE")
    print("="*60)
    print("\n📁 Output Directory: visualizations/")
    print("\n📊 Generated Files:")
    print("  1. detection_card.png - Plastic detection status card")
    print("  2. detection_gauge.png - Detection confidence gauge")
    print("  3. classification_card.png - Polymer type identification")
    print("  4. classification_gauge.png - Classification confidence")
    print("  5. water_quality.png - Water contamination level")
    print("  6. history_test.png - Historical readings chart")
    print("  7. ensemble_breakdown_test.png - Model voting breakdown")
    print("  8. test_results.csv - Exported results data")
    
    print("\n🚀 Integration Examples:")
    print("  • Use with React Native: Import PNG images via <Image> component")
    print("  • Use with Android: Load PNG files with Glide or Picasso")
    print("  • Use with iOS: Load PNG with UIImageView or SwiftUI Image")
    print("  • Use with Web: Serve via Flask and load with <img> or Canvas")
    
    print("\n📌 Key Features Demonstrated:")
    print("  ✓ Confidence gauges (0-100% visual indicators)")
    print("  ✓ Detection/Classification cards with status")
    print("  ✓ Polymer type identification (PE vs PP)")
    print("  ✓ Water quality assessment (Safe/Caution/Warning/Critical)")
    print("  ✓ Model ensemble voting breakdown (transparency)")
    print("  ✓ Historical data tracking and visualization")
    print("  ✓ JSON export for app integration")
    print("  ✓ CSV export for data analysis")
    
    print("\n✨ All visualizations are production-ready and app-friendly!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        test_visualizations()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
