"""
ML Service - Multi-class Attack Type Classification
- Loads trained model
- Returns attack type (normal, dos, exploits, etc.) instead of just binary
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
    """Service to load ML model and run multi-class attack type predictions."""
    
    _instance = None
    _model = None
    _is_loaded = False
    _feature_names = None
    _categorical_cols = None
    _numeric_cols = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def load_model(self):
        """Load the trained ML model."""
        if self._is_loaded:
            return True
        
        # Try multi-class model first, fall back to old binary model
        model_path_multiclass = Path(settings.ML_MODEL_PATH).parent / 'hybrid_model_multiclass.pkl'
        model_path_binary = Path(settings.ML_MODEL_PATH)
        
        model_path = model_path_multiclass if model_path_multiclass.exists() else model_path_binary
        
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
            else:
                self._model = artifact
            
            self._is_loaded = True
            logger.info(f"Model loaded successfully from {model_path}")
            logger.info(f"Classes: {self._model.named_steps['classifier'].classes_.tolist() if hasattr(self._model, 'named_steps') else 'unknown'}")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}", exc_info=True)
            return False
    
    def predict(self, df: pd.DataFrame) -> dict:
        """
        Run predictions on the dataframe.
        
        Returns dict with:
        - total_records: int
        - predictions: list of attack type labels (normal, dos, exploits, generic, reconnaissance)
        - confidence: list of confidence scores (probabilities)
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

            # Drop label/class columns if present in uploads
            if 'label' in input_df.columns:
                input_df = input_df.drop(columns=['label'])
            if 'class' in input_df.columns:
                input_df = input_df.drop(columns=['class'])
            if 'attack_cat' in input_df.columns:
                input_df = input_df.drop(columns=['attack_cat'])

            # Align columns to training schema
            if self._feature_names:
                for col in self._feature_names:
                    if col not in input_df.columns:
                        input_df[col] = np.nan
                input_df = input_df[self._feature_names]
            
            # Fill missing values
            if self._categorical_cols:
                for col in self._categorical_cols:
                    if col in input_df.columns:
                        input_df[col] = input_df[col].fillna('missing').astype(str)
            if self._numeric_cols:
                for col in self._numeric_cols:
                    if col in input_df.columns:
                        input_df[col] = pd.to_numeric(input_df[col], errors='coerce').fillna(0)

            # Get predictions and probabilities
            # Handle both Pipeline and direct classifier
            if hasattr(self._model, 'predict'):
                predictions = self._model.predict(input_df)
            else:
                raise RuntimeError("Model has no predict method")
            
            confidence = None
            try:
                # Try to get probabilities from the model
                if hasattr(self._model, 'predict_proba'):
                    proba = self._model.predict_proba(input_df)
                    # Max probability (confidence for the predicted class)
                    confidence = [float(f"{p.max():.4f}") for p in proba]
            except Exception as e:
                logger.warning(f"Could not get probabilities: {e}")
                confidence = None
            
            if confidence is None:
                confidence = [1.0] * len(predictions)
            
            # Convert predictions to strings (attack types)
            results = [str(pred).lower() for pred in predictions]
            
            # Count predictions by type
            from collections import Counter
            pred_counts = Counter(results)
            
            # For compatibility, count attacks vs normal
            attack_count = sum(1 for p in results if p != 'normal')
            normal_count = len(results) - attack_count
            
            result = {
                'total_records': len(predictions),
                'attack_count': attack_count,
                'normal_count': normal_count,
                'predictions': results,
                'confidence': confidence,
                'prediction_distribution': dict(pred_counts),
            }
            
            return result
        
        except Exception as e:
            logger.error(f"Prediction error: {e}", exc_info=True)
            raise


# Global instance
ml_service = MLService()
