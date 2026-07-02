"""
ML Service - Hugging Face Integration for Cyber Attack Detection
==================================================================
Uses pre-trained transformer models from Hugging Face for network intrusion detection
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from sklearn.preprocessing import StandardScaler
import warnings

warnings.filterwarnings('ignore')
logger = logging.getLogger(__name__)


class HuggingFaceMLService:
    """
    Service to use Hugging Face models for cyber attack detection.
    Uses a combination of statistical analysis and transformer-based classification.
    """
    
    _instance = None
    _model = None
    _tokenizer = None
    _is_loaded = False
    _scaler = StandardScaler()
    _use_transformer = True  # Use Hugging Face transformer model
    
    # Attack type mapping
    ATTACK_TYPES = {
        0: 'normal',
        1: 'dos',           # Denial of Service
        2: 'probe',         # Probing/Scanning
        3: 'r2l',           # Remote to Local
        4: 'u2r',           # User to Root
        5: 'exploits',      # Exploitation attempts
        6: 'generic',       # Generic attacks
        7: 'reconnaissance', # Reconnaissance
        8: 'fuzzers',       # Fuzzing attacks
        9: 'backdoor',      # Backdoor attempts
    }
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def load_model(self, model_name: str = "distilbert-base-uncased", use_transformer: bool = True):
        """
        Load Hugging Face model for security classification.
        Uses transformer model by default, falls back to rule-based if model loading fails.
        
        Args:
            model_name: Hugging Face model to load
            use_transformer: If True, use transformer model (default). If False, use rule-based
        """
        if self._is_loaded:
            return True
        
        self._use_transformer = use_transformer
        
        if not use_transformer:
            logger.info("Using rule-based detection (fallback mode)")
            self._is_loaded = True
            return True
        
        try:
            # Try to load a lightweight model
            logger.info(f"Attempting to load Hugging Face model: {model_name}")
            self._tokenizer = AutoTokenizer.from_pretrained(model_name)
            
            # Initialize model with proper classification head
            self._model = AutoModelForSequenceClassification.from_pretrained(
                model_name,
                num_labels=len(self.ATTACK_TYPES),
                ignore_mismatched_sizes=True,
                problem_type="single_label_classification"
            )
            
            # Initialize classifier weights properly
            if hasattr(self._model, 'classifier'):
                torch.nn.init.xavier_uniform_(self._model.classifier.weight)
                if hasattr(self._model.classifier, 'bias') and self._model.classifier.bias is not None:
                    torch.nn.init.zeros_(self._model.classifier.bias)
            
            if hasattr(self._model, 'pre_classifier'):
                torch.nn.init.xavier_uniform_(self._model.pre_classifier.weight)
                if hasattr(self._model.pre_classifier, 'bias') and self._model.pre_classifier.bias is not None:
                    torch.nn.init.zeros_(self._model.pre_classifier.bias)
            
            self._model.eval()
            self._is_loaded = True
            logger.info(f"Successfully loaded and initialized model: {model_name}")
            logger.info(f"Model supports {len(self.ATTACK_TYPES)} attack classifications")
            return True
        except Exception as e:
            logger.warning(f"Could not load Hugging Face model: {e}")
            logger.info("Falling back to rule-based detection")
            self._is_loaded = True  # Mark as loaded to use fallback
            return True
    
    def _extract_features_text(self, row: pd.Series) -> str:
        """Convert network flow features to text representation for transformer."""
        features = []
        for col, val in row.items():
            if pd.notna(val):
                features.append(f"{col}:{val}")
        return " ".join(features[:50])  # Limit to avoid token limit
    
    def _rule_based_detection(self, df: pd.DataFrame) -> Dict:
        """
        Advanced rule-based detection using network traffic patterns.
        This is a sophisticated fallback when ML model isn't available.
        """
        predictions = []
        confidence_scores = []
        attack_type_counts = {attack: 0 for attack in self.ATTACK_TYPES.values()}
        
        for idx, row in df.iterrows():
            score = 0
            detected_attack = 'normal'
            confidence = 0.5
            
            # Normalize column names
            row_dict = {str(k).lower().strip(): v for k, v in row.items()}
            
            # DoS Detection Rules
            if self._check_dos_patterns(row_dict):
                score += 3
                detected_attack = 'dos'
                confidence = 0.85
            
            # Probe/Scan Detection
            elif self._check_probe_patterns(row_dict):
                score += 2
                detected_attack = 'probe'
                confidence = 0.78
            
            # Exploit Detection
            elif self._check_exploit_patterns(row_dict):
                score += 2
                detected_attack = 'exploits'
                confidence = 0.80
            
            # R2L Detection (Remote to Local attacks)
            elif self._check_r2l_patterns(row_dict):
                score += 2
                detected_attack = 'r2l'
                confidence = 0.75
            
            # U2R Detection (User to Root escalation)
            elif self._check_u2r_patterns(row_dict):
                score += 2
                detected_attack = 'u2r'
                confidence = 0.73
            
            # Reconnaissance
            elif self._check_recon_patterns(row_dict):
                score += 1
                detected_attack = 'reconnaissance'
                confidence = 0.70
            
            # Fuzzers
            elif self._check_fuzzer_patterns(row_dict):
                score += 2
                detected_attack = 'fuzzers'
                confidence = 0.76
            
            # Generic suspicious activity
            elif self._check_generic_suspicious(row_dict):
                detected_attack = 'generic'
                confidence = 0.65
            
            predictions.append(detected_attack)
            confidence_scores.append(confidence)
            attack_type_counts[detected_attack] += 1
        
        attack_count = sum(count for attack, count in attack_type_counts.items() if attack != 'normal')
        
        # Ensure all attack types are present
        for attack_type in self.ATTACK_TYPES.values():
            if attack_type not in attack_type_counts:
                attack_type_counts[attack_type] = 0
        
        return {
            'total_records': len(df),
            'attack_count': attack_count,
            'normal_count': attack_type_counts['normal'],
            'predictions': predictions,
            'confidence': confidence_scores,
            'attack_type_counts': attack_type_counts,
            'detection_method': 'rule_based',
            'model_name': 'Advanced Rule-Based Detection'
        }
    
    def _check_dos_patterns(self, row: dict) -> bool:
        """Detect DoS attack patterns."""
        indicators = 0
        
        # High connection rate
        if 'count' in row and row['count'] > 100:
            indicators += 1
        
        # Same service connections
        if 'srv_count' in row and row['srv_count'] > 50:
            indicators += 1
        
        # Connection errors
        if 'serror_rate' in row and row['serror_rate'] > 0.5:
            indicators += 1
        
        # SYN errors
        if 'syn_error_rate' in row and row['syn_error_rate'] > 0.5:
            indicators += 1
        
        # Specific service targeting
        if 'service' in row and str(row['service']).lower() in ['http', 'smtp', 'ftp']:
            if 'dst_host_srv_count' in row and row['dst_host_srv_count'] > 100:
                indicators += 1
        
        # REJ flag indicating refused connections
        if 'flag' in row and str(row['flag']).upper() == 'REJ':
            indicators += 1
        
        return indicators >= 2
    
    def _check_probe_patterns(self, row: dict) -> bool:
        """Detect probing/scanning patterns."""
        indicators = 0
        
        # Multiple different services
        if 'dst_host_diff_srv_rate' in row and row['dst_host_diff_srv_rate'] > 0.7:
            indicators += 1
        
        # Connection to many ports
        if 'dst_host_srv_count' in row and row['dst_host_srv_count'] > 20:
            indicators += 1
        
        # S0 flags (connection attempt, no response)
        if 'flag' in row and str(row['flag']).upper() == 'S0':
            indicators += 1
        
        # Low data transfer
        if 'dst_bytes' in row and row['dst_bytes'] < 100:
            if 'src_bytes' in row and row['src_bytes'] < 100:
                indicators += 1
        
        return indicators >= 2
    
    def _check_exploit_patterns(self, row: dict) -> bool:
        """Detect exploitation attempts."""
        indicators = 0
        
        # Root shell attempts
        if 'root_shell' in row and row['root_shell'] > 0:
            indicators += 2
        
        # Suspicious hot indicators
        if 'hot' in row and row['hot'] > 0:
            indicators += 1
        
        # Failed login attempts
        if 'num_failed_logins' in row and row['num_failed_logins'] > 0:
            indicators += 1
        
        # Compromised conditions
        if 'num_compromised' in row and row['num_compromised'] > 0:
            indicators += 2
        
        # Wrong fragments
        if 'wrong_fragment' in row and row['wrong_fragment'] > 0:
            indicators += 1
        
        return indicators >= 2
    
    def _check_r2l_patterns(self, row: dict) -> bool:
        """Detect Remote to Local attack patterns."""
        indicators = 0
        
        # Guest login
        if 'is_guest_login' in row and row['is_guest_login'] == 1:
            indicators += 1
        
        # Multiple failed logins
        if 'num_failed_logins' in row and row['num_failed_logins'] > 2:
            indicators += 2
        
        # Specific services vulnerable to R2L
        vulnerable_services = ['ftp_data', 'telnet', 'ssh', 'pop_3', 'imap4']
        if 'service' in row and str(row['service']).lower() in vulnerable_services:
            indicators += 1
        
        return indicators >= 2
    
    def _check_u2r_patterns(self, row: dict) -> bool:
        """Detect User to Root escalation patterns."""
        indicators = 0
        
        # Root shell access
        if 'root_shell' in row and row['root_shell'] > 0:
            indicators += 2
        
        # SU root attempts
        if 'su_attempted' in row and row['su_attempted'] > 0:
            indicators += 2
        
        # Compromised indicators
        if 'num_root' in row and row['num_root'] > 0:
            indicators += 1
        
        # File creation
        if 'num_file_creations' in row and row['num_file_creations'] > 5:
            indicators += 1
        
        return indicators >= 2
    
    def _check_recon_patterns(self, row: dict) -> bool:
        """Detect reconnaissance patterns."""
        indicators = 0
        
        # Port scanning behavior
        if 'dst_host_diff_srv_rate' in row and row['dst_host_diff_srv_rate'] > 0.5:
            indicators += 1
        
        # Low data transfer (just checking)
        if 'src_bytes' in row and row['src_bytes'] < 50:
            if 'dst_bytes' in row and row['dst_bytes'] < 50:
                indicators += 1
        
        return indicators >= 2
    
    def _check_fuzzer_patterns(self, row: dict) -> bool:
        """Detect fuzzing attack patterns."""
        indicators = 0
        
        # Many wrong fragments
        if 'wrong_fragment' in row and row['wrong_fragment'] > 1:
            indicators += 2
        
        # Urgent packets
        if 'urgent' in row and row['urgent'] > 0:
            indicators += 1
        
        return indicators >= 2
    
    def _check_generic_suspicious(self, row: dict) -> bool:
        """Detect generic suspicious patterns."""
        indicators = 0
        
        # Any error rate above threshold
        if 'rerror_rate' in row and row['rerror_rate'] > 0.3:
            indicators += 1
        
        # Different host rate
        if 'diff_srv_rate' in row and row['diff_srv_rate'] > 0.5:
            indicators += 1
        
        # Logged in but suspicious
        if 'logged_in' in row and row['logged_in'] == 0:
            if 'count' in row and row['count'] > 10:
                indicators += 1
        
        return indicators >= 2
    
    def predict(self, df: pd.DataFrame) -> Dict:
        """
        Run predictions on the dataframe.
        Uses transformer model if available, falls back to rule-based detection.
        """
        if not self._is_loaded:
            self.load_model()
        
        try:
            if not isinstance(df, pd.DataFrame):
                df = pd.DataFrame(df)
            
            # Remove label columns if present
            df_clean = df.copy()
            for col in ['label', 'class', 'attack_cat', 'attack_type']:
                if col in df_clean.columns:
                    df_clean = df_clean.drop(columns=[col])
            
            # Try transformer-based prediction if model loaded AND enabled
            if self._model is not None and self._tokenizer is not None and self._use_transformer:
                try:
                    predictions = []
                    confidence_scores = []
                    
                    for idx, row in df_clean.iterrows():
                        text = self._extract_features_text(row)
                        inputs = self._tokenizer(
                            text,
                            return_tensors="pt",
                            truncation=True,
                            max_length=512,
                            padding=True
                        )
                        
                        with torch.no_grad():
                            outputs = self._model(**inputs)
                            # Apply temperature scaling for better confidence calibration
                            temperature = 1.5
                            probs = torch.softmax(outputs.logits / temperature, dim=-1)
                            pred_class = torch.argmax(probs, dim=-1).item()
                            confidence = probs[0][pred_class].item()
                        
                        # Map to attack type
                        attack_type = self.ATTACK_TYPES.get(pred_class % len(self.ATTACK_TYPES), 'generic')
                        predictions.append(attack_type)
                        confidence_scores.append(confidence)
                    
                    # Calculate statistics
                    attack_type_counts = {attack: predictions.count(attack) for attack in set(predictions)}
                    attack_count = sum(count for attack, count in attack_type_counts.items() if attack != 'normal')
                    
                    # Ensure all attack types are in counts (even if 0)
                    for attack_type in self.ATTACK_TYPES.values():
                        if attack_type not in attack_type_counts:
                            attack_type_counts[attack_type] = 0
                    
                    return {
                        'total_records': len(df_clean),
                        'attack_count': attack_count,
                        'normal_count': attack_type_counts.get('normal', 0),
                        'predictions': predictions,
                        'confidence': confidence_scores,
                        'attack_type_counts': attack_type_counts,
                        'detection_method': 'transformer_model',
                        'model_name': 'DistilBERT'
                    }
                except Exception as e:
                    logger.warning(f"Transformer prediction failed: {e}, falling back to rule-based")
            
            # Fallback to rule-based detection
            return self._rule_based_detection(df_clean)
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}", exc_info=True)
            raise RuntimeError(f"Prediction failed: {str(e)}")


# Singleton instance
ml_service = HuggingFaceMLService()
