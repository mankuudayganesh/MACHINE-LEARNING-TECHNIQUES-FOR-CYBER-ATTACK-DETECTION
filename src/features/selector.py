"""
Feature Selector Module

Handles feature selection and dimensionality reduction including:
- Mutual information based selection
- Variance threshold filtering
- Correlation-based filtering
- PCA dimensionality reduction
"""

import logging
import numpy as np
import pandas as pd
from typing import List, Optional, Dict, Tuple, Union
from sklearn.feature_selection import (
    mutual_info_classif, 
    SelectKBest, 
    VarianceThreshold,
    f_classif
)
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier

logger = logging.getLogger(__name__)


class FeatureSelector:
    """
    Feature selection for intrusion detection.
    
    Provides multiple methods for selecting the most relevant features
    for attack detection.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the feature selector.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.selected_features = []
        self.feature_scores = {}
        self.selector = None
        self.pca = None
        self.fitted = False
        
    def fit(self, X: np.ndarray, y: np.ndarray,
            feature_names: Optional[List[str]] = None,
            method: str = 'mutual_info',
            n_features: Optional[int] = None,
            threshold: Optional[float] = None) -> 'FeatureSelector':
        """
        Fit the feature selector.
        
        Args:
            X: Feature matrix
            y: Target vector
            feature_names: Optional list of feature names
            method: Selection method ('mutual_info', 'f_classif', 'variance', 'random_forest')
            n_features: Number of features to select
            threshold: Threshold for variance/importance filtering
            
        Returns:
            self
        """
        n_samples, n_features_total = X.shape
        feature_names = feature_names or [f'feature_{i}' for i in range(n_features_total)]
        
        if n_features is None:
            n_features = max(10, n_features_total // 2)
            
        logger.info(f"Fitting feature selector with method='{method}', selecting {n_features} features")
        
        if method == 'mutual_info':
            scores = mutual_info_classif(X, y, random_state=42)
            self.feature_scores = dict(zip(feature_names, scores))
            
            # Select top k features
            top_indices = np.argsort(scores)[-n_features:]
            self.selected_features = [feature_names[i] for i in top_indices]
            
        elif method == 'f_classif':
            self.selector = SelectKBest(f_classif, k=n_features)
            self.selector.fit(X, y)
            
            scores = self.selector.scores_
            self.feature_scores = dict(zip(feature_names, scores))
            
            mask = self.selector.get_support()
            self.selected_features = [f for f, m in zip(feature_names, mask) if m]
            
        elif method == 'variance':
            threshold = threshold or 0.01
            self.selector = VarianceThreshold(threshold=threshold)
            self.selector.fit(X)
            
            variances = self.selector.variances_
            self.feature_scores = dict(zip(feature_names, variances))
            
            mask = self.selector.get_support()
            self.selected_features = [f for f, m in zip(feature_names, mask) if m]
            
        elif method == 'random_forest':
            rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
            rf.fit(X, y)
            
            importances = rf.feature_importances_
            self.feature_scores = dict(zip(feature_names, importances))
            
            # Select top k features
            top_indices = np.argsort(importances)[-n_features:]
            self.selected_features = [feature_names[i] for i in top_indices]
            
        else:
            raise ValueError(f"Unknown selection method: {method}")
            
        self.fitted = True
        logger.info(f"Selected {len(self.selected_features)} features")
        
        return self
    
    def transform(self, X: np.ndarray, 
                  feature_names: Optional[List[str]] = None) -> np.ndarray:
        """
        Transform data by selecting features.
        
        Args:
            X: Feature matrix
            feature_names: Optional list of feature names
            
        Returns:
            Transformed feature matrix
        """
        if not self.fitted:
            raise ValueError("Feature selector must be fitted before transform")
            
        if self.selector is not None:
            return self.selector.transform(X)
        else:
            # Manual selection based on feature names
            if feature_names is None:
                raise ValueError("Feature names required for manual selection")
                
            indices = [feature_names.index(f) for f in self.selected_features 
                      if f in feature_names]
            return X[:, indices]
    
    def fit_transform(self, X: np.ndarray, y: np.ndarray,
                      feature_names: Optional[List[str]] = None,
                      **kwargs) -> np.ndarray:
        """Fit and transform in one step."""
        self.fit(X, y, feature_names, **kwargs)
        return self.transform(X, feature_names)
    
    def fit_pca(self, X: np.ndarray, 
                n_components: Optional[Union[int, float]] = None,
                variance_ratio: float = 0.95) -> 'FeatureSelector':
        """
        Fit PCA for dimensionality reduction.
        
        Args:
            X: Feature matrix
            n_components: Number of components (or ratio of variance to preserve)
            variance_ratio: Minimum variance ratio to preserve if n_components is None
            
        Returns:
            self
        """
        if n_components is None:
            n_components = variance_ratio
            
        self.pca = PCA(n_components=n_components, random_state=42)
        self.pca.fit(X)
        
        n_comp = self.pca.n_components_
        var_explained = sum(self.pca.explained_variance_ratio_)
        
        logger.info(f"PCA fitted: {n_comp} components explain {var_explained:.2%} variance")
        
        return self
    
    def transform_pca(self, X: np.ndarray) -> np.ndarray:
        """Transform data using fitted PCA."""
        if self.pca is None:
            raise ValueError("PCA must be fitted before transform")
        return self.pca.transform(X)
    
    def get_feature_importance(self) -> pd.DataFrame:
        """
        Get feature importance scores as a DataFrame.
        
        Returns:
            DataFrame with feature names and scores
        """
        if not self.feature_scores:
            raise ValueError("Feature selector must be fitted first")
            
        df = pd.DataFrame([
            {'feature': k, 'score': v} 
            for k, v in self.feature_scores.items()
        ])
        
        return df.sort_values('score', ascending=False).reset_index(drop=True)
    
    def get_top_features(self, n: int = 20) -> List[str]:
        """
        Get top n features by importance.
        
        Args:
            n: Number of top features
            
        Returns:
            List of top feature names
        """
        importance_df = self.get_feature_importance()
        return importance_df['feature'].head(n).tolist()
    
    def remove_correlated_features(self, X: np.ndarray,
                                   feature_names: List[str],
                                   threshold: float = 0.95) -> Tuple[np.ndarray, List[str]]:
        """
        Remove highly correlated features.
        
        Args:
            X: Feature matrix
            feature_names: List of feature names
            threshold: Correlation threshold for removal
            
        Returns:
            Tuple of (filtered X, remaining feature names)
        """
        df = pd.DataFrame(X, columns=feature_names)
        
        # Compute correlation matrix
        corr_matrix = df.corr().abs()
        
        # Find features to drop
        upper = corr_matrix.where(
            np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
        )
        
        to_drop = [col for col in upper.columns if any(upper[col] > threshold)]
        
        remaining_features = [f for f in feature_names if f not in to_drop]
        
        logger.info(f"Removed {len(to_drop)} highly correlated features "
                   f"(threshold={threshold})")
        
        return df[remaining_features].values, remaining_features
    
    def get_selected_feature_indices(self, feature_names: List[str]) -> List[int]:
        """
        Get indices of selected features.
        
        Args:
            feature_names: Full list of feature names
            
        Returns:
            List of indices
        """
        return [feature_names.index(f) for f in self.selected_features 
                if f in feature_names]


if __name__ == "__main__":
    # Test the feature selector
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    np.random.seed(42)
    n_samples = 1000
    n_features = 20
    
    X = np.random.randn(n_samples, n_features)
    # Make some features relevant to the target
    y = (X[:, 0] + X[:, 1] - X[:, 2] > 0).astype(int)
    feature_names = [f'feature_{i}' for i in range(n_features)]
    
    # Test mutual information selection
    selector = FeatureSelector()
    selector.fit(X, y, feature_names, method='mutual_info', n_features=5)
    
    print("Top features by mutual information:")
    print(selector.get_feature_importance().head(10))
    
    print(f"\nSelected features: {selector.selected_features}")
    
    # Test PCA
    selector.fit_pca(X, variance_ratio=0.9)
    X_pca = selector.transform_pca(X)
    print(f"\nPCA: {X.shape[1]} -> {X_pca.shape[1]} dimensions")
