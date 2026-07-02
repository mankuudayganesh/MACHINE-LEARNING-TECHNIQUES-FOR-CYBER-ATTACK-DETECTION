"""
Feature Extractor Module

Extracts additional features from network data including:
- Statistical features (entropy, frequency distributions)
- Structural patterns
- Aggregated metrics
"""

import logging
import numpy as np
import pandas as pd
from typing import List, Optional, Dict, Tuple
from collections import Counter
from scipy.stats import entropy as scipy_entropy

logger = logging.getLogger(__name__)


class FeatureExtractor:
    """
    Feature extraction for intrusion detection.
    
    Extracts additional statistical and structural features
    from network traffic data.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the feature extractor.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.fitted = False
        self.feature_stats = {}
        
    def fit(self, df: pd.DataFrame) -> 'FeatureExtractor':
        """
        Fit the extractor on training data.
        
        Computes baseline statistics for anomaly detection.
        
        Args:
            df: Training DataFrame
            
        Returns:
            self
        """
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Store statistics for each numerical column
        for col in numerical_cols:
            self.feature_stats[col] = {
                'mean': df[col].mean(),
                'std': df[col].std(),
                'min': df[col].min(),
                'max': df[col].max(),
                'median': df[col].median(),
                'q25': df[col].quantile(0.25),
                'q75': df[col].quantile(0.75)
            }
            
        self.fitted = True
        logger.info(f"Feature extractor fitted on {len(numerical_cols)} numerical columns")
        
        return self
    
    def transform(self, df: pd.DataFrame, 
                  add_entropy: bool = True,
                  add_ratios: bool = True,
                  add_anomaly_scores: bool = True) -> pd.DataFrame:
        """
        Transform data by adding extracted features.
        
        Args:
            df: Input DataFrame
            add_entropy: Add entropy-based features
            add_ratios: Add ratio-based features
            add_anomaly_scores: Add anomaly score features
            
        Returns:
            DataFrame with additional features
        """
        df = df.copy()
        
        if add_entropy:
            df = self._add_entropy_features(df)
            
        if add_ratios:
            df = self._add_ratio_features(df)
            
        if add_anomaly_scores and self.fitted:
            df = self._add_anomaly_scores(df)
            
        return df
    
    def fit_transform(self, df: pd.DataFrame, **kwargs) -> pd.DataFrame:
        """Fit and transform in one step."""
        self.fit(df)
        return self.transform(df, **kwargs)
    
    def _add_entropy_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add entropy-based features."""
        
        # Entropy of service distribution per source (if applicable)
        if 'service' in df.columns:
            service_counts = df['service'].value_counts()
            service_probs = service_counts / service_counts.sum()
            service_entropy = scipy_entropy(service_probs)
            df['service_entropy'] = service_entropy
            
        # Entropy of protocol distribution
        if 'protocol_type' in df.columns:
            proto_counts = df['protocol_type'].value_counts()
            proto_probs = proto_counts / proto_counts.sum()
            proto_entropy = scipy_entropy(proto_probs)
            df['protocol_entropy'] = proto_entropy
            
        # Flag distribution entropy
        if 'flag' in df.columns:
            flag_counts = df['flag'].value_counts()
            flag_probs = flag_counts / flag_counts.sum()
            flag_entropy = scipy_entropy(flag_probs)
            df['flag_entropy'] = flag_entropy
            
        return df
    
    def _add_ratio_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add ratio-based features."""
        
        # Bytes ratio (src to dst)
        if 'src_bytes' in df.columns and 'dst_bytes' in df.columns:
            total_bytes = df['src_bytes'] + df['dst_bytes'] + 1  # +1 to avoid division by zero
            df['src_bytes_ratio'] = df['src_bytes'] / total_bytes
            df['dst_bytes_ratio'] = df['dst_bytes'] / total_bytes
            df['bytes_ratio'] = (df['src_bytes'] + 1) / (df['dst_bytes'] + 1)
            
        # Connection rate features
        if 'count' in df.columns and 'srv_count' in df.columns:
            df['srv_count_ratio'] = df['srv_count'] / (df['count'] + 1)
            
        # Error rate aggregation
        error_cols = ['serror_rate', 'srv_serror_rate', 'rerror_rate', 'srv_rerror_rate']
        existing_error_cols = [c for c in error_cols if c in df.columns]
        if existing_error_cols:
            df['total_error_rate'] = df[existing_error_cols].sum(axis=1)
            df['max_error_rate'] = df[existing_error_cols].max(axis=1)
            
        # Host-based aggregation
        host_cols = ['dst_host_count', 'dst_host_srv_count']
        existing_host_cols = [c for c in host_cols if c in df.columns]
        if len(existing_host_cols) == 2:
            df['host_srv_ratio'] = df['dst_host_srv_count'] / (df['dst_host_count'] + 1)
            
        return df
    
    def _add_anomaly_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add z-score based anomaly scores for numerical features."""
        
        for col, stats in self.feature_stats.items():
            if col in df.columns and stats['std'] > 0:
                # Z-score
                df[f'{col}_zscore'] = (df[col] - stats['mean']) / stats['std']
                
                # IQR-based anomaly score
                iqr = stats['q75'] - stats['q25']
                if iqr > 0:
                    df[f'{col}_iqr_score'] = np.abs(df[col] - stats['median']) / iqr
                    
        return df
    
    def compute_entropy(self, series: pd.Series) -> float:
        """
        Compute Shannon entropy of a series.
        
        Args:
            series: Input pandas Series
            
        Returns:
            Entropy value
        """
        value_counts = series.value_counts()
        probs = value_counts / value_counts.sum()
        return scipy_entropy(probs)
    
    def compute_char_distribution(self, text: str) -> Dict[str, float]:
        """
        Compute character distribution features for text/payload data.
        
        Useful for SQL injection or payload-based attack detection.
        
        Args:
            text: Input text string
            
        Returns:
            Dictionary of character distribution features
        """
        if not text:
            return {
                'length': 0,
                'unique_chars': 0,
                'alpha_ratio': 0,
                'digit_ratio': 0,
                'special_ratio': 0,
                'space_ratio': 0,
                'entropy': 0
            }
            
        length = len(text)
        char_counts = Counter(text)
        
        # Character type counts
        alpha_count = sum(1 for c in text if c.isalpha())
        digit_count = sum(1 for c in text if c.isdigit())
        space_count = sum(1 for c in text if c.isspace())
        special_count = length - alpha_count - digit_count - space_count
        
        # Compute entropy
        probs = np.array(list(char_counts.values())) / length
        char_entropy = scipy_entropy(probs)
        
        return {
            'length': length,
            'unique_chars': len(char_counts),
            'alpha_ratio': alpha_count / length,
            'digit_ratio': digit_count / length,
            'special_ratio': special_count / length,
            'space_ratio': space_count / length,
            'entropy': char_entropy
        }
    
    def extract_sql_features(self, query: str) -> Dict[str, float]:
        """
        Extract features from SQL queries for injection detection.
        
        Args:
            query: SQL query string
            
        Returns:
            Dictionary of SQL-specific features
        """
        if not query:
            return {
                'query_length': 0,
                'keyword_count': 0,
                'special_char_count': 0,
                'comment_count': 0,
                'quote_count': 0,
                'semicolon_count': 0,
                'union_count': 0,
                'or_count': 0,
                'and_count': 0
            }
            
        query_lower = query.lower()
        
        # SQL keywords that are often used in injection
        sql_keywords = ['select', 'insert', 'update', 'delete', 'drop', 'union',
                       'from', 'where', 'and', 'or', 'join', 'exec', 'execute']
        
        keyword_count = sum(query_lower.count(kw) for kw in sql_keywords)
        
        return {
            'query_length': len(query),
            'keyword_count': keyword_count,
            'special_char_count': sum(1 for c in query if c in "!@#$%^&*(){}[]|\\"),
            'comment_count': query_lower.count('--') + query_lower.count('/*'),
            'quote_count': query.count("'") + query.count('"'),
            'semicolon_count': query.count(';'),
            'union_count': query_lower.count('union'),
            'or_count': query_lower.count(' or '),
            'and_count': query_lower.count(' and ')
        }
    
    def get_feature_importance_baseline(self, df: pd.DataFrame, 
                                        target_col: str = 'binary_label') -> pd.Series:
        """
        Compute baseline feature importance using correlation.
        
        Args:
            df: Input DataFrame with features and target
            target_col: Target column name
            
        Returns:
            Series of feature importances
        """
        if target_col not in df.columns:
            raise ValueError(f"Target column '{target_col}' not found in DataFrame")
            
        # Get numerical columns only
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        numerical_cols = [c for c in numerical_cols if c != target_col]
        
        # Compute absolute correlation with target
        correlations = {}
        for col in numerical_cols:
            corr = df[col].corr(df[target_col])
            correlations[col] = abs(corr) if not np.isnan(corr) else 0
            
        importance = pd.Series(correlations).sort_values(ascending=False)
        
        return importance


if __name__ == "__main__":
    # Test the feature extractor
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    sample_data = pd.DataFrame({
        'duration': [0, 0, 120, 45, 0],
        'protocol_type': ['tcp', 'udp', 'tcp', 'icmp', 'tcp'],
        'service': ['http', 'dns', 'ftp', 'ecr_i', 'http'],
        'flag': ['SF', 'SF', 'S0', 'SF', 'REJ'],
        'src_bytes': [215, 45, 0, 0, 0],
        'dst_bytes': [45076, 0, 0, 0, 0],
        'count': [10, 5, 100, 200, 1],
        'srv_count': [8, 5, 10, 50, 1],
        'serror_rate': [0.0, 0.0, 0.5, 0.0, 1.0],
        'srv_serror_rate': [0.0, 0.0, 0.5, 0.0, 1.0],
        'rerror_rate': [0.0, 0.0, 0.0, 0.1, 0.0],
        'srv_rerror_rate': [0.0, 0.0, 0.0, 0.1, 0.0],
        'binary_label': [0, 0, 1, 1, 1]
    })
    
    extractor = FeatureExtractor()
    result = extractor.fit_transform(sample_data)
    
    print(f"Original columns: {len(sample_data.columns)}")
    print(f"New columns: {len(result.columns)}")
    print(f"Added features: {[c for c in result.columns if c not in sample_data.columns]}")
