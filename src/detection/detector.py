"""
Cyber Attack Detector Module

Main detection interface that orchestrates the entire
attack detection pipeline.
"""

import logging
import yaml
import numpy as np
import pandas as pd
from typing import Optional, Dict, List, Tuple, Union
from pathlib import Path

from ..data.loader import DataLoader
from ..data.preprocessor import DataPreprocessor
from ..features.extractor import FeatureExtractor
from ..features.selector import FeatureSelector
from ..models.hybrid_model import HybridDetectionModel
from ..models.bayesian_network import BayesianNetworkModel
from ..models.naive_bayes import NaiveBayesModel

logger = logging.getLogger(__name__)


class CyberAttackDetector:
    """
    Main cyber attack detection class.
    
    Provides a unified interface for:
    - Training the detection model
    - Detecting attacks
    - Getting probability scores
    - Attack type classification
    """
    
    def __init__(self, config: Optional[Dict] = None,
                 config_path: Optional[str] = None):
        """
        Initialize the detector.
        
        Args:
            config: Configuration dictionary
            config_path: Path to YAML configuration file
        """
        # Load config from file if provided
        if config_path:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = config or {}
        
        # Initialize components
        self.loader = DataLoader(self.config.get('dataset', {}))
        self.preprocessor = DataPreprocessor(self.config.get('preprocessing', {}))
        self.extractor = FeatureExtractor(self.config.get('features', {}))
        self.selector = FeatureSelector(self.config.get('features', {}))
        
        # Initialize model based on config
        model_type = self.config.get('model', {}).get('type', 'hybrid')
        model_config = self.config.get('model', {})
        
        if model_type == 'hybrid':
            self.model = HybridDetectionModel(model_config.get('hybrid', {}))
        elif model_type == 'bayesian_network':
            self.model = BayesianNetworkModel(model_config.get('bayesian_network', {}))
        elif model_type == 'naive_bayes':
            self.model = NaiveBayesModel(model_config.get('naive_bayes', {}))
        else:
            self.model = HybridDetectionModel(model_config.get('hybrid', {}))
        
        self.model_type = model_type
        self.feature_names = None
        self.fitted = False
        
        # Detection threshold
        self.threshold = self.config.get('detection', {}).get('threshold', 0.5)
        
    def train(self, train_df: Optional[pd.DataFrame] = None,
              X: Optional[np.ndarray] = None,
              y: Optional[np.ndarray] = None,
              data_path: Optional[str] = None) -> Dict:
        """
        Train the detection model.
        
        Can accept data in multiple formats:
        - DataFrame with labels
        - Separate X and y arrays
        - Path to data file
        
        Args:
            train_df: Training DataFrame
            X: Feature matrix
            y: Target vector
            data_path: Path to training data file
            
        Returns:
            Dictionary with training info
        """
        logger.info("Starting detector training...")
        
        # Load data if path provided
        if data_path:
            loader = DataLoader()
            train_df = loader.load_csv(data_path)
            train_df = loader.add_attack_category(train_df)
            train_df = loader.create_binary_labels(train_df)
        
        # Preprocess if DataFrame provided
        if train_df is not None:
            X, y = self.preprocessor.fit_transform(train_df)
            self.feature_names = self.preprocessor.get_feature_names()
        elif X is None or y is None:
            raise ValueError("Must provide either train_df, (X, y), or data_path")
        
        logger.info(f"Training on {X.shape[0]} samples with {X.shape[1]} features")
        
        # Train the model
        self.model.fit(X, y, self.feature_names)
        self.fitted = True
        
        training_info = {
            'n_samples': X.shape[0],
            'n_features': X.shape[1],
            'feature_names': self.feature_names,
            'model_type': self.model_type,
            'class_distribution': {
                'normal': int(np.sum(y == 0)),
                'attack': int(np.sum(y == 1))
            }
        }
        
        logger.info("Training complete!")
        return training_info
    
    def detect(self, X: Union[np.ndarray, pd.DataFrame]) -> np.ndarray:
        """
        Detect attacks in input data.
        
        Args:
            X: Feature matrix or DataFrame
            
        Returns:
            Array of predictions (0=Normal, 1=Attack)
        """
        if not self.fitted:
            raise ValueError("Detector must be trained before detection")
        
        # Preprocess if DataFrame
        if isinstance(X, pd.DataFrame):
            X, _ = self.preprocessor.transform(X)
        
        return self.model.predict(X)
    
    def get_attack_probability(self, X: Union[np.ndarray, pd.DataFrame]) -> np.ndarray:
        """
        Get probability of attack for each sample.
        
        Args:
            X: Feature matrix or DataFrame
            
        Returns:
            Array of attack probabilities
        """
        if not self.fitted:
            raise ValueError("Detector must be trained before detection")
        
        if isinstance(X, pd.DataFrame):
            X, _ = self.preprocessor.transform(X)
        
        return self.model.predict_proba(X)
    
    def classify_attack_type(self, X: Union[np.ndarray, pd.DataFrame]) -> List[str]:
        """
        Classify the type of attack.
        
        Args:
            X: Feature matrix or DataFrame
            
        Returns:
            List of attack type labels
        """
        if not self.fitted:
            raise ValueError("Detector must be trained before detection")
        
        if isinstance(X, pd.DataFrame):
            X, _ = self.preprocessor.transform(X)
        
        if hasattr(self.model, 'classify_attack_type'):
            return self.model.classify_attack_type(X)
        else:
            # Fallback to binary classification
            predictions = self.model.predict(X)
            return ['Normal' if p == 0 else 'Attack' for p in predictions]
    
    def get_detection_report(self, X: Union[np.ndarray, pd.DataFrame]) -> Dict:
        """
        Get comprehensive detection report.
        
        Args:
            X: Feature matrix or DataFrame
            
        Returns:
            Dictionary with detection results and details
        """
        if isinstance(X, pd.DataFrame):
            X_transformed, _ = self.preprocessor.transform(X)
        else:
            X_transformed = X
        
        predictions = self.detect(X_transformed)
        probabilities = self.get_attack_probability(X_transformed)
        
        report = {
            'total_samples': len(X_transformed),
            'normal_count': int(np.sum(predictions == 0)),
            'attack_count': int(np.sum(predictions == 1)),
            'attack_rate': float(np.mean(predictions)),
            'predictions': predictions.tolist(),
            'probabilities': probabilities.tolist(),
            'high_confidence_attacks': int(np.sum(probabilities > 0.8)),
            'medium_confidence_attacks': int(np.sum((probabilities > 0.5) & (probabilities <= 0.8))),
        }
        
        # Add confidence if available
        if hasattr(self.model, 'get_confidence'):
            report['confidence_scores'] = self.model.get_confidence(X_transformed).tolist()
        
        # Add anomaly info if available
        if hasattr(self.model, 'detect_anomalies'):
            anomalies = self.model.detect_anomalies(X_transformed)
            report['anomaly_count'] = int(np.sum(anomalies))
            report['is_anomaly'] = anomalies.tolist()
        
        return report
    
    def evaluate(self, X: Union[np.ndarray, pd.DataFrame],
                 y: np.ndarray) -> Dict:
        """
        Evaluate the detector on labeled test data.
        
        Args:
            X: Feature matrix or DataFrame
            y: True labels
            
        Returns:
            Dictionary with evaluation metrics
        """
        from sklearn.metrics import (
            accuracy_score, precision_score, recall_score, 
            f1_score, confusion_matrix, classification_report
        )
        
        if isinstance(X, pd.DataFrame):
            X, _ = self.preprocessor.transform(X)
        
        predictions = self.detect(X)
        probabilities = self.get_attack_probability(X)
        
        metrics = {
            'accuracy': float(accuracy_score(y, predictions)),
            'precision': float(precision_score(y, predictions, zero_division=0)),
            'recall': float(recall_score(y, predictions, zero_division=0)),
            'f1_score': float(f1_score(y, predictions, zero_division=0)),
            'confusion_matrix': confusion_matrix(y, predictions).tolist(),
            'classification_report': classification_report(y, predictions, output_dict=True)
        }
        
        # Add ROC-AUC if we have probability predictions
        try:
            from sklearn.metrics import roc_auc_score
            metrics['roc_auc'] = float(roc_auc_score(y, probabilities))
        except:
            metrics['roc_auc'] = None
        
        return metrics
    
    def save(self, path: str) -> None:
        """Save the detector to disk."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save model
        model_path = path.parent / f"{path.stem}_model.pkl"
        self.model.save(str(model_path))
        
        # Save preprocessor and config
        import pickle
        save_data = {
            'config': self.config,
            'model_type': self.model_type,
            'feature_names': self.feature_names,
            'threshold': self.threshold,
            'fitted': self.fitted,
            'preprocessor': self.preprocessor,
            'model_path': str(model_path)
        }
        
        with open(path, 'wb') as f:
            pickle.dump(save_data, f)
        
        logger.info(f"Detector saved to {path}")
    
    def load(self, path: str) -> 'CyberAttackDetector':
        """Load the detector from disk."""
        import pickle
        
        with open(path, 'rb') as f:
            save_data = pickle.load(f)
        
        self.config = save_data['config']
        self.model_type = save_data['model_type']
        self.feature_names = save_data['feature_names']
        self.threshold = save_data['threshold']
        self.fitted = save_data['fitted']
        self.preprocessor = save_data['preprocessor']
        
        # Load model
        self.model.load(save_data['model_path'])
        
        logger.info(f"Detector loaded from {path}")
        return self
    
    def get_summary(self) -> Dict:
        """Get detector summary."""
        return {
            'fitted': self.fitted,
            'model_type': self.model_type,
            'threshold': self.threshold,
            'n_features': len(self.feature_names) if self.feature_names else 0,
            'model_summary': self.model.get_model_summary() if self.fitted else None
        }


def create_detector(config_path: str = 'config/config.yaml') -> CyberAttackDetector:
    """
    Factory function to create a detector from config file.
    
    Args:
        config_path: Path to configuration YAML file
        
    Returns:
        Configured CyberAttackDetector instance
    """
    return CyberAttackDetector(config_path=config_path)


if __name__ == "__main__":
    # Test the detector
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    np.random.seed(42)
    n_samples = 500
    n_features = 10
    
    X = np.random.randn(n_samples, n_features)
    y = ((X[:, 0] + X[:, 1] > 0) | (X[:, 2] < -0.5)).astype(int)
    
    # Split data
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)
    
    # Test detector
    detector = CyberAttackDetector({'model': {'type': 'hybrid'}})
    detector.train(X=X_train, y=y_train)
    
    print("\nDetector Summary:")
    print(detector.get_summary())
    
    # Test detection
    print("\nDetection Report:")
    print(detector.get_detection_report(X_test[:5]))
    
    # Evaluate
    print("\nEvaluation Metrics:")
    metrics = detector.evaluate(X_test, y_test)
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"F1-Score: {metrics['f1_score']:.4f}")
