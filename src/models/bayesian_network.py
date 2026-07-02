"""
Bayesian Network Model Module

Implements Bayesian Network-based classification for intrusion detection.
Uses pgmpy library for structure learning, parameter learning, and inference.
"""

import logging
import pickle
import numpy as np
import pandas as pd
from typing import Optional, Dict, List, Tuple, Union
from pathlib import Path

try:
    from pgmpy.models import BayesianNetwork
    from pgmpy.estimators import (
        HillClimbSearch, K2Score, BicScore, BDeuScore,
        MaximumLikelihoodEstimator, BayesianEstimator
    )
    from pgmpy.inference import VariableElimination
    from pgmpy.sampling import BayesianModelSampling
    PGMPY_AVAILABLE = True
except ImportError:
    PGMPY_AVAILABLE = False
    logging.warning("pgmpy not installed. Bayesian Network will use fallback implementation.")

logger = logging.getLogger(__name__)


class BayesianNetworkModel:
    """
    Bayesian Network model for intrusion detection.
    
    Supports:
    - Structure learning from data (Hill Climbing, K2)
    - Parameter learning (MLE, Bayesian Estimation)
    - Probabilistic inference for prediction
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the Bayesian Network model.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.model = None
        self.inference = None
        self.structure = None
        self.columns = None
        self.target_column = 'label'
        self.discretizer = None
        self.fitted = False
        
    def fit(self, X: Union[np.ndarray, pd.DataFrame], 
            y: Union[np.ndarray, pd.Series],
            feature_names: Optional[List[str]] = None,
            target_column: str = 'label',
            discretize: bool = True,
            n_bins: int = 5) -> 'BayesianNetworkModel':
        """
        Fit the Bayesian Network model.
        
        Args:
            X: Feature matrix
            y: Target vector
            feature_names: Optional list of feature names
            target_column: Name of the target column
            discretize: Whether to discretize numerical features
            n_bins: Number of bins for discretization
            
        Returns:
            self
        """
        if not PGMPY_AVAILABLE:
            logger.warning("Using fallback Naive Bayes implementation")
            return self._fit_fallback(X, y)
        
        self.target_column = target_column
        
        # Convert to DataFrame if numpy array
        if isinstance(X, np.ndarray):
            if feature_names is None:
                feature_names = [f'feature_{i}' for i in range(X.shape[1])]
            df = pd.DataFrame(X, columns=feature_names)
        else:
            df = X.copy()
            feature_names = list(df.columns)
            
        # Add target column
        df[target_column] = y
        
        self.columns = feature_names + [target_column]
        
        # Discretize if needed (Bayesian Networks work better with discrete data)
        if discretize:
            df = self._discretize_data(df, n_bins)
        
        # Ensure all columns are string type for pgmpy
        for col in df.columns:
            df[col] = df[col].astype(str)
        
        logger.info(f"Learning Bayesian Network structure from {len(df)} samples...")
        
        # Structure learning
        self._learn_structure(df)
        
        # Parameter learning
        self._learn_parameters(df)
        
        # Set up inference
        self.inference = VariableElimination(self.model)
        
        self.fitted = True
        logger.info("Bayesian Network model fitted successfully")
        
        return self
    
    def _discretize_data(self, df: pd.DataFrame, n_bins: int) -> pd.DataFrame:
        """Discretize numerical columns."""
        from sklearn.preprocessing import KBinsDiscretizer
        
        self.discretizer = {}
        
        for col in df.columns:
            if col == self.target_column:
                continue
                
            if df[col].dtype in ['int64', 'float64', 'int32', 'float32']:
                try:
                    kbd = KBinsDiscretizer(n_bins=n_bins, encode='ordinal', strategy='quantile')
                    df[col] = kbd.fit_transform(df[[col]]).astype(int)
                    self.discretizer[col] = kbd
                except Exception as e:
                    # If discretization fails, use simple binning
                    df[col] = pd.cut(df[col], bins=n_bins, labels=False)
                    
        return df
    
    def _discretize_new_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Discretize new data using fitted discretizers."""
        df = df.copy()
        
        for col, kbd in self.discretizer.items():
            if col in df.columns:
                try:
                    df[col] = kbd.transform(df[[col]]).astype(int)
                except:
                    df[col] = df[col].astype(int)
                    
        return df
    
    def _learn_structure(self, df: pd.DataFrame) -> None:
        """Learn the DAG structure from data."""
        algorithm = self.config.get('structure_algorithm', 'HillClimbSearch')
        scoring_method = self.config.get('scoring_method', 'BicScore')
        max_parents = self.config.get('max_parents', 3)
        
        # Initialize scoring function
        if scoring_method == 'BicScore':
            scoring = BicScore(df)
        elif scoring_method == 'K2Score':
            scoring = K2Score(df)
        elif scoring_method == 'BDeuScore':
            scoring = BDeuScore(df)
        else:
            scoring = BicScore(df)
        
        # Structure learning
        if algorithm == 'HillClimbSearch':
            hc = HillClimbSearch(df)
            best_model = hc.estimate(
                scoring_method=scoring,
                max_indegree=max_parents,
                max_iter=100
            )
            self.structure = list(best_model.edges())
        else:
            # Default to simple structure: all features -> target
            self.structure = [(col, self.target_column) for col in df.columns 
                            if col != self.target_column]
        
        logger.info(f"Learned structure with {len(self.structure)} edges")
        
        # Create model with learned structure
        self.model = BayesianNetwork(self.structure)
    
    def _learn_parameters(self, df: pd.DataFrame) -> None:
        """Learn the CPDs (Conditional Probability Distributions) from data."""
        self.model.fit(df, estimator=MaximumLikelihoodEstimator)
        
        logger.info(f"Learned parameters for {len(self.model.nodes())} nodes")
    
    def _fit_fallback(self, X: np.ndarray, y: np.ndarray) -> 'BayesianNetworkModel':
        """Fallback to simple Gaussian Naive Bayes if pgmpy unavailable."""
        from sklearn.naive_bayes import GaussianNB
        
        self.fallback_model = GaussianNB()
        self.fallback_model.fit(X, y)
        self.fitted = True
        
        return self
    
    def predict(self, X: Union[np.ndarray, pd.DataFrame],
                feature_names: Optional[List[str]] = None) -> np.ndarray:
        """
        Predict class labels.
        
        Args:
            X: Feature matrix
            feature_names: Optional list of feature names
            
        Returns:
            Predicted labels
        """
        if not self.fitted:
            raise ValueError("Model must be fitted before prediction")
            
        if not PGMPY_AVAILABLE:
            return self.fallback_model.predict(X)
            
        proba = self.predict_proba(X, feature_names)
        
        # Return the class with highest probability
        # Assuming binary: 0=normal, 1=attack
        predictions = (proba >= 0.5).astype(int)
        
        return predictions
    
    def predict_proba(self, X: Union[np.ndarray, pd.DataFrame],
                      feature_names: Optional[List[str]] = None) -> np.ndarray:
        """
        Predict probability of attack.
        
        Args:
            X: Feature matrix
            feature_names: Optional list of feature names
            
        Returns:
            Array of attack probabilities
        """
        if not self.fitted:
            raise ValueError("Model must be fitted before prediction")
            
        if not PGMPY_AVAILABLE:
            return self.fallback_model.predict_proba(X)[:, 1]
        
        # Convert to DataFrame
        if isinstance(X, np.ndarray):
            if feature_names is None:
                feature_names = [f'feature_{i}' for i in range(X.shape[1])]
            df = pd.DataFrame(X, columns=feature_names)
        else:
            df = X.copy()
        
        # Discretize
        if self.discretizer:
            df = self._discretize_new_data(df)
        
        # Convert to string for pgmpy
        for col in df.columns:
            df[col] = df[col].astype(str)
        
        probabilities = []
        
        for idx in range(len(df)):
            evidence = df.iloc[idx].to_dict()
            
            # Remove target from evidence if present
            evidence = {k: v for k, v in evidence.items() 
                       if k in self.model.nodes() and k != self.target_column}
            
            try:
                result = self.inference.query(
                    variables=[self.target_column],
                    evidence=evidence
                )
                
                # Get probability of attack (class 1)
                values = result.values
                if len(values) >= 2:
                    prob = values[1] if len(values) > 1 else values[0]
                else:
                    prob = values[0]
                probabilities.append(prob)
                
            except Exception as e:
                # If inference fails, use prior probability
                logger.debug(f"Inference failed for sample {idx}: {e}")
                probabilities.append(0.5)
        
        return np.array(probabilities)
    
    def get_structure(self) -> List[Tuple[str, str]]:
        """
        Get the learned DAG structure.
        
        Returns:
            List of (parent, child) edges
        """
        return self.structure or []
    
    def get_cpds(self) -> Dict:
        """
        Get the Conditional Probability Distributions.
        
        Returns:
            Dictionary of CPDs for each node
        """
        if self.model is None:
            return {}
            
        cpds = {}
        for cpd in self.model.get_cpds():
            cpds[cpd.variable] = {
                'variable': cpd.variable,
                'values': cpd.values.tolist(),
                'evidence': cpd.variables[1:] if len(cpd.variables) > 1 else []
            }
            
        return cpds
    
    def save(self, path: str) -> None:
        """Save the model to disk."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        save_data = {
            'config': self.config,
            'structure': self.structure,
            'columns': self.columns,
            'target_column': self.target_column,
            'discretizer': self.discretizer,
            'fitted': self.fitted
        }
        
        if self.model is not None:
            save_data['model'] = self.model
            
        with open(path, 'wb') as f:
            pickle.dump(save_data, f)
            
        logger.info(f"Model saved to {path}")
    
    def load(self, path: str) -> 'BayesianNetworkModel':
        """Load the model from disk."""
        with open(path, 'rb') as f:
            save_data = pickle.load(f)
            
        self.config = save_data['config']
        self.structure = save_data['structure']
        self.columns = save_data['columns']
        self.target_column = save_data['target_column']
        self.discretizer = save_data['discretizer']
        self.fitted = save_data['fitted']
        
        if 'model' in save_data:
            self.model = save_data['model']
            self.inference = VariableElimination(self.model)
            
        logger.info(f"Model loaded from {path}")
        
        return self
    
    def get_model_summary(self) -> Dict:
        """Get summary information about the model."""
        summary = {
            'fitted': self.fitted,
            'n_nodes': len(self.model.nodes()) if self.model else 0,
            'n_edges': len(self.structure) if self.structure else 0,
            'target_column': self.target_column,
            'columns': self.columns
        }
        
        if self.model:
            summary['nodes'] = list(self.model.nodes())
            summary['edges'] = self.structure
            
        return summary


if __name__ == "__main__":
    # Test the Bayesian Network model
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    np.random.seed(42)
    n_samples = 500
    n_features = 5
    
    X = np.random.randn(n_samples, n_features)
    y = ((X[:, 0] + X[:, 1] > 0) | (X[:, 2] < -0.5)).astype(int)
    feature_names = [f'feature_{i}' for i in range(n_features)]
    
    # Test model
    model = BayesianNetworkModel({'max_parents': 2})
    model.fit(X, y, feature_names)
    
    print("\nModel Summary:")
    print(model.get_model_summary())
    
    # Test prediction
    X_test = np.random.randn(10, n_features)
    predictions = model.predict(X_test, feature_names)
    probabilities = model.predict_proba(X_test, feature_names)
    
    print(f"\nTest Predictions: {predictions}")
    print(f"Test Probabilities: {probabilities}")
