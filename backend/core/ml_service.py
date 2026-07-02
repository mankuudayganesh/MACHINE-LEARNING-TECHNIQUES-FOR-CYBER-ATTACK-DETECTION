"""
ML Service - Load and run predictions
======================================
"""

import logging
import sys
import numpy as np
import pandas as pd
from pathlib import Path
from django.conf import settings
import joblib

# Add project root to path so src module can be imported
project_root = Path(__file__).resolve().parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

logger = logging.getLogger(__name__)


def _normalize_col(name: str) -> str:
    try:
        return (
            str(name)
            .replace('\ufeff', '')
            .strip()
            .lower()
            .replace(' ', '_')
            .replace('-', '_')
        )
    except Exception:
        return str(name)


class MLService:
    """Service to load ML model and run predictions."""
    
    _instance = None
    _model = None
    _is_loaded = False
    _feature_names = None
    _categorical_cols = None
    _numeric_cols = None
    _threshold = 0.5
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def load_model(self):
        """Load the trained ML model."""
        if self._is_loaded:
            return True
        
        model_path = settings.ML_MODEL_PATH
        
        if not model_path.exists():
            logger.warning(f"Model not found at {model_path}")
            return False
        
        try:
            artifact = joblib.load(model_path)
            if isinstance(artifact, dict) and 'model' in artifact:
                self._model = artifact['model']
                self._feature_names = artifact.get('feature_names')
                self._categorical_cols = artifact.get('categorical_cols', [])
                self._numeric_cols = artifact.get('numeric_cols', [])
                self._threshold = artifact.get('threshold', 0.5)
            else:
                self._model = artifact
            
            self._is_loaded = True
            logger.info(f"Model loaded successfully from {model_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}", exc_info=True)
            return False
    
    def predict(self, df: pd.DataFrame) -> dict:
        """
        Run predictions on the dataframe.
        
        Returns dict with:
        - total_records: int
        - attack_count: int
        - normal_count: int
        - predictions: list of prediction labels
        """
        if not self._is_loaded:
            if not self.load_model():
                raise RuntimeError("ML model not loaded")
        
        try:
            if not isinstance(df, pd.DataFrame):
                df = pd.DataFrame(df)
            input_df = df.copy()

            # Normalize incoming column names
            input_df.columns = [_normalize_col(c) for c in input_df.columns]

            # Drop label column if present in uploads
            if 'label' in input_df.columns:
                input_df = input_df.drop(columns=['label'])
            if 'class' in input_df.columns:
                input_df = input_df.drop(columns=['class'])

            # Align columns to training schema
            if self._feature_names:
                for col in self._feature_names:
                    if col not in input_df.columns:
                        input_df[col] = np.nan
                input_df = input_df[self._feature_names]
            
            # Fill missing values similarly to training
            if self._categorical_cols:
                for col in self._categorical_cols:
                    if col in input_df.columns:
                        input_df[col] = input_df[col].fillna('missing').astype(str)
            if self._numeric_cols:
                for col in self._numeric_cols:
                    if col in input_df.columns:
                        input_df[col] = pd.to_numeric(input_df[col], errors='coerce').fillna(0)

            # Probability-based thresholding when available
            if hasattr(self._model, 'predict_proba'):
                proba = self._model.predict_proba(input_df)[:, 1]
                predictions = (proba >= self._threshold).astype(int)
            elif hasattr(self._model, 'decision_function'):
                scores = self._model.decision_function(input_df)
                scores = (scores - scores.min()) / (scores.max() - scores.min() + 1e-9)
                predictions = (scores >= self._threshold).astype(int)
                proba = scores
            else:
                predictions = self._model.predict(input_df)
                proba = None
            
            # Build results from predictions
            results = []
            attack_count = 0
            normal_count = 0
            
            for pred in predictions:
                # Handle both binary (0/1) and string predictions
                is_attack = pred == 1 or (isinstance(pred, str) and pred.lower() != 'normal')
                
                if is_attack:
                    attack_count += 1
                    results.append('attack')
                else:
                    normal_count += 1
                    results.append('normal')
            
            result = {
                'total_records': len(predictions),
                'attack_count': attack_count,
                'normal_count': normal_count,
                'predictions': results
            }
            # Include probabilities if available
            if proba is not None:
                try:
                    result['confidence'] = [float(f"{p:.4f}") for p in proba]
                except Exception:
                    pass
            return result
        
        except Exception as e:
            logger.error(f"Prediction error: {e}", exc_info=True)
            raise


# Global instance
ml_service = MLService()
