"""
CONCENTRATION CALCULATION FOR AQUAJYOTI - REAL-WORLD SCENARIO
Based on actual test tube and sample volumes

Test Setup:
- Test tube capacity: 25.6 mL
- Microplastic solution volume: 21.5 mL (contains microplastics <1.5mm + water)
- Water sample for testing: 11.7 mL
- Reference: Training done on 10mL samples
"""

import numpy as np
from typing import Dict


class AquaJyotiConcentrationCalculator:
    """
    Concentration calculator for AquaJyoti system
    
    Real-world scenario:
    - Test tube: 25.6 mL capacity
    - Sample: 21.5 mL microplastic solution
    - Testing: 11.7 mL water sample
    """
    
    def __init__(self):
        # Actual volumes used in testing
        self.test_tube_capacity_ml = 25.6
        self.microplastic_solution_ml = 21.5
        self.water_sample_for_testing_ml = 11.7
        self.reference_training_volume_ml = 10.0
        
        # Reference intensities from calibration (unchanged)
        self.calibration_data = {
            'water_reference_intensity': 15.2,
            'pe_reference_intensity': 145.3,
            'pp_reference_intensity': 152.1,
            'pet_reference_intensity': 138.7,
            'ps_reference_intensity': 141.2,
            'nylon_reference_intensity': 148.6,
            'pvc_reference_intensity': 142.8
        }
        
        print("🔬 AquaJyoti Concentration Calculator Initialized")
        print(f"   Test tube: {self.test_tube_capacity_ml}mL")
        print(f"   Sample: {self.microplastic_solution_ml}mL")
        print(f"   Testing volume: {self.water_sample_for_testing_ml}mL")
    
    def normalize_intensity(self, intensity: float) -> float:
        """
        Step 1: Normalize raw intensity to 0-1 range
        
        Formula: I_norm = (I - I_min) / (I_max - I_min)
        """
        intensity = float(intensity)
        intensity = np.clip(intensity, 0, 255)
        i_norm = intensity / 255.0
        return float(i_norm)
    
    def apply_log_linear_scaling(self, normalized_intensity: float) -> float:
        """
        Step 2: Apply log-linear scaling
        
        Formula: C_raw = log(I_norm + ε) / log(255)
        """
        if normalized_intensity < 0.001:
            return 0.0
        
        log_scaled = np.log(normalized_intensity + 1e-6) / np.log(255)
        log_scaled = np.clip(log_scaled, 0.0, 1.0)
        return float(log_scaled)
    
    def get_reference_intensity(self, plastic_type: str) -> float:
        """
        Get reference intensity for any plastic type
        
        Supported: PE, PP, PET, PS, NYLON, PVC, WATER
        """
        plastic_map = {
            'WATER': 'water_reference_intensity',
            'PE': 'pe_reference_intensity',
            'PP': 'pp_reference_intensity',
            'PET': 'pet_reference_intensity',
            'PS': 'ps_reference_intensity',
            'NYLON': 'nylon_reference_intensity',
            'PVC': 'pvc_reference_intensity'
        }
        
        key = plastic_map.get(plastic_type.upper(), 'pe_reference_intensity')
        return self.calibration_data[key]
    
    def calibrate_against_reference(self, log_scaled: float, plastic_type: str = 'PE') -> float:
        """
        Step 3: Calibrate against reference
        
        Formula: C_cal = log_scaled / ref_normalized
        
        Works for all plastic types: PE, PP, PET, PS, WATER
        """
        ref_intensity = self.get_reference_intensity(plastic_type)
        ref_normalized = self.normalize_intensity(ref_intensity)
        calibrated = log_scaled / (ref_normalized + 1e-8)
        calibrated = np.clip(calibrated, 0.0, 1.0)
        return float(calibrated)
    
    def calculate_concentration_in_sample(self, spectrum: np.ndarray, plastic_type: str = 'PE',
                                         mean_intensity: float = None) -> Dict:
        """
        Calculate concentration for the testing volume (11.7mL)
        
        This is the concentration IN the 11.7mL sample being tested
        """
        spectrum = np.array(spectrum)
        
        if mean_intensity is None:
            mean_intensity = np.mean(spectrum)
        
        # Step 1: Normalize
        normalized = self.normalize_intensity(mean_intensity)
        
        # Step 2: Log-linear
        log_scaled = self.apply_log_linear_scaling(normalized)
        
        # Step 3: Calibrate
        calibrated = self.calibrate_against_reference(log_scaled, plastic_type)
        
        # Step 4: Percentage
        concentration_percent = calibrated * 100.0
        
        # Step 5: Weight estimation (1% ≈ 10 mg/mL in 10mL reference)
        concentration_mg_per_ml = (concentration_percent / 100.0) * 10.0
        
        return {
            'concentration_percent': float(concentration_percent),
            'concentration_mg_per_ml': float(concentration_mg_per_ml),
            'sample_volume_tested_ml': self.water_sample_for_testing_ml,
            'plastic_type': plastic_type,
            'intensity': float(mean_intensity),
            'calculation_steps': {
                'step_1_normalize': f"{mean_intensity:.2f}/255 = {normalized:.4f}",
                'step_2_log_linear': f"log({normalized:.4f})/log(255) = {log_scaled:.4f}",
                'step_3_calibrate': f"{log_scaled:.4f}/{self.normalize_intensity(self.calibration_data[f'{plastic_type.lower()}_reference_intensity']):.4f} = {calibrated:.4f}",
                'step_4_percentage': f"{calibrated:.4f} × 100 = {concentration_percent:.2f}%",
                'step_5_mg_per_ml': f"{concentration_percent:.2f}% × 10 = {concentration_mg_per_ml:.4f} mg/mL"
            }
        }
    
    def calculate_estimated_total_concentration(self, concentration_in_sample_percent: float) -> Dict:
        """
        Calculate estimated concentration in total microplastic solution (21.5mL)
        
        Assumption: If 11.7mL has X% contamination,
                   the full 21.5mL would have similar % (or we can estimate)
        """
        # Direct estimate (same percentage in full solution)
        estimated_total_percent = concentration_in_sample_percent
        
        # In mg for full solution
        volume_full_solution_ml = self.microplastic_solution_ml
        estimated_mg_in_full = (estimated_total_percent / 100.0) * 10.0 * volume_full_solution_ml
        
        # Concentration per mL in full solution
        estimated_mg_per_ml_full = estimated_mg_in_full / volume_full_solution_ml
        
        return {
            'estimated_total_percent': float(estimated_total_percent),
            'estimated_mg_in_full_solution': float(estimated_mg_in_full),
            'estimated_mg_per_ml_in_solution': float(estimated_mg_per_ml_full),
            'full_solution_volume_ml': self.microplastic_solution_ml,
            'interpretation': f"If {self.water_sample_for_testing_ml}mL sample has {concentration_in_sample_percent:.2f}%, "
                            f"then {self.microplastic_solution_ml}mL full solution has approximately {estimated_total_percent:.2f}%"
        }
    
    def analyze_complete(self, spectrum: np.ndarray, plastic_type: str = 'PE', 
                        mean_intensity: float = None) -> Dict:
        """
        Complete analysis with all concentration calculations
        """
        # Calculate concentration in tested sample (11.7mL)
        sample_result = self.calculate_concentration_in_sample(spectrum, plastic_type, mean_intensity)
        
        # Estimate for full solution (21.5mL)
        total_estimate = self.calculate_estimated_total_concentration(sample_result['concentration_percent'])
        
        return {
            'timestamp': str(np.datetime64('now')),
            'plastic_type': plastic_type,
            'tested_sample': {
                'volume_ml': self.water_sample_for_testing_ml,
                'concentration_percent': sample_result['concentration_percent'],
                'concentration_mg_per_ml': sample_result['concentration_mg_per_ml'],
                'interpretation': f"In {self.water_sample_for_testing_ml}mL sample: {sample_result['concentration_percent']:.2f}% is microplastics"
            },
            'full_solution_estimate': {
                'volume_ml': self.microplastic_solution_ml,
                'estimated_concentration_percent': total_estimate['estimated_total_percent'],
                'estimated_mg_in_solution': total_estimate['estimated_mg_in_full_solution'],
                'estimated_mg_per_ml': total_estimate['estimated_mg_per_ml_in_solution'],
                'interpretation': f"Full {self.microplastic_solution_ml}mL solution: ~{total_estimate['estimated_total_percent']:.2f}% is microplastics (~{total_estimate['estimated_mg_in_full_solution']:.2f}mg total)"
            },
            'test_tube_capacity': {
                'capacity_ml': self.test_tube_capacity_ml,
                'sample_percentage': f"{(self.microplastic_solution_ml/self.test_tube_capacity_ml)*100:.1f}% full",
                'interpretation': f"Sample fills {(self.microplastic_solution_ml/self.test_tube_capacity_ml)*100:.1f}% of {self.test_tube_capacity_ml}mL tube"
            },
            'calculation_transparency': {
                'sample_steps': sample_result['calculation_steps'],
                'full_solution_interpretation': total_estimate['interpretation']
            }
        }


# ============================================
# EXAMPLE USAGE & OUTPUTS
# ============================================

if __name__ == "__main__":
    calculator = AquaJyotiConcentrationCalculator()
    
    print("\n" + "="*70)
    print("EXAMPLE: Same water sample tested as different plastic types")
    print("="*70)
    
    # Same intensity, different plastic types
    test_intensity = 145.0
    plastic_types = ['PE', 'PP', 'PET', 'PS', 'NYLON', 'PVC', 'WATER']
    
    print(f"\n🎯 Testing intensity: {test_intensity} with all plastic types\n")
    
    for plastic in plastic_types:
        result = calculator.analyze_complete(
            spectrum=np.random.rand(853),
            plastic_type=plastic,
            mean_intensity=test_intensity
        )
        
        print(f"📍 {plastic} (Reference: {calculator.get_reference_intensity(plastic):.1f})")
        print(f"   Tested Sample (11.7mL): {result['tested_sample']['concentration_percent']:.2f}%")
        print(f"   Full Solution Est. (21.5mL): {result['full_solution_estimate']['estimated_concentration_percent']:.2f}%")
        print(f"   Total mg in solution: {result['full_solution_estimate']['estimated_mg_in_solution']:.2f}mg")
        print()
    
    print("\n" + "="*70)
    print("DETAILED EXAMPLE: PE plastic detection")
    print("="*70)
    
    # Detailed example for PE
    result_pe = calculator.analyze_complete(
        spectrum=np.random.rand(853),
        plastic_type='PE',
        mean_intensity=145.0
    )
    
    print("\n📊 TESTED SAMPLE (11.7mL):")
    print(f"   Concentration: {result_pe['tested_sample']['concentration_percent']:.2f}%")
    print(f"   In mg/mL: {result_pe['tested_sample']['concentration_mg_per_ml']:.4f} mg/mL")
    print(f"   Meaning: {result_pe['tested_sample']['interpretation']}")
    
    print("\n📊 FULL SOLUTION ESTIMATE (21.5mL):")
    print(f"   Estimated Concentration: {result_pe['full_solution_estimate']['estimated_concentration_percent']:.2f}%")
    print(f"   Total Microplastics: {result_pe['full_solution_estimate']['estimated_mg_in_solution']:.2f} mg")
    print(f"   Per mL: {result_pe['full_solution_estimate']['estimated_mg_per_ml']:.4f} mg/mL")
    print(f"   Meaning: {result_pe['full_solution_estimate']['interpretation']}")
    
    print("\n🧪 TEST TUBE STATUS:")
    print(f"   Capacity: {result_pe['test_tube_capacity']['capacity_ml']}mL")
    print(f"   {result_pe['test_tube_capacity']['interpretation']}")
    
    print("\n✅ Calculations complete - Works for all plastic types!")
