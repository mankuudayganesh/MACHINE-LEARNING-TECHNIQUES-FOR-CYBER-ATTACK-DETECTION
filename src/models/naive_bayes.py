"""
Naive Bayes Model Module

Implements Naive Bayes classifiers for intrusion detection.
Serves as a baseline for comparison with Bayesian Network.
"""

import logging
import pickle
import numpy as np
from typing import Optional, Dict, List, Union
from pathlib import Path

from sklearn.naive_bayes import GaussianNB, MultinomialNB, ComplementNB
from sklearn.preprocessing import MinMaxScaler

logger = logging.getLogger(__name__)


class NaiveBayesModel:
    """
    Naive Bayes classifier for intrusion detection.
    
    Supports multiple Naive Bayes variants:
    - Gaussian: For continuous features (default)
    - Multinomial: For count data
    - Complement: For imbalanced datasets
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the Naive Bayes model.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.model = None
        self.scaler = None
        self.model_type = self.config.get('type', 'gaussian')
        self.fitted = False
        self.classes_ = None
        
    def fit(self, X: np.ndarray, y: np.ndarray) -> 'NaiveBayesModel':
        """
        Fit the Naive Bayes model.
        
        Args:
            X: Feature matrix
            y: Target vector
            
        Returns:
            self
        """
        logger.info(f"Training Naive Bayes ({self.model_type}) on {len(X)} samples...")
        
        # Initialize the appropriate model
        if self.model_type == 'gaussian':
            var_smoothing = self.config.get('var_smoothing', 1e-9)
            self.model = GaussianNB(var_smoothing=var_smoothing)
            
        elif self.model_type == 'multinomial':
            # Multinomial requires non-negative features
            self.scaler = MinMaxScaler()
            X = self.scaler.fit_transform(X)
            alpha = self.config.get('alpha', 1.0)
            self.model = MultinomialNB(alpha=alpha)
            
        elif self.model_type == 'complement':
            # Complement NB is good for imbalanced data
            self.scaler = MinMaxScaler()
            X = self.scaler.fit_transform(X)
            alpha = self.config.get('alpha', 1.0)
            self.model = ComplementNB(alpha=alpha)
            
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
        
        # Fit the model
        self.model.fit(X, y)
        self.classes_ = self.model.classes_
        self.fitted = True
        
        logger.info(f"Naive Bayes model fitted. Classes: {self.classes_}")
        
        return self
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Predict class labels.
        
        Args:
            X: Feature matrix
            
        Returns:
            Predicted labels
        """
        if not self.fitted:
            raise ValueError("Model must be fitted before prediction")
            
        if self.scaler is not None:
            X = self.scaler.transform(X)
            
        return self.model.predict(X)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        Predict class probabilities.
        
        Args:
            X: Feature matrix
            
        Returns:
            Array of shape (n_samples, n_classes) with class probabilities
        """
        if not self.fitted:
            raise ValueError("Model must be fitted before prediction")
            
        if self.scaler is not None:
            X = self.scaler.transform(X)
            
        return self.model.predict_proba(X)
    
    def get_attack_probability(self, X: np.ndarray) -> np.ndarray:
        """
        Get probability of attack (class 1).
        
        Args:
            X: Feature matrix
            
        Returns:
            Array of attack probabilities
        """
        proba = self.predict_proba(X)
        
        # Find index of attack class (1)
        if 1 in self.classes_:
            attack_idx = list(self.classes_).index(1)
            return proba[:, attack_idx]
        else:
            return proba[:, -1]  # Assume last class is attack
    
    def get_class_probabilities(self) -> Dict:
        """
        Get the class prior probabilities.
        
        Returns:
            Dictionary with class priors
        """
        if not self.fitted:
            return {}
            
        return {
            'classes': self.classes_.tolist(),
            'class_prior': self.model.class_prior_.tolist(),
            'class_count': self.model.class_count_.tolist()
        }
    
    def get_feature_probabilities(self) -> Dict:
        """
        Get feature probability parameters.
        
        Returns:
            Dictionary with feature parameters
        """
        if not self.fitted:
            return {}
            
        result = {}
        
        if self.model_type == 'gaussian':
            result['theta'] = self.model.theta_.tolist()  # Mean
            result['var'] = self.model.var_.tolist()  # Variance
        else:
            result['feature_log_prob'] = self.model.feature_log_prob_.tolist()
            
        return result
    
    def save(self, path: str) -> None:
        """Save the model to disk."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        save_data = {
            'config': self.config,
            'model': self.model,
            'scaler': self.scaler,
            'model_type': self.model_type,
            'fitted': self.fitted,
            'classes': self.classes_
        }
        
        with open(path, 'wb') as f:
            pickle.dump(save_data, f)
            
        logger.info(f"Naive Bayes model saved to {path}")
    
    def load(self, path: str) -> 'NaiveBayesModel':
        """Load the model from disk."""
        with open(path, 'rb') as f:
            save_data = pickle.load(f)
            
        self.config = save_data['config']
        self.model = save_data['model']
        self.scaler = save_data['scaler']
        self.model_type = save_data['model_type']
        self.fitted = save_data['fitted']
        self.classes_ = save_data['classes']
        
        logger.info(f"Naive Bayes model loaded from {path}")
        
        return self
    
    def get_model_summary(self) -> Dict:
        """Get summary information about the model."""
        summary = {
            'type': self.model_type,
            'fitted': self.fitted,
            'classes': self.classes_.tolist() if self.classes_ is not None else None
        }
        
        if self.fitted:
            summary['class_priors'] = self.model.class_prior_.tolist()
            summary['n_features'] = self.model.n_features_in_
            
        return summary


class EnsembleNaiveBayes:
    """
    Ensemble of multiple Naive Bayes variants.
    
    Combines predictions from Gaussian, Multinomial, and Complement NB
    for improved performance.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the ensemble.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.models = {}
        self.weights = self.config.get('weights', {
            'gaussian': 0.5,
            'multinomial': 0.25,
            'complement': 0.25
        })
        self.fitted = False
        
    def fit(self, X: np.ndarray, y: np.ndarray) -> 'EnsembleNaiveBayes':
        """Fit all Naive Bayes variants."""
        logger.info("Training Ensemble Naive Bayes...")
        
        for nb_type in ['gaussian', 'multinomial', 'complement']:
            try:
                model = NaiveBayesModel({'type': nb_type})
                model.fit(X.copy(), y)
                self.models[nb_type] = model
                logger.info(f"  Trained {nb_type} NB")
            except Exception as e:
                logger.warning(f"  Failed to train {nb_type} NB: {e}")
                
        self.fitted = True
        return self
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Predict using weighted ensemble voting."""
        proba = self.predict_proba(X)
        return (proba[:, 1] >= 0.5).astype(int)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict probabilities using weighted average."""
        if not self.fitted:
            raise ValueError("Ensemble must be fitted before prediction")
            
        n_samples = X.shape[0]
        n_classes = 2
        weighted_proba = np.zeros((n_samples, n_classes))
        total_weight = 0
        
        for nb_type, model in self.models.items():
            weight = self.weights.get(nb_type, 1.0)
            weighted_proba += weight * model.predict_proba(X)
            total_weight += weight
            
        return weighted_proba / total_weight


if __name__ == "__main__":
    # Test the Naive Bayes models
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    np.random.seed(42)
    n_samples = 1000
    n_features = 10
    
    X = np.random.randn(n_samples, n_features)
    y = ((X[:, 0] + X[:, 1] > 0) | (X[:, 2] < -0.5)).astype(int)
    
    # Test Gaussian NB
    model = NaiveBayesModel({'type': 'gaussian'})
    model.fit(X, y)
    
    print("\nGaussian NB Summary:")
    print(model.get_model_summary())
    
    # Test predictions
    X_test = np.random.randn(10, n_features)
    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)
    
    print(f"\nPredictions: {predictions}")
    print(f"Attack Probabilities: {model.get_attack_probability(X_test)}")
    
    # Test Ensemble
    print("\n--- Ensemble NB ---")
    ensemble = EnsembleNaiveBayes()
    ensemble.fit(X, y)
    print(f"Ensemble Predictions: {ensemble.predict(X_test)}")
