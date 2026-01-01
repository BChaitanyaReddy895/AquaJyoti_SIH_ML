"""
AquaJyoti Concentration & Confidence Calculation Module
Calculates microplastics concentration (%) and model confidence scores

Concentration Calculation:
- Formula: Fluorescence intensity → normalized spectral features → ensemble model output
- Converts raw intensity to percentage concentration in sample volume (mL)
- Uses calibration data for reference intensities of different plastic types

Confidence Calculation:
- Ensemble voting from 3 ML models (LightGBM, Conformer, Deep SVDD)
- Weighted average of model outputs
- Smoothing via rolling window to reduce noise
- Final score: 0-100 (%)
"""

import numpy as np
import json
from pathlib import Path
import logging
from collections import deque

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConcentrationCalculator:
    """
    Calculates microplastics concentration as % in given sample volume
    
    Formula Breakdown:
    1. Normalize intensity: I_norm = (I - I_min) / (I_max - I_min)
    2. Apply log-linear scaling: concentration_raw = log(I_norm + ε) / log(I_max)
    3. Calibrate against reference: concentration_% = (concentration_raw * calibration_factor) * 100
    4. Scale to volume: final_concentration = concentration_% / sample_volume_ml
    """
    
    def __init__(self, config_path='microplastics_config.json', model_dir='hybrid_models'):
        """Initialize with configuration"""
        self.config_path = Path(config_path)
        self.model_dir = Path(model_dir)
        self.load_configuration()
        
        logger.info("✅ ConcentrationCalculator initialized")
    
    def load_configuration(self):
        """Load configuration from JSON"""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            
            # Sample volume settings
            self.sample_volume_ml = config['system_configuration']['sample_volume_ml']
            self.tube_diameter_mm = config['system_configuration']['sample_tube_diameter_mm']
            self.tube_height_mm = config['system_configuration']['sample_tube_height_mm']
            
            # Concentration settings
            conc_config = config['concentration_calculation']
            self.reference_intensity_max = conc_config['reference_intensity_max']
            self.reference_intensity_min = conc_config['reference_intensity_min']
            self.calibration_factor = conc_config['calibration_factor']
            self.background_correction = conc_config['background_correction']
            
            # Calibration data for reference intensities
            self.calibration_data = config['calibration_data']
            
            logger.info(f"📋 Configuration loaded: {self.sample_volume_ml}mL sample")
        
        except FileNotFoundError:
            logger.warning(f"⚠️ Config file not found: {self.config_path}")
            logger.warning("Using default configuration...")
            self._set_defaults()
    
    def _set_defaults(self):
        """Set default values if config file not found"""
        self.sample_volume_ml = 10.0
        self.tube_diameter_mm = 12.0
        self.tube_height_mm = 80.0
        self.reference_intensity_max = 255.0
        self.reference_intensity_min = 0.0
        self.calibration_factor = 1.0
        self.background_correction = True
        self.calibration_data = {
            'water_reference_intensity': 15.2,
            'water_reference_variance': 2.1,
            'pe_reference_intensity': 145.3,
            'pe_reference_variance': 18.5,
            'pp_reference_intensity': 152.1,
            'pp_reference_variance': 19.2,
            'pet_reference_intensity': 138.7,
            'pet_reference_variance': 16.8,
            'ps_reference_intensity': 141.2,
            'ps_reference_variance': 17.5
        }
    
    def normalize_intensity(self, intensity):
        """
        Step 1: Normalize raw intensity to 0-1 range
        
        Formula:
            I_norm = (I - I_min) / (I_max - I_min)
        
        Args:
            intensity: Raw pixel intensity (0-255)
        
        Returns:
            Normalized intensity (0-1)
        """
        if intensity is None or isinstance(intensity, float) and np.isnan(intensity):
            return 0.0
        
        intensity = float(intensity)
        
        # Clamp to valid range
        intensity = np.clip(intensity, self.reference_intensity_min, self.reference_intensity_max)
        
        # Normalize
        i_norm = (intensity - self.reference_intensity_min) / (
            self.reference_intensity_max - self.reference_intensity_min + 1e-8
        )
        
        return float(i_norm)
    
    def apply_log_linear_scaling(self, normalized_intensity, epsilon=1e-6):
        """
        Step 2: Apply log-linear scaling for better sensitivity
        
        Formula:
            C_raw = log(I_norm + ε) / log(I_max)
        
        This creates a non-linear mapping that is more sensitive to small intensity changes
        
        Args:
            normalized_intensity: Normalized intensity (0-1)
            epsilon: Small value to avoid log(0)
        
        Returns:
            Log-linear scaled concentration (0-1)
        """
        normalized_intensity = float(normalized_intensity)
        
        # Apply log scaling
        if normalized_intensity < 0.001:
            return 0.0
        
        log_scaled = np.log(normalized_intensity + epsilon) / np.log(self.reference_intensity_max + epsilon)
        
        # Clip to valid range
        log_scaled = np.clip(log_scaled, 0.0, 1.0)
        
        return float(log_scaled)
    
    def calibrate_against_reference(self, log_scaled_concentration, plastic_type='PE'):
        """
        Step 3: Calibrate against reference intensities for known plastic types
        
        Formula:
            C_calibrated = (C_raw * calibration_factor) / reference_intensity[plastic_type]
        
        Args:
            log_scaled_concentration: Log-linear scaled concentration (0-1)
            plastic_type: Type of plastic ('PE', 'PP', 'PET', 'PS', 'WATER')
        
        Returns:
            Calibrated concentration (0-1)
        """
        if plastic_type == 'WATER':
            ref_intensity = self.calibration_data['water_reference_intensity']
        elif plastic_type == 'PE':
            ref_intensity = self.calibration_data['pe_reference_intensity']
        elif plastic_type == 'PP':
            ref_intensity = self.calibration_data['pp_reference_intensity']
        elif plastic_type == 'PET':
            ref_intensity = self.calibration_data['pet_reference_intensity']
        elif plastic_type == 'PS':
            ref_intensity = self.calibration_data['ps_reference_intensity']
        else:
            ref_intensity = np.mean([v for k, v in self.calibration_data.items() 
                                   if k.endswith('_reference_intensity')])
        
        # Normalize reference to 0-255 scale
        ref_normalized = self.normalize_intensity(ref_intensity)
        
        # Calibrate
        calibrated = (log_scaled_concentration * self.calibration_factor) / (ref_normalized + 1e-8)
        
        # Clip to 0-1
        calibrated = np.clip(calibrated, 0.0, 1.0)
        
        return float(calibrated)
    
    def calculate_concentration_percentage(self, spectrum, plastic_type='PE', mean_intensity=None):
        """
        Complete concentration calculation pipeline
        
        Input Flow:
            Raw spectrum (853D) 
                → Extract intensity features
                → Normalize to 0-1
                → Apply log-linear scaling
                → Calibrate against reference
                → Convert to percentage (0-100%)
                → Scale by sample volume
        
        Args:
            spectrum: 853D spectral vector
            plastic_type: Detected plastic type
            mean_intensity: Optional pre-calculated mean intensity
        
        Returns:
            dict with:
                - concentration_percent: Final % concentration in sample
                - concentration_mg_per_ml: Estimated mg/mL concentration
                - raw_concentration: Before volume scaling
                - normalized_intensity: Step 1 output
                - log_scaled: Step 2 output
                - calibrated: Step 3 output
        """
        spectrum = np.array(spectrum)
        
        # Calculate mean intensity if not provided
        if mean_intensity is None:
            mean_intensity = np.mean(spectrum)
        
        # STEP 1: Normalize
        normalized = self.normalize_intensity(mean_intensity)
        
        # STEP 2: Log-linear scaling
        log_scaled = self.apply_log_linear_scaling(normalized)
        
        # STEP 3: Calibrate
        calibrated = self.calibrate_against_reference(log_scaled, plastic_type)
        
        # STEP 4: Convert to percentage
        concentration_percent = calibrated * 100.0
        
        # STEP 5: Estimate mg/mL (assuming 1% = 10 mg/mL for microplastics)
        concentration_mg_per_ml = (concentration_percent / 100.0) * 10.0
        
        return {
            'concentration_percent': float(concentration_percent),
            'concentration_mg_per_ml': float(concentration_mg_per_ml),
            'concentration_in_sample_ml': float(concentration_percent),  # % in total sample
            'raw_concentration': float(log_scaled),
            'normalized_intensity': float(normalized),
            'log_scaled': float(log_scaled),
            'calibrated': float(calibrated),
            'plastic_type': plastic_type,
            'sample_volume_ml': self.sample_volume_ml,
            'calculation_steps': {
                'step_1_normalize': f"(I={mean_intensity:.2f} - {self.reference_intensity_min}) / ({self.reference_intensity_max} - {self.reference_intensity_min}) = {normalized:.4f}",
                'step_2_log_linear': f"log({normalized:.4f}) / log({self.reference_intensity_max}) = {log_scaled:.4f}",
                'step_3_calibrate': f"({log_scaled:.4f} * {self.calibration_factor}) / {self.normalize_intensity(self.calibration_data[f'{plastic_type.lower()}_reference_intensity']):.4f} = {calibrated:.4f}",
                'step_4_percentage': f"{calibrated:.4f} * 100 = {concentration_percent:.2f}%",
                'step_5_mg_per_ml': f"({concentration_percent:.2f} / 100) * 10 = {concentration_mg_per_ml:.4f} mg/mL"
            }
        }


class ConfidenceCalculator:
    """
    Calculates model confidence scores using ensemble voting
    
    Confidence Breakdown:
    1. Individual Model Confidence: Each model (LightGBM, Conformer, Deep SVDD) produces 0-1 score
    2. Weighted Ensemble: Average with weights (LGB:0.4, Conformer:0.3, SVDD:0.3)
    3. Smoothing: Apply rolling window average to reduce noise
    4. Final Score: Scale to 0-100 (%)
    
    Ensemble Voting Strategy:
    - LightGBM (40%): Gradient boosting, good for structured features
    - Conformer (30%): Transformer-based, captures temporal patterns
    - Deep SVDD (30%): Anomaly detection, identifies out-of-distribution samples
    
    Min Agreement: 50% of models must agree (2 out of 3) for high confidence
    """
    
    def __init__(self, config_path='microplastics_config.json', smoothing_window=5):
        """Initialize confidence calculator"""
        self.config_path = Path(config_path)
        self.smoothing_window = smoothing_window
        self.confidence_history = deque(maxlen=smoothing_window)
        self.load_configuration()
        
        logger.info("✅ ConfidenceCalculator initialized")
    
    def load_configuration(self):
        """Load configuration"""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            
            conf_config = config['confidence_calculation']
            self.method = conf_config['method']
            self.voting_weights = conf_config['voting_weights']
            self.smoothing_enabled = conf_config['smoothing_enabled']
            self.min_ensemble_agreement = conf_config['min_ensemble_agreement']
            
            logger.info(f"📋 Confidence config loaded: {self.method}")
        
        except FileNotFoundError:
            logger.warning("⚠️ Config not found, using defaults")
            self._set_defaults()
    
    def _set_defaults(self):
        """Set defaults"""
        self.method = 'ensemble_voting'
        self.voting_weights = {
            'detection_lgb': 0.4,
            'conformer_autoencoder': 0.3,
            'deep_svdd': 0.3
        }
        self.smoothing_enabled = True
        self.min_ensemble_agreement = 0.5
    
    def calculate_ensemble_confidence(self, model_scores):
        """
        Step 1: Calculate weighted ensemble confidence
        
        Formula:
            C_ensemble = Σ(model_score_i * weight_i)
        
        Args:
            model_scores: dict with model names as keys, scores (0-1) as values
                {
                    'detection_lgb': 0.85,
                    'conformer_autoencoder': 0.78,
                    'deep_svdd': 0.82
                }
        
        Returns:
            Weighted ensemble score (0-1)
        """
        ensemble_score = 0.0
        total_weight = 0.0
        agreement_count = 0
        
        for model_name, score in model_scores.items():
            weight = self.voting_weights.get(model_name, 0.33)
            ensemble_score += score * weight
            total_weight += weight
            
            # Count agreement (score > 0.5)
            if score > 0.5:
                agreement_count += 1
        
        # Normalize by total weight
        if total_weight > 0:
            ensemble_score /= total_weight
        
        # Ensure 0-1 range
        ensemble_score = np.clip(ensemble_score, 0.0, 1.0)
        
        return float(ensemble_score), agreement_count
    
    def apply_smoothing(self, confidence_score):
        """
        Step 2: Apply rolling window smoothing to reduce noise
        
        Formula:
            C_smoothed = mean(confidence_history[last_n_frames])
        
        Args:
            confidence_score: Raw ensemble confidence (0-1)
        
        Returns:
            Smoothed confidence (0-1)
        """
        self.confidence_history.append(confidence_score)
        
        if len(self.confidence_history) > 0:
            smoothed = np.mean(list(self.confidence_history))
        else:
            smoothed = confidence_score
        
        return float(np.clip(smoothed, 0.0, 1.0))
    
    def check_minimum_agreement(self, agreement_count, total_models=3):
        """
        Step 3: Check if minimum ensemble agreement threshold is met
        
        Formula:
            agreement_ratio = agreement_count / total_models
            is_confident = agreement_ratio >= min_ensemble_agreement
        
        Args:
            agreement_count: Number of models with score > 0.5
            total_models: Total number of models
        
        Returns:
            tuple: (is_confident: bool, agreement_ratio: float)
        """
        agreement_ratio = agreement_count / total_models
        is_confident = agreement_ratio >= self.min_ensemble_agreement
        
        return is_confident, agreement_ratio
    
    def calculate_final_confidence(self, model_scores, apply_smoothing=True):
        """
        Complete confidence calculation pipeline
        
        Input Flow:
            Model scores (3 models)
                → Weighted ensemble average
                → Check minimum agreement
                → Apply smoothing filter
                → Scale to 0-100 (%)
                → Return with metadata
        
        Args:
            model_scores: dict of model scores
                {
                    'detection_lgb': 0.85,
                    'conformer_autoencoder': 0.78,
                    'deep_svdd': 0.82
                }
            apply_smoothing: Whether to apply rolling average
        
        Returns:
            dict with:
                - confidence_percent: Final score 0-100 (%)
                - raw_ensemble: Before smoothing
                - smoothed: After smoothing
                - agreement_ratio: How many models agree
                - is_confident: Whether meets min threshold
                - model_scores: Individual model scores
        """
        # STEP 1: Calculate ensemble score
        ensemble_score, agreement_count = self.calculate_ensemble_confidence(model_scores)
        
        # STEP 2: Check agreement
        is_confident, agreement_ratio = self.check_minimum_agreement(agreement_count)
        
        # STEP 3: Apply smoothing
        if apply_smoothing and self.smoothing_enabled:
            smoothed_score = self.apply_smoothing(ensemble_score)
        else:
            smoothed_score = ensemble_score
        
        # STEP 4: Convert to percentage
        confidence_percent = smoothed_score * 100.0
        
        return {
            'confidence_percent': float(confidence_percent),
            'raw_ensemble': float(ensemble_score),
            'smoothed': float(smoothed_score),
            'agreement_count': int(agreement_count),
            'agreement_ratio': float(agreement_ratio),
            'is_confident': bool(is_confident),
            'min_agreement_threshold': self.min_ensemble_agreement,
            'model_scores': model_scores,
            'calculation_steps': {
                'step_1_ensemble': f"({model_scores.get('detection_lgb', 0):.3f}*0.4 + {model_scores.get('conformer_autoencoder', 0):.3f}*0.3 + {model_scores.get('deep_svdd', 0):.3f}*0.3) = {ensemble_score:.4f}",
                'step_2_agreement': f"{agreement_count}/3 models agree ({agreement_ratio:.2%}) >= {self.min_ensemble_agreement:.2%} threshold",
                'step_3_smoothing': f"smoothed({ensemble_score:.4f}) = {smoothed_score:.4f}",
                'step_4_percentage': f"{smoothed_score:.4f} * 100 = {confidence_percent:.2f}%"
            }
        }


class ConcentrationConfidenceAnalyzer:
    """
    Combined analyzer for both concentration and confidence
    Provides complete analysis with all metadata
    """
    
    def __init__(self, config_path='microplastics_config.json', model_dir='hybrid_models'):
        """Initialize both calculators"""
        self.concentration_calc = ConcentrationCalculator(config_path, model_dir)
        self.confidence_calc = ConfidenceCalculator(config_path)
        
        logger.info("✅ ConcentrationConfidenceAnalyzer initialized")
    
    def analyze_complete(self, spectrum, model_scores, plastic_type='PE', mean_intensity=None):
        """
        Complete analysis combining concentration and confidence
        
        Args:
            spectrum: 853D spectral vector
            model_scores: dict of model confidence scores
            plastic_type: Detected plastic type
            mean_intensity: Optional mean intensity
        
        Returns:
            Complete analysis dict with both concentration and confidence
        """
        # Calculate concentration
        conc_result = self.concentration_calc.calculate_concentration_percentage(
            spectrum, plastic_type, mean_intensity
        )
        
        # Calculate confidence
        conf_result = self.confidence_calc.calculate_final_confidence(model_scores)
        
        # Combine results
        return {
            'timestamp': str(np.datetime64('now')),
            'plastic_type': plastic_type,
            'detection': {
                'type': plastic_type,
                'confidence': conf_result['confidence_percent'],
                'is_confident': conf_result['is_confident'],
                'agreement': f"{conf_result['agreement_count']}/3 models"
            },
            'concentration': {
                'percent': conc_result['concentration_percent'],
                'mg_per_ml': conc_result['concentration_mg_per_ml'],
                'in_sample_ml': conc_result['concentration_in_sample_ml'],
                'sample_volume_ml': conc_result['sample_volume_ml']
            },
            'confidence_details': {
                'final_score': conf_result['confidence_percent'],
                'model_votes': conf_result['model_scores'],
                'agreement_ratio': conf_result['agreement_ratio']
            },
            'calculation_transparency': {
                'concentration_steps': conc_result['calculation_steps'],
                'confidence_steps': conf_result['calculation_steps']
            }
        }
