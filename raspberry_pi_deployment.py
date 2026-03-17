#!/usr/bin/env python3
"""
AquaJyoti Raspberry Pi Deployment Script
Captures fluorescence data from HQ camera → Processes with trained models → Sends via Bluetooth
"""

import numpy as np
import json
import time
import logging
from datetime import datetime
from pathlib import Path
import threading
import queue
from collections import deque

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/aquajyoti.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('aquajyoti_rpi')

# Try importing Raspberry Pi specific libraries
try:
    from picamera2 import Picamera2
    from libcamera import controls
    CAMERA_AVAILABLE = True
    logger.info("Picamera2 available - using HQ Camera")
except ImportError:
    CAMERA_AVAILABLE = False
    logger.warning("Picamera2 not available - using simulation mode")

try:
    import pexpect
    import serial
    BLUETOOTH_AVAILABLE = True
    logger.info("Bluetooth libraries available")
except ImportError:
    BLUETOOTH_AVAILABLE = False
    logger.warning("Bluetooth libraries not available - using simulation mode")

# Import trained models
try:
    from agentic_microplastics_system import Agentic_MicroplasticsSystem
    MODELS_AVAILABLE = True
    logger.info("Models library available")
except ImportError:
    MODELS_AVAILABLE = False
    logger.error("Agentic system not available")


class CameraController:
    """Captures fluorescence data from Raspberry Pi HQ Camera"""
    
    def __init__(self, exposure_time_ms=100, gain=1.0):
        self.exposure_time_ms = exposure_time_ms
        self.gain = gain
        self.camera = None
        self.buffer = deque(maxlen=10)  # Keep last 10 frames
        
        if CAMERA_AVAILABLE:
            try:
                self.camera = Picamera2()
                self.setup_camera()
                logger.info("Camera initialized successfully")
            except Exception as e:
                logger.error(f"Camera initialization failed: {e}")
                self.camera = None
        else:
            logger.info("Camera controller in simulation mode")
    
    def setup_camera(self):
        """Configure camera for fluorescence detection"""
        if not self.camera:
            return
        
        try:
            # Configure for fluorescence (green channel at 525nm)
            config = self.camera.create_preview_configuration(
                main={"format": "RGB888", "size": (640, 480)}
            )
            self.camera.configure(config)
            
            # Set exposure and gain for fluorescence
            self.camera.set_controls({
                controls.ExposureTime: int(self.exposure_time_ms * 1000),
                controls.AnalogueGain: self.gain,
                controls.ColourGains: (1.2, 1.0)  # Enhance green
            })
            
            self.camera.start()
            time.sleep(1)  # Warm up
            logger.info(f"Camera configured: exposure={self.exposure_time_ms}ms, gain={self.gain}")
        except Exception as e:
            logger.error(f"Camera configuration failed: {e}")
    
    def capture_spectrum(self, num_samples=5):
        """
        Capture and average multiple frames to create spectrum
        Returns 853-dimensional spectrum vector
        """
        if self.camera is None:
            # Simulation mode: return synthetic fluorescence spectrum
            logger.info("Capturing spectrum (simulation mode)")
            spectrum = np.random.normal(0.7, 0.1, 853)
            spectrum = np.clip(spectrum, 0, 1)
            return spectrum
        
        try:
            intensities = []
            
            for i in range(num_samples):
                frame = self.camera.capture_array()
                
                # Extract green channel (fluorescence)
                green = frame[:, :, 1].astype(float)
                
                # Create spectrum by averaging spatial dimensions
                spectrum_slice = np.mean(green, axis=0)
                intensities.append(spectrum_slice)
            
            # Average multiple frames
            spectrum = np.mean(intensities, axis=0)
            
            # Normalize to 0-1 range
            spectrum = spectrum / 255.0
            
            # Interpolate to 853 features if needed
            if len(spectrum) != 853:
                spectrum = np.interp(
                    np.linspace(0, 1, 853),
                    np.linspace(0, 1, len(spectrum)),
                    spectrum
                )
            
            self.buffer.append(spectrum.copy())
            logger.info(f"Captured spectrum: shape={spectrum.shape}, mean={spectrum.mean():.3f}")
            
            return spectrum
            
        except Exception as e:
            logger.error(f"Spectrum capture failed: {e}")
            return None
    
    def cleanup(self):
        """Stop camera"""
        if self.camera:
            try:
                self.camera.stop()
                logger.info("Camera stopped")
            except Exception as e:
                logger.error(f"Camera stop failed: {e}")


class ModelProcessor:
    """Loads and processes with trained agentic models"""
    
    def __init__(self, model_path='trained_agents.json'):
        self.system = None
        self.model_path = model_path
        self.load_models()
    
    def load_models(self):
        """Load trained agents"""
        if not MODELS_AVAILABLE:
            logger.error("Models not available")
            return
        
        try:
            self.system = Agentic_MicroplasticsSystem()
            
            # Try to load trained session
            if Path(self.model_path).exists():
                self.system.load_session(self.model_path)
                logger.info(f"Loaded trained models from {self.model_path}")
            else:
                logger.warning(f"Trained model not found at {self.model_path}")
                logger.info("Using default pretrained models")
        
        except Exception as e:
            logger.error(f"Model loading failed: {e}")
            self.system = None
    
    def process_spectrum(self, spectrum):
        """
        Process spectrum with trained models
        Returns detection and classification results
        """
        if self.system is None:
            logger.error("Models not available")
            return None
        
        try:
            result = self.system.analyze_sample(spectrum)
            
            # Extract key information
            processed = {
                'timestamp': datetime.now().isoformat(),
                'detection': {
                    'type': result['detection']['decision'],
                    'confidence': float(result['detection']['confidence'])
                },
                'classification': None
            }
            
            if result.get('classification'):
                processed['classification'] = {
                    'type': result['classification']['plastic_type'],
                    'confidence': float(result['classification']['confidence'])
                }
            
            logger.info(f"Processed: {processed['detection']['type']} "
                       f"(conf={processed['detection']['confidence']:.2%})")
            
            return processed
        
        except Exception as e:
            logger.error(f"Processing failed: {e}")
            return None


class BluetoothTransmitter:
    """Sends results via Bluetooth to mobile app"""
    
    def __init__(self, device_address=None):
        self.device_address = device_address or "00:00:00:00:00:00"
        self.socket = None
        self.connected = False
        
        if BLUETOOTH_AVAILABLE:
            self.setup_bluetooth()
        else:
            logger.info("Bluetooth in simulation mode")
    
    def setup_bluetooth(self):
        """Initialize Bluetooth connection"""
        try:
            import bluetooth
            
            logger.info(f"Scanning for Bluetooth devices...")
            nearby_devices = bluetooth.discover_devices(lookup_names=True)
            
            if nearby_devices:
                logger.info(f"Found {len(nearby_devices)} devices:")
                for addr, name in nearby_devices:
                    logger.info(f"  - {name} ({addr})")
                
                # Try to connect to first device (app)
                if self.device_address != "00:00:00:00:00:00":
                    self.connect_device(self.device_address)
                else:
                    logger.warning("No device address specified")
            else:
                logger.warning("No Bluetooth devices found")
        
        except Exception as e:
            logger.error(f"Bluetooth setup failed: {e}")
    
    def connect_device(self, address):
        """Connect to specific Bluetooth device"""
        try:
            import bluetooth
            
            self.socket = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
            self.socket.connect((address, 1))
            self.connected = True
            logger.info(f"Connected to {address}")
        
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            self.connected = False
    
    def send_result(self, result):
        """
        Send analysis result via Bluetooth
        Format: JSON string
        """
        try:
            # Format result for transmission
            payload = {
                'type': 'analysis_result',
                'timestamp': result['timestamp'],
                'detection': result['detection'],
                'classification': result['classification']
            }
            
            json_data = json.dumps(payload)
            
            if self.connected and self.socket:
                # Send via Bluetooth
                self.socket.send(json_data.encode('utf-8') + b'\n')
                logger.info(f"Sent via Bluetooth: {json_data}")
            else:
                # Simulation mode: save to file
                with open('/tmp/results.jsonl', 'a') as f:
                    f.write(json_data + '\n')
                logger.info(f"Saved result (simulation): {json_data}")
            
            return True
        
        except Exception as e:
            logger.error(f"Transmission failed: {e}")
            return False
    
    def cleanup(self):
        """Close Bluetooth connection"""
        if self.socket:
            try:
                self.socket.close()
                logger.info("Bluetooth connection closed")
            except Exception as e:
                logger.error(f"Connection close failed: {e}")


class AquaJyotiRPiSystem:
    """Main system orchestrator"""
    
    def __init__(self, model_path='trained_agents.json'):
        self.camera = CameraController()
        self.processor = ModelProcessor(model_path)
        self.transmitter = BluetoothTransmitter()
        
        self.running = False
        self.results_queue = queue.Queue()
        self.stats = {
            'total_samples': 0,
            'plastic_detected': 0,
            'water_detected': 0,
            'start_time': datetime.now()
        }
    
    def process_loop(self, interval_seconds=5):
        """Main processing loop"""
        self.running = True
        logger.info(f"Starting main loop (interval={interval_seconds}s)")
        
        try:
            while self.running:
                # Capture spectrum
                logger.info("Capturing fluorescence data...")
                spectrum = self.camera.capture_spectrum(num_samples=5)
                
                if spectrum is None:
                    logger.warning("Spectrum capture failed, retrying...")
                    time.sleep(interval_seconds)
                    continue
                
                # Process with models
                logger.info("Processing with trained models...")
                result = self.processor.process_spectrum(spectrum)
                
                if result is None:
                    logger.warning("Processing failed, retrying...")
                    time.sleep(interval_seconds)
                    continue
                
                # Update statistics
                self.stats['total_samples'] += 1
                if result['detection']['type'] == 'PLASTIC':
                    self.stats['plastic_detected'] += 1
                else:
                    self.stats['water_detected'] += 1
                
                # Send via Bluetooth
                logger.info("Transmitting results...")
                self.transmitter.send_result(result)
                
                # Store in queue for logging
                self.results_queue.put(result)
                
                # Wait before next capture
                logger.info(f"Waiting {interval_seconds}s before next capture...")
                time.sleep(interval_seconds)
        
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        except Exception as e:
            logger.error(f"Main loop error: {e}")
        finally:
            self.cleanup()
    
    def get_statistics(self):
        """Get current system statistics"""
        uptime = (datetime.now() - self.stats['start_time']).total_seconds()
        
        stats = {
            'uptime_seconds': uptime,
            'total_samples': self.stats['total_samples'],
            'plastic_detected': self.stats['plastic_detected'],
            'water_detected': self.stats['water_detected'],
            'plastic_percentage': (
                self.stats['plastic_detected'] / max(1, self.stats['total_samples']) * 100
            ),
            'sampling_rate': (
                self.stats['total_samples'] / max(1, uptime) if uptime > 0 else 0
            )
        }
        
        return stats
    
    def print_statistics(self):
        """Print current statistics"""
        stats = self.get_statistics()
        
        print("\n" + "="*60)
        print("AquaJyoti Raspberry Pi System Statistics")
        print("="*60)
        print(f"Uptime:              {stats['uptime_seconds']:.1f}s")
        print(f"Total Samples:       {stats['total_samples']}")
        print(f"Plastic Detected:    {stats['plastic_detected']} ({stats['plastic_percentage']:.1f}%)")
        print(f"Water Detected:      {stats['water_detected']}")
        print(f"Sampling Rate:       {stats['sampling_rate']:.2f} samples/sec")
        print("="*60 + "\n")
    
    def cleanup(self):
        """Clean up all resources"""
        logger.info("Cleaning up resources...")
        self.running = False
        self.camera.cleanup()
        self.transmitter.cleanup()
        
        # Print final statistics
        self.print_statistics()
        logger.info("System shutdown complete")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='AquaJyoti Raspberry Pi Deployment'
    )
    parser.add_argument(
        '--model',
        default='trained_agents.json',
        help='Path to trained models'
    )
    parser.add_argument(
        '--interval',
        type=int,
        default=5,
        help='Sampling interval in seconds'
    )
    parser.add_argument(
        '--device',
        default=None,
        help='Bluetooth device MAC address'
    )
    
    args = parser.parse_args()
    
    logger.info("="*60)
    logger.info("AquaJyoti Raspberry Pi System Starting")
    logger.info("="*60)
    logger.info(f"Model path: {args.model}")
    logger.info(f"Sampling interval: {args.interval}s")
    logger.info(f"Bluetooth device: {args.device or 'auto-discover'}")
    
    # Initialize system
    system = AquaJyotiRPiSystem(model_path=args.model)
    
    # Start processing loop
    try:
        system.process_loop(interval_seconds=args.interval)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        system.cleanup()


if __name__ == '__main__':
    main()
