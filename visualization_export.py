"""
Visualization JSON Export & API Integration
Allows visualizations to be easily exported as JSON and integrated with mobile apps
"""

import json
import base64
import os
from datetime import datetime
from pathlib import Path

class VisualizationExporter:
    """Export visualizations as JSON for app integration"""
    
    def __init__(self, visualization_dir='visualizations'):
        self.viz_dir = visualization_dir
        os.makedirs(visualization_dir, exist_ok=True)
    
    def image_to_base64(self, image_path):
        """Convert image to base64 string for JSON embedding"""
        with open(image_path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')
    
    def export_result_json(self, result, image_paths=None):
        """
        Export complete result as JSON with embedded images or references
        
        Args:
            result: Detection/classification results dict
            image_paths: Dict of visualization image paths
        
        Returns:
            JSON string with all data
        """
        export_data = {
            'timestamp': datetime.now().isoformat(),
            'detection': {
                'is_plastic': result['is_plastic'],
                'confidence': round(result['detection_confidence'], 4),
                'confidence_percent': round(result['detection_confidence'] * 100, 2)
            },
            'classification': {
                'polymer_type': result.get('polymer_type', 'N/A'),
                'confidence': round(result.get('classification_confidence', 0), 4) if result['is_plastic'] else None,
                'confidence_percent': round(result.get('classification_confidence', 0) * 100, 2) if result['is_plastic'] else None
            },
            'processing': {
                'processing_time_ms': result.get('processing_time_ms', None)
            },
            'visualizations': {}
        }
        
        # Add image references or embedded base64
        if image_paths:
            for viz_name, img_path in image_paths.items():
                if os.path.exists(img_path):
                    # Option 1: File reference (recommended for apps)
                    export_data['visualizations'][viz_name] = {
                        'type': 'file',
                        'path': img_path,
                        'format': 'png'
                    }
                    # Option 2: Embedded base64 (for direct JSON usage)
                    # export_data['visualizations'][viz_name] = {
                    #     'type': 'base64',
                    #     'format': 'png',
                    #     'data': self.image_to_base64(img_path)
                    # }
        
        return json.dumps(export_data, indent=2)
    
    def export_app_payload(self, result, image_paths=None):
        """
        Create app-ready payload with minimal data for mobile transmission
        
        Returns:
            Dict ready for JSON serialization
        """
        payload = {
            'status': 'plastic' if result['is_plastic'] else 'clean',
            'detection': {
                'value': result['detection_confidence'],
                'percent': round(result['detection_confidence'] * 100, 1)
            }
        }
        
        if result['is_plastic']:
            payload['polymer'] = {
                'type': result.get('polymer_type', 'Unknown'),
                'confidence': result.get('classification_confidence', 0),
                'percent': round(result.get('classification_confidence', 0) * 100, 1)
            }
        
        if image_paths:
            payload['images'] = {}
            for key, path in image_paths.items():
                if os.path.exists(path):
                    payload['images'][key] = str(path)
        
        return payload
    
    def create_csv_export(self, results_list, filename='results.csv'):
        """
        Export multiple results to CSV for analysis
        
        Args:
            results_list: List of result dicts
            filename: Output CSV filename
        """
        import csv
        
        filepath = os.path.join(self.viz_dir, filename)
        
        with open(filepath, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'timestamp', 'is_plastic', 'detection_confidence',
                'polymer_type', 'classification_confidence', 'processing_time_ms'
            ])
            writer.writeheader()
            
            for result in results_list:
                writer.writerow({
                    'timestamp': result.get('timestamp', datetime.now().isoformat()),
                    'is_plastic': result['is_plastic'],
                    'detection_confidence': result['detection_confidence'],
                    'polymer_type': result.get('polymer_type', 'N/A'),
                    'classification_confidence': result.get('classification_confidence', None),
                    'processing_time_ms': result.get('processing_time_ms', None)
                })
        
        return filepath

# ============================================================================
# FLASK APP FOR SERVING VISUALIZATIONS
# ============================================================================

try:
    from flask import Flask, jsonify, request, send_file
    from flask_cors import CORS
    
    class VisualizationAPI:
        """Flask API for serving visualizations to mobile/web apps"""
        
        def __init__(self, port=5001):
            self.app = Flask(__name__)
            CORS(self.app)  # Enable CORS for mobile apps
            self.port = port
            self.exporter = VisualizationExporter()
            self.visualizer = None  # Will be set externally
            self._setup_routes()
        
        def _setup_routes(self):
            """Setup Flask routes"""
            
            @self.app.route('/health', methods=['GET'])
            def health():
                return jsonify({'status': 'ok', 'version': '1.0'})
            
            @self.app.route('/visualize', methods=['POST'])
            def visualize():
                """Generate visualizations for given results"""
                try:
                    data = request.get_json()
                    
                    result = {
                        'is_plastic': data.get('is_plastic', False),
                        'detection_confidence': data.get('detection_confidence', 0),
                        'polymer_type': data.get('polymer_type', 'Unknown'),
                        'classification_confidence': data.get('classification_confidence', 0),
                        'processing_time_ms': data.get('processing_time_ms', 0)
                    }
                    
                    if self.visualizer is None:
                        from visualization_module import MicroplasticsVisualizer
                        self.visualizer = MicroplasticsVisualizer()
                    
                    # Generate visualizations
                    report = self.visualizer.create_complete_report(result)
                    
                    # Create payload
                    payload = self.exporter.export_app_payload(result, report)
                    
                    return jsonify({
                        'success': True,
                        'data': payload
                    })
                
                except Exception as e:
                    return jsonify({
                        'success': False,
                        'error': str(e)
                    }), 400
            
            @self.app.route('/image/<image_name>', methods=['GET'])
            def get_image(image_name):
                """Serve visualization images"""
                filepath = os.path.join(self.exporter.viz_dir, image_name)
                
                if os.path.exists(filepath):
                    return send_file(filepath, mimetype='image/png')
                else:
                    return jsonify({'error': 'Image not found'}), 404
            
            @self.app.route('/export/json', methods=['POST'])
            def export_json():
                """Export results as JSON"""
                data = request.get_json()
                
                result = {
                    'is_plastic': data.get('is_plastic', False),
                    'detection_confidence': data.get('detection_confidence', 0),
                    'polymer_type': data.get('polymer_type', 'Unknown'),
                    'classification_confidence': data.get('classification_confidence', 0),
                    'processing_time_ms': data.get('processing_time_ms', 0)
                }
                
                json_export = self.exporter.export_result_json(result)
                
                return self.app.response_class(
                    response=json_export,
                    status=200,
                    mimetype='application/json'
                )
            
            @self.app.route('/models/info', methods=['GET'])
            def model_info():
                """Get information about the models"""
                return jsonify({
                    'detection_models': [
                        'Conformer Autoencoder (93.99%)',
                        'Deep SVDD (93.34%)',
                        'LightGBM (100%)'
                    ],
                    'classification_models': [
                        'SupCon Transformer (50.10%)',
                        'Multi-Task Transformer (91.98%)',
                        'CatBoost (98.24%)'
                    ],
                    'ensemble_detection_accuracy': '98.96%',
                    'ensemble_classification_accuracy': '97.85%',
                    'inference_time_ms': '300-500'
                })
        
        def run(self, debug=False):
            """Start Flask server"""
            self.app.run(host='0.0.0.0', port=self.port, debug=debug)

except ImportError:
    print("⚠️  Flask not available. Visualization API requires: pip install flask flask-cors")

# ============================================================================
# USAGE EXAMPLES
# ============================================================================

if __name__ == "__main__":
    print("🚀 Visualization Export Module")
    print("=" * 50)
    
    # Example 1: Export as JSON
    print("\n1️⃣  JSON Export Example:")
    exporter = VisualizationExporter()
    
    sample_result = {
        'is_plastic': True,
        'detection_confidence': 0.989,
        'polymer_type': 'PE',
        'classification_confidence': 0.978,
        'processing_time_ms': 420
    }
    
    json_str = exporter.export_result_json(sample_result)
    print(json_str[:300] + "...")
    
    # Example 2: App payload
    print("\n2️⃣  App Payload Example:")
    payload = exporter.export_app_payload(sample_result)
    print(json.dumps(payload, indent=2))
    
    # Example 3: CSV export
    print("\n3️⃣  CSV Export Example:")
    results = [
        {'timestamp': '2025-12-04 10:30:00', 'is_plastic': True, 'detection_confidence': 0.98, 'polymer_type': 'PE', 'classification_confidence': 0.97, 'processing_time_ms': 420},
        {'timestamp': '2025-12-04 10:31:00', 'is_plastic': False, 'detection_confidence': 0.91, 'polymer_type': None, 'classification_confidence': None, 'processing_time_ms': 380},
    ]
    csv_path = exporter.create_csv_export(results)
    print(f"✓ CSV saved to: {csv_path}")
    
    # Example 4: Flask API (uncomment to run)
    # print("\n4️⃣  Starting Flask API...")
    # api = VisualizationAPI(port=5001)
    # print("Server running at http://localhost:5001")
    # api.run()
