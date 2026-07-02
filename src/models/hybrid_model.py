"""
Hybrid Detection Model Module

Combines Bayesian Network and Naive Bayes approaches for
robust intrusion detection with both signature-based and
anomaly-based capabilities.
"""

import logging
import pickle
import numpy as np
from typing import Optional, Dict, List, Tuple, Union
from pathlib import Path

from .bayesian_network import BayesianNetworkModel
from .naive_bayes import NaiveBayesModel

logger = logging.getLogger(__name__)


class HybridDetectionModel:
    """
    Hybrid intrusion detection model.
    
    Combines:
    - Bayesian Network: For probabilistic modeling and capturing dependencies
    - Naive Bayes: For fast, robust baseline classification
    
    Ensemble methods:
    - Voting: Simple majority/weighted voting
    - Weighted Average: Weighted probability combination
    - Stacking: Meta-learner on base predictions
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the hybrid model.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        
        # Initialize component models
        self.bn_model = BayesianNetworkModel(self.config.get('bayesian_network', {}))
        self.nb_model = NaiveBayesModel(self.config.get('naive_bayes', {}))
        
        # Ensemble configuration
        self.ensemble_method = self.config.get('ensemble_method', 'weighted')
        self.weights = self.config.get('weights', {
            'bayesian_network': 0.6,
            'naive_bayes': 0.4
        })
        
        # Anomaly detection threshold
        self.anomaly_threshold = self.config.get('anomaly_threshold', 2.0)
        
        # Feature statistics for anomaly detection
        self.feature_means = None
        self.feature_stds = None
        
        self.fitted = False
        self.feature_names = None
        
    def fit(self, X: np.ndarray, y: np.ndarray,
            feature_names: Optional[List[str]] = None) -> 'HybridDetectionModel':
        """
        Fit the hybrid model.
        
        Args:
            X: Feature matrix
            y: Target vector
            feature_names: Optional list of feature names
            
        Returns:
            self
        """
        logger.info(f"Training Hybrid Detection Model on {len(X)} samples...")
        
        self.feature_names = feature_names
        
        # Compute feature statistics for anomaly detection
        self.feature_means = np.mean(X, axis=0)
        self.feature_stds = np.std(X, axis=0) + 1e-10  # Avoid division by zero
        
        # Train Naive Bayes (faster, train first)
        logger.info("Training Naive Bayes component...")
        self.nb_model.fit(X, y)
        
        # Train Bayesian Network
        logger.info("Training Bayesian Network component...")
        try:
            self.bn_model.fit(X, y, feature_names)
            self.bn_available = True
        except Exception as e:
            logger.warning(f"Bayesian Network training failed: {e}")
            logger.warning("Falling back to Naive Bayes only")
            self.bn_available = False
        
        self.fitted = True
        logger.info("Hybrid model training complete")
        
        return self
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Predict class labels.
        
        Args:
            X: Feature matrix
            
        Returns:
            Predicted labels (0=normal, 1=attack)
        """
        proba = self.predict_proba(X)
        return (proba >= 0.5).astype(int)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        Predict probability of attack.
        
        Combines predictions from both models using the configured
        ensemble method.
        
        Args:
            X: Feature matrix
            
        Returns:
            Array of attack probabilities
        """
        if not self.fitted:
            raise ValueError("Model must be fitted before prediction")
        
        # Get probabilities from each model
        nb_proba = self.nb_model.get_attack_probability(X)
        
        if self.bn_available:
            try:
                bn_proba = self.bn_model.predict_proba(X, self.feature_names)
            except Exception as e:
                logger.warning(f"Bayesian Network prediction failed: {e}")
                bn_proba = nb_proba  # Fallback
        else:
            bn_proba = nb_proba
        
        # Combine probabilities based on ensemble method
        if self.ensemble_method == 'voting':
            # Hard voting
            nb_votes = (nb_proba >= 0.5).astype(int)
            bn_votes = (bn_proba >= 0.5).astype(int)
            
            w_nb = self.weights.get('naive_bayes', 0.4)
            w_bn = self.weights.get('bayesian_network', 0.6)
            
            combined = (w_nb * nb_votes + w_bn * bn_votes) / (w_nb + w_bn)
            
        elif self.ensemble_method == 'weighted':
            # Weighted average of probabilities
            w_nb = self.weights.get('naive_bayes', 0.4)
            w_bn = self.weights.get('bayesian_network', 0.6)
            
            combined = (w_nb * nb_proba + w_bn * bn_proba) / (w_nb + w_bn)
            
        else:
            # Default: simple average
            combined = (nb_proba + bn_proba) / 2
        
        # Add anomaly-based adjustment
        anomaly_scores = self._compute_anomaly_scores(X)
        
        # Increase attack probability for anomalous samples
        anomaly_adjustment = np.clip(anomaly_scores / 10, 0, 0.2)
        combined = np.clip(combined + anomaly_adjustment, 0, 1)
        
        return combined
    
    def _compute_anomaly_scores(self, X: np.ndarray) -> np.ndarray:
        """
        Compute anomaly scores based on statistical deviation.
        
        Uses z-scores to measure how far each sample is from
        the training distribution.
        
        Args:
            X: Feature matrix
            
        Returns:
            Array of anomaly scores
        """
        if self.feature_means is None or self.feature_stds is None:
            return np.zeros(len(X))
        
        # Compute z-scores
        z_scores = np.abs((X - self.feature_means) / self.feature_stds)
        
        # Aggregate: mean z-score across features
        anomaly_scores = np.mean(z_scores, axis=1)
        
        return anomaly_scores
    
    def detect_anomalies(self, X: np.ndarray, 
                         threshold: Optional[float] = None) -> np.ndarray:
        """
        Detect anomalous samples based on statistical deviation.
        
        This provides a signature-independent detection mechanism
        for novel/zero-day attacks.
        
        Args:
            X: Feature matrix
            threshold: Z-score threshold for anomaly detection
            
        Returns:
            Boolean array (True = anomaly)
        """
        threshold = threshold or self.anomaly_threshold
        anomaly_scores = self._compute_anomaly_scores(X)
        
        return anomaly_scores > threshold
    
    def get_prediction_breakdown(self, X: np.ndarray) -> Dict:
        """
        Get detailed prediction breakdown from each component.
        
        Args:
            X: Feature matrix
            
        Returns:
            Dictionary with predictions from each model
        """
        result = {
            'naive_bayes_proba': self.nb_model.get_attack_probability(X),
            'naive_bayes_pred': self.nb_model.predict(X),
            'anomaly_scores': self._compute_anomaly_scores(X),
            'is_anomaly': self.detect_anomalies(X),
            'combined_proba': self.predict_proba(X),
            'combined_pred': self.predict(X)
        }
        
        if self.bn_available:
            result['bayesian_network_proba'] = self.bn_model.predict_proba(X, self.feature_names)
            result['bayesian_network_pred'] = self.bn_model.predict(X, self.feature_names)
            
        return result
    
    def get_confidence(self, X: np.ndarray) -> np.ndarray:
        """
        Get prediction confidence scores.
        
        Confidence is based on agreement between models and
        distance from decision boundary.
        
        Args:
            X: Feature matrix
            
        Returns:
            Array of confidence scores (0-1)
        """
        proba = self.predict_proba(X)
        
        # Confidence based on distance from 0.5
        base_confidence = np.abs(proba - 0.5) * 2
        
        # Model agreement bonus
        nb_pred = self.nb_model.predict(X)
        hybrid_pred = (proba >= 0.5).astype(int)
        
        agreement = (nb_pred == hybrid_pred).astype(float)
        
        return np.clip(base_confidence * (0.8 + 0.2 * agreement), 0, 1)
    
    def classify_attack_type(self, X: np.ndarray, 
                             attack_categories: Optional[Dict] = None) -> List[str]:
        """
        Classify the type of attack for detected attacks.
        
        This is a simplified version that uses feature patterns
        to suggest attack categories.
        
        Args:
            X: Feature matrix
            attack_categories: Optional mapping of attack types
            
        Returns:
            List of predicted attack categories
        """
        categories = []
        
        predictions = self.predict(X)
        
        for i, (sample, pred) in enumerate(zip(X, predictions)):
            if pred == 0:
                categories.append('Normal')
            else:
                # Simple heuristic-based categorization
                category = self._infer_attack_category(sample)
                categories.append(category)
                
        return categories
    
    def _infer_attack_category(self, sample: np.ndarray) -> str:
        """
        Infer attack category based on feature patterns.
        
        This is a simplified heuristic - in production, you'd use
        a multi-class classifier.
        """
        # This would be enhanced with actual feature indices
        # For now, return generic 'Attack'
        return 'Attack'
    
    def save(self, path: str) -> None:
        """Save the hybrid model to disk."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        save_data = {
            'config': self.config,
            'weights': self.weights,
            'ensemble_method': self.ensemble_method,
            'feature_means': self.feature_means,
            'feature_stds': self.feature_stds,
            'feature_names': self.feature_names,
            'fitted': self.fitted,
            'bn_available': self.bn_available
        }
        
        # Save component models
        nb_path = path.parent / f"{path.stem}_nb.pkl"
        self.nb_model.save(str(nb_path))
        save_data['nb_path'] = str(nb_path)
        
        if self.bn_available:
            bn_path = path.parent / f"{path.stem}_bn.pkl"
            self.bn_model.save(str(bn_path))
            save_data['bn_path'] = str(bn_path)
        
        with open(path, 'wb') as f:
            pickle.dump(save_data, f)
            
        logger.info(f"Hybrid model saved to {path}")
    
    def load(self, path: str) -> 'HybridDetectionModel':
        """Load the hybrid model from disk."""
        with open(path, 'rb') as f:
            save_data = pickle.load(f)
            
        self.config = save_data['config']
        self.weights = save_data['weights']
        self.ensemble_method = save_data['ensemble_method']
        self.feature_means = save_data['feature_means']
        self.feature_stds = save_data['feature_stds']
        self.feature_names = save_data['feature_names']
        self.fitted = save_data['fitted']
        self.bn_available = save_data['bn_available']
        
        # Load component models
        self.nb_model.load(save_data['nb_path'])
        
        if self.bn_available and 'bn_path' in save_data:
            self.bn_model.load(save_data['bn_path'])
        
        logger.info(f"Hybrid model loaded from {path}")
        
        return self
    
    def get_model_summary(self) -> Dict:
        """Get summary information about the model."""
        summary = {
            'fitted': self.fitted,
            'ensemble_method': self.ensemble_method,
            'weights': self.weights,
            'bn_available': self.bn_available if hasattr(self, 'bn_available') else False,
            'naive_bayes': self.nb_model.get_model_summary(),
        }
        
        if hasattr(self, 'bn_available') and self.bn_available:
            summary['bayesian_network'] = self.bn_model.get_model_summary()
            
        return summary


if __name__ == "__main__":
    # Test the hybrid model
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    np.random.seed(42)
    n_samples = 500
    n_features = 10
    
    X = np.random.randn(n_samples, n_features)
    y = ((X[:, 0] + X[:, 1] > 0) | (X[:, 2] < -0.5)).astype(int)
    feature_names = [f'feature_{i}' for i in range(n_features)]
    
    # Test hybrid model
    config = {
        'ensemble_method': 'weighted',
        'weights': {'bayesian_network': 0.6, 'naive_bayes': 0.4}
    }
    model = HybridDetectionModel(config)
    model.fit(X, y, feature_names)
    
    print("\nHybrid Model Summary:")
    print(model.get_model_summary())
    
    # Test predictions
    X_test = np.random.randn(10, n_features)
    breakdown = model.get_prediction_breakdown(X_test)
    
    print(f"\nPredictions: {breakdown['combined_pred']}")
    print(f"Attack Probabilities: {breakdown['combined_proba']}")
    print(f"Confidence: {model.get_confidence(X_test)}")
    print(f"Anomalies: {breakdown['is_anomaly']}")
