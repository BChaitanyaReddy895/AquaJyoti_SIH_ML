"""
Hardware Controller for AquaJyoti System
Controls GPIO pins for solenoid valves, LEDs, and relay module

Hardware Configuration:
- GPIO17: Solenoid Valve 1 (Water inlet)
- GPIO27: Solenoid Valve 2 (Dye inlet)
- GPIO22: LED Control (Excitation LEDs)
- GPIO23: Relay module JD-VCC control
- 12V Battery → LM2596 Buck converter → 5V rail
- Flyback diodes on solenoid coils for spike protection
"""

import RPi.GPIO as GPIO
import time
import logging
from typing import Dict, Optional
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class HardwareController:
    """
    Main hardware control interface
    Manages GPIO pins, solenoid valves, LEDs, and relays
    """
    
    # GPIO Pin Assignments
    GPIO_SOLENOID_WATER = 17      # IN1 on relay module - water inlet
    GPIO_SOLENOID_DYE = 27        # IN2 on relay module - dye inlet
    GPIO_LED_EXCITATION = 22      # PWM control for LED brightness
    GPIO_RELAY_ENABLE = 23        # Relay module enable (JD-VCC)
    
    # Timing Parameters (in seconds)
    WATER_INLET_TIME = 5.0        # How long to pump water (5 seconds)
    DYE_DOSING_TIME = 2.0         # How long to dose dye (2 seconds)
    MIXING_TIME = 10.0            # Time to let dye mix (10 seconds)
    LED_WARMUP_TIME = 1.0         # LED stabilization time
    DRAINAGE_TIME = 3.0           # Excess dye drainage time
    DETECTION_TIME = 5.0          # How long to run detection
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize hardware controller
        
        Args:
            config_path: Path to JSON config file with timing parameters
        """
        self.config = self._load_config(config_path)
        self.gpio_initialized = False
        self.led_pwm = None
        self.relay_active = False
        
        logger.info("🔧 Hardware Controller Initializing...")
        self._setup_gpio()
        logger.info("✓ Hardware Controller Ready")
    
    def _load_config(self, config_path: Optional[str]) -> Dict:
        """Load timing configuration from JSON file"""
        default_config = {
            'water_inlet_time': self.WATER_INLET_TIME,
            'dye_dosing_time': self.DYE_DOSING_TIME,
            'mixing_time': self.MIXING_TIME,
            'led_warmup_time': self.LED_WARMUP_TIME,
            'drainage_time': self.DRAINAGE_TIME,
            'detection_time': self.DETECTION_TIME,
            'led_frequency_hz': 1000,
            'led_brightness_percent': 100
        }
        
        if config_path:
            try:
                with open(config_path, 'r') as f:
                    config = json.load(f)
                default_config.update(config.get('hardware', {}))
                logger.info(f"✓ Loaded config from {config_path}")
            except Exception as e:
                logger.warning(f"⚠️ Could not load config: {e}, using defaults")
        
        return default_config
    
    def _setup_gpio(self):
        """
        Setup GPIO pins for control
        
        Grounding Strategy:
        - Battery negative (-) → common ground
        - Buck converter OUT- → common ground
        - Relay GND → common ground
        - Pi GND → common ground
        - All tied together as single reference
        """
        try:
            # Use BCM (Broadcom) GPIO numbering
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            
            # Setup output pins
            pins_to_setup = [
                self.GPIO_SOLENOID_WATER,
                self.GPIO_SOLENOID_DYE,
                self.GPIO_LED_EXCITATION,
                self.GPIO_RELAY_ENABLE
            ]
            
            for pin in pins_to_setup:
                GPIO.setup(pin, GPIO.OUT)
                GPIO.output(pin, GPIO.LOW)
                logger.info(f"✓ GPIO {pin} configured as output")
            
            # Setup PWM for LED brightness control
            self.led_pwm = GPIO.PWM(self.GPIO_LED_EXCITATION, 
                                   self.config['led_frequency_hz'])
            
            self.gpio_initialized = True
            logger.info("✓ All GPIO pins configured successfully")
            
        except Exception as e:
            logger.error(f"❌ GPIO setup failed: {e}")
            raise
    
    # ========================================================================
    # RELAY & SOLENOID CONTROL
    # ========================================================================
    
    def enable_relay_power(self):
        """
        Enable 12V relay power for solenoid valves
        
        Hardware connection:
        - Relay JD-VCC ← GPIO23 (5V from buck converter)
        - Relay GND ← Common ground
        """
        try:
            GPIO.output(self.GPIO_RELAY_ENABLE, GPIO.HIGH)
            self.relay_active = True
            logger.info("🔌 Relay power enabled (12V solenoid circuit active)")
            time.sleep(0.5)  # Allow relay to stabilize
        except Exception as e:
            logger.error(f"❌ Failed to enable relay: {e}")
            raise
    
    def disable_relay_power(self):
        """Disable relay power (emergency stop)"""
        try:
            GPIO.output(self.GPIO_RELAY_ENABLE, GPIO.LOW)
            GPIO.output(self.GPIO_SOLENOID_WATER, GPIO.LOW)
            GPIO.output(self.GPIO_SOLENOID_DYE, GPIO.LOW)
            self.relay_active = False
            logger.info("⛔ Relay power disabled (emergency stop)")
        except Exception as e:
            logger.error(f"❌ Failed to disable relay: {e}")
            raise
    
    def open_water_valve(self, duration: Optional[float] = None) -> float:
        """
        Open water inlet solenoid valve
        
        Hardware:
        - 12V solenoid coil with flyback diode
        - Controlled via relay IN1 (GPIO17)
        - 5V GPIO signal activates 12V solenoid
        
        Args:
            duration: How long to keep valve open (None = use config)
        
        Returns:
            Actual duration water was pumped
        """
        if not self.relay_active:
            logger.warning("⚠️ Relay not enabled, enabling now...")
            self.enable_relay_power()
        
        duration = duration or self.config['water_inlet_time']
        
        try:
            logger.info(f"💧 Opening water inlet valve for {duration}s...")
            GPIO.output(self.GPIO_SOLENOID_WATER, GPIO.HIGH)
            time.sleep(duration)
            GPIO.output(self.GPIO_SOLENOID_WATER, GPIO.LOW)
            logger.info(f"✓ Water valve closed ({duration}s elapsed)")
            return duration
        except Exception as e:
            logger.error(f"❌ Water valve control failed: {e}")
            GPIO.output(self.GPIO_SOLENOID_WATER, GPIO.LOW)
            raise
    
    def dose_dye(self, duration: Optional[float] = None, dye_type: str = "rhodamine") -> float:
        """
        Dose fluorescent dye (Rhodamine B or Nile Red)
        
        Hardware:
        - Dye container with 12V solenoid dosing valve
        - Controlled via relay IN2 (GPIO27)
        - Flyback diode protects relay from inductive spike
        
        Args:
            duration: How long to dose (None = use config)
            dye_type: "rhodamine" or "nile_red"
        
        Returns:
            Actual duration dye was dosed
        """
        if not self.relay_active:
            logger.warning("⚠️ Relay not enabled, enabling now...")
            self.enable_relay_power()
        
        duration = duration or self.config['dye_dosing_time']
        
        try:
            logger.info(f"🧪 Dosing {dye_type} dye for {duration}s...")
            GPIO.output(self.GPIO_SOLENOID_DYE, GPIO.HIGH)
            time.sleep(duration)
            GPIO.output(self.GPIO_SOLENOID_DYE, GPIO.LOW)
            logger.info(f"✓ Dye dosing complete ({duration}s)")
            return duration
        except Exception as e:
            logger.error(f"❌ Dye dosing failed: {e}")
            GPIO.output(self.GPIO_SOLENOID_DYE, GPIO.LOW)
            raise
    
    # ========================================================================
    # LED CONTROL
    # ========================================================================
    
    def enable_leds(self, brightness_percent: Optional[float] = None, 
                   wavelength_nm: int = 450):
        """
        Enable excitation LEDs
        
        Hardware:
        - Blue LEDs (450-470nm) for Nile Red excitation
        - Powered from 12V buck converter output
        - GPIO22 controls brightness via PWM
        - Series resistors (560-680Ω) limit current
        
        Args:
            brightness_percent: LED brightness 0-100 (None = use config)
            wavelength_nm: Nominal wavelength of LEDs
        """
        brightness = brightness_percent or self.config['led_brightness_percent']
        brightness = max(0, min(100, brightness))  # Clamp 0-100
        
        try:
            if not self.led_pwm:
                logger.error("❌ LED PWM not initialized")
                return
            
            # Warm up LEDs
            logger.info(f"🔵 Warming up {wavelength_nm}nm LEDs...")
            self.led_pwm.start(brightness)
            time.sleep(self.config['led_warmup_time'])
            logger.info(f"✓ LEDs enabled at {brightness}% brightness")
            
        except Exception as e:
            logger.error(f"❌ LED enable failed: {e}")
            raise
    
    def set_led_brightness(self, brightness_percent: float):
        """
        Adjust LED brightness during operation
        
        Args:
            brightness_percent: 0-100
        """
        brightness = max(0, min(100, brightness_percent))
        try:
            if self.led_pwm:
                self.led_pwm.ChangeDutyCycle(brightness)
                logger.info(f"💡 LED brightness set to {brightness}%")
        except Exception as e:
            logger.error(f"❌ Failed to set LED brightness: {e}")
            raise
    
    def disable_leds(self):
        """Turn off excitation LEDs"""
        try:
            if self.led_pwm:
                self.led_pwm.stop()
            GPIO.output(self.GPIO_LED_EXCITATION, GPIO.LOW)
            logger.info("🔘 LEDs disabled")
        except Exception as e:
            logger.error(f"❌ LED disable failed: {e}")
            raise
    
    # ========================================================================
    # COMPLETE WORKFLOW CONTROL
    # ========================================================================
    
    def run_staining_cycle(self) -> Dict:
        """
        Complete staining cycle: water inlet → dye dosing → mixing
        
        Chamber 1 Flow:
        1. Open water inlet valve → microplastics captured on membrane
        2. Dose Rhodamine B dye → stains microplastics
        3. Allow mixing → even fluorescence coverage
        4. Drain excess dye → waste bottle
        
        Returns:
            Dictionary with timing data
        """
        logger.info("\n" + "="*60)
        logger.info("CHAMBER 1: STAINING CYCLE")
        logger.info("="*60)
        
        try:
            start_time = time.time()
            
            # Enable relay power for solenoids
            self.enable_relay_power()
            
            # Step 1: Inlet water
            logger.info("\n[Step 1/4] Water Inlet")
            water_time = self.open_water_valve()
            
            # Step 2: Dose dye
            logger.info("\n[Step 2/4] Dye Dosing")
            dye_time = self.dose_dye(dye_type="rhodamine")
            
            # Step 3: Mixing
            logger.info("\n[Step 3/4] Mixing")
            logger.info(f"Mixing for {self.config['mixing_time']}s...")
            time.sleep(self.config['mixing_time'])
            logger.info("✓ Mixing complete")
            
            # Step 4: Drainage (optional - can be manual)
            logger.info("\n[Step 4/4] Excess Dye Drainage")
            logger.info(f"Draining for {self.config['drainage_time']}s...")
            time.sleep(self.config['drainage_time'])
            logger.info("✓ Drainage complete (excess dye → waste bottle)")
            
            elapsed = time.time() - start_time
            
            logger.info("\n✓ CHAMBER 1 STAINING COMPLETE")
            logger.info(f"Total time: {elapsed:.1f}s")
            
            return {
                'status': 'success',
                'water_inlet_time': water_time,
                'dye_dosing_time': dye_time,
                'total_time': elapsed
            }
            
        except Exception as e:
            logger.error(f"❌ Staining cycle failed: {e}")
            self.disable_relay_power()
            raise
    
    def run_detection_cycle(self) -> Dict:
        """
        Complete detection cycle: LED on → camera capture → LED off
        
        Chamber 2 Flow:
        1. Turn on blue LEDs (excitation)
        2. Camera captures fluorescence images (853 wavelengths)
        3. Pi runs ML inference
        4. Turn off LEDs
        
        Returns:
            Dictionary with timing data
        """
        logger.info("\n" + "="*60)
        logger.info("CHAMBER 2: DETECTION CYCLE")
        logger.info("="*60)
        
        try:
            start_time = time.time()
            
            # Step 1: Enable LEDs
            logger.info("\n[Step 1/3] Excitation LEDs")
            self.enable_leds(brightness_percent=100, wavelength_nm=450)
            
            # Step 2: Detection (camera captures + inference)
            logger.info("\n[Step 2/3] Detection")
            logger.info(f"Detecting for {self.config['detection_time']}s...")
            time.sleep(self.config['detection_time'])
            logger.info("✓ Detection capture complete")
            
            # Step 3: Disable LEDs
            logger.info("\n[Step 3/3] Disable LEDs")
            self.disable_leds()
            
            elapsed = time.time() - start_time
            
            logger.info("\n✓ CHAMBER 2 DETECTION COMPLETE")
            logger.info(f"Total time: {elapsed:.1f}s")
            
            return {
                'status': 'success',
                'detection_time': self.config['detection_time'],
                'total_time': elapsed
            }
            
        except Exception as e:
            logger.error(f"❌ Detection cycle failed: {e}")
            self.disable_leds()
            raise
    
    def run_complete_test(self) -> Dict:
        """
        Run complete test workflow:
        Chamber 1 (Staining) → Chamber 2 (Detection)
        
        Returns:
            Complete test result with timings
        """
        logger.info("\n" + "="*70)
        logger.info("COMPLETE AQUAJYOTI TEST WORKFLOW")
        logger.info("="*70)
        
        results = {}
        
        try:
            # Chamber 1: Staining
            results['staining'] = self.run_staining_cycle()
            time.sleep(2)  # Pause between chambers
            
            # Chamber 2: Detection
            results['detection'] = self.run_detection_cycle()
            
            # Disable all hardware
            self.disable_relay_power()
            
            logger.info("\n" + "="*70)
            logger.info("✅ COMPLETE TEST SUCCESSFUL")
            logger.info("="*70)
            
            return {
                'status': 'success',
                'chambers': results
            }
            
        except Exception as e:
            logger.error(f"❌ Complete test failed: {e}")
            self.cleanup()
            raise
    
    # ========================================================================
    # SAFETY & CLEANUP
    # ========================================================================
    
    def cleanup(self):
        """Emergency cleanup - ensure all hardware is OFF"""
        logger.info("\n🛑 Emergency Cleanup")
        
        try:
            # Turn off everything
            if self.led_pwm:
                self.led_pwm.stop()
            
            GPIO.output(self.GPIO_SOLENOID_WATER, GPIO.LOW)
            GPIO.output(self.GPIO_SOLENOID_DYE, GPIO.LOW)
            GPIO.output(self.GPIO_LED_EXCITATION, GPIO.LOW)
            GPIO.output(self.GPIO_RELAY_ENABLE, GPIO.LOW)
            
            logger.info("✓ All hardware disabled")
        except Exception as e:
            logger.error(f"❌ Cleanup error: {e}")
    
    def __del__(self):
        """Cleanup on object destruction"""
        if self.gpio_initialized:
            try:
                self.cleanup()
                GPIO.cleanup()
                logger.info("✓ GPIO cleanup complete")
            except:
                pass


# ============================================================================
# TEST & DEMONSTRATION
# ============================================================================

if __name__ == "__main__":
    controller = None
    
    try:
        # Initialize hardware
        controller = HardwareController()
        
        # Demonstrate individual controls
        print("\n" + "="*70)
        print("HARDWARE CONTROLLER DEMONSTRATION")
        print("="*70)
        
        # Note: Uncomment to run actual hardware test
        # print("\n1. Testing Relay Power...")
        # controller.enable_relay_power()
        # time.sleep(1)
        # controller.disable_relay_power()
        
        # print("\n2. Testing Water Valve...")
        # controller.enable_relay_power()
        # controller.open_water_valve(duration=2)
        # controller.disable_relay_power()
        
        # print("\n3. Testing LED Control...")
        # controller.enable_leds(brightness_percent=50)
        # time.sleep(2)
        # controller.disable_leds()
        
        print("\n✓ Hardware Controller Demo Complete")
        print("Note: Actual hardware test requires physical setup")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")
    
    finally:
        if controller:
            controller.cleanup()
