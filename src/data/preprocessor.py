"""
Data Preprocessor Module

Handles data preprocessing including:
- Missing value handling
- Feature normalization
- Categorical encoding
- Train/test splitting
"""

import logging
import numpy as np
import pandas as pd
from typing import Tuple, Optional, Dict, List, Union
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sklearn.preprocessing import LabelEncoder, OneHotEncoder
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer

logger = logging.getLogger(__name__)


class DataPreprocessor:
    """
    Data preprocessing pipeline for intrusion detection datasets.
    
    Handles missing values, normalization, encoding, and splitting.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the preprocessor.
        
        Args:
            config: Configuration dictionary with preprocessing options
        """
        self.config = config or {}
        
        # Scalers and encoders (fitted during preprocessing)
        self.scaler = None
        self.label_encoders = {}
        self.onehot_encoder = None
        self.target_encoder = None
        
        # Feature columns
        self.numerical_columns = []
        self.categorical_columns = []
        self.feature_columns = []
        
        # Fitted flag
        self.is_fitted = False
        
    def fit(self, df: pd.DataFrame, 
            target_column: str = 'binary_label',
            exclude_columns: Optional[List[str]] = None) -> 'DataPreprocessor':
        """
        Fit the preprocessor on training data.
        
        Args:
            df: Training DataFrame
            target_column: Name of the target column
            exclude_columns: Columns to exclude from features
            
        Returns:
            self
        """
        exclude = exclude_columns or ['label', 'binary_label', 'attack_category', 'difficulty_level']
        if target_column not in exclude:
            exclude.append(target_column)
            
        # Identify column types
        self._identify_columns(df, exclude)
        
        # Fit scaler on numerical columns
        if self.numerical_columns:
            self._fit_scaler(df[self.numerical_columns])
            
        # Fit encoders on categorical columns
        if self.categorical_columns:
            self._fit_encoders(df[self.categorical_columns])
            
        # Fit target encoder if target is categorical
        if target_column in df.columns and df[target_column].dtype == 'object':
            self.target_encoder = LabelEncoder()
            self.target_encoder.fit(df[target_column])
            
        self.is_fitted = True
        logger.info(f"Preprocessor fitted on {len(df)} samples")
        
        return self
    
    def transform(self, df: pd.DataFrame,
                  target_column: str = 'binary_label') -> Tuple[np.ndarray, np.ndarray]:
        """
        Transform data using fitted preprocessor.
        
        Args:
            df: Input DataFrame
            target_column: Name of the target column
            
        Returns:
            Tuple of (X, y) as numpy arrays
        """
        if not self.is_fitted:
            raise ValueError("Preprocessor must be fitted before transform")
            
        df = df.copy()
        
        # Handle missing values
        df = self._handle_missing(df)
        
        # Transform numerical columns
        X_numerical = None
        if self.numerical_columns:
            numerical_cols_present = [c for c in self.numerical_columns if c in df.columns]
            if numerical_cols_present:
                X_numerical = self.scaler.transform(df[numerical_cols_present])
        
        # Transform categorical columns
        X_categorical = None
        if self.categorical_columns:
            categorical_cols_present = [c for c in self.categorical_columns if c in df.columns]
            if categorical_cols_present:
                X_categorical = self._transform_categorical(df[categorical_cols_present])
        
        # Combine features
        if X_numerical is not None and X_categorical is not None:
            X = np.hstack([X_numerical, X_categorical])
        elif X_numerical is not None:
            X = X_numerical
        elif X_categorical is not None:
            X = X_categorical
        else:
            raise ValueError("No features to transform")
            
        # Transform target
        y = None
        if target_column in df.columns:
            if self.target_encoder is not None:
                y = self.target_encoder.transform(df[target_column])
            else:
                y = df[target_column].values
                
        return X, y
    
    def fit_transform(self, df: pd.DataFrame,
                      target_column: str = 'binary_label',
                      exclude_columns: Optional[List[str]] = None) -> Tuple[np.ndarray, np.ndarray]:
        """
        Fit and transform in one step.
        
        Args:
            df: Training DataFrame
            target_column: Name of the target column
            exclude_columns: Columns to exclude from features
            
        Returns:
            Tuple of (X, y) as numpy arrays
        """
        self.fit(df, target_column, exclude_columns)
        return self.transform(df, target_column)
    
    def _identify_columns(self, df: pd.DataFrame, exclude: List[str]) -> None:
        """Identify numerical and categorical columns."""
        self.numerical_columns = []
        self.categorical_columns = []
        
        for col in df.columns:
            if col in exclude:
                continue
                
            if df[col].dtype in ['int64', 'float64', 'int32', 'float32']:
                self.numerical_columns.append(col)
            elif df[col].dtype == 'object':
                self.categorical_columns.append(col)
                
        self.feature_columns = self.numerical_columns + self.categorical_columns
        
        logger.info(f"Identified {len(self.numerical_columns)} numerical and "
                   f"{len(self.categorical_columns)} categorical features")
    
    def _fit_scaler(self, df: pd.DataFrame) -> None:
        """Fit the numerical scaler."""
        normalization = self.config.get('normalization', 'standard')
        
        if normalization == 'standard':
            self.scaler = StandardScaler()
        elif normalization == 'minmax':
            self.scaler = MinMaxScaler()
        elif normalization == 'robust':
            self.scaler = RobustScaler()
        else:
            # No scaling
            self.scaler = None
            return
            
        self.scaler.fit(df)
        logger.info(f"Fitted {normalization} scaler on numerical features")
    
    def _fit_encoders(self, df: pd.DataFrame) -> None:
        """Fit categorical encoders."""
        encoding = self.config.get('encoding', 'label')
        
        if encoding == 'label':
            for col in df.columns:
                le = LabelEncoder()
                # Handle unknown values by adding 'unknown' category
                unique_values = df[col].astype(str).unique().tolist()
                le.fit(unique_values)
                self.label_encoders[col] = le
                
        elif encoding == 'onehot':
            self.onehot_encoder = OneHotEncoder(sparse=False, handle_unknown='ignore')
            self.onehot_encoder.fit(df.astype(str))
            
        logger.info(f"Fitted {encoding} encoder on categorical features")
    
    def _transform_categorical(self, df: pd.DataFrame) -> np.ndarray:
        """Transform categorical columns."""
        encoding = self.config.get('encoding', 'label')
        
        if encoding == 'label':
            result = np.zeros((len(df), len(df.columns)))
            for i, col in enumerate(df.columns):
                if col in self.label_encoders:
                    le = self.label_encoders[col]
                    # Handle unknown values
                    values = df[col].astype(str)
                    encoded = []
                    for val in values:
                        if val in le.classes_:
                            encoded.append(le.transform([val])[0])
                        else:
                            # Assign unknown values to a default (0)
                            encoded.append(0)
                    result[:, i] = encoded
            return result
            
        elif encoding == 'onehot':
            return self.onehot_encoder.transform(df.astype(str))
        
        return df.values
    
    def _handle_missing(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values in the DataFrame."""
        method = self.config.get('handle_missing', 'drop')
        
        if df.isnull().sum().sum() == 0:
            return df
            
        df = df.copy()
        
        if method == 'drop':
            df = df.dropna()
            logger.info(f"Dropped rows with missing values, {len(df)} remaining")
            
        elif method == 'mean':
            # Impute numerical with mean
            for col in self.numerical_columns:
                if col in df.columns and df[col].isnull().any():
                    df[col] = df[col].fillna(df[col].mean())
                    
        elif method == 'median':
            for col in self.numerical_columns:
                if col in df.columns and df[col].isnull().any():
                    df[col] = df[col].fillna(df[col].median())
                    
        elif method == 'mode':
            for col in df.columns:
                if df[col].isnull().any():
                    df[col] = df[col].fillna(df[col].mode().iloc[0])
                    
        # Fill remaining categorical with 'unknown'
        for col in self.categorical_columns:
            if col in df.columns and df[col].isnull().any():
                df[col] = df[col].fillna('unknown')
                
        return df
    
    def split_data(self, X: np.ndarray, y: np.ndarray,
                   test_size: float = 0.2,
                   random_state: int = 42,
                   stratify: bool = True) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Split data into training and test sets.
        
        Args:
            X: Feature array
            y: Target array
            test_size: Proportion of test set
            random_state: Random seed
            stratify: Whether to use stratified splitting
            
        Returns:
            Tuple of (X_train, X_test, y_train, y_test)
        """
        stratify_arr = y if stratify else None
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y,
            test_size=test_size,
            random_state=random_state,
            stratify=stratify_arr
        )
        
        logger.info(f"Split data: Train={len(X_train)}, Test={len(X_test)}")
        
        return X_train, X_test, y_train, y_test
    
    def get_feature_names(self) -> List[str]:
        """Get the names of all features after preprocessing."""
        encoding = self.config.get('encoding', 'label')
        
        if encoding == 'onehot' and self.onehot_encoder is not None:
            cat_features = list(self.onehot_encoder.get_feature_names_out(self.categorical_columns))
            return self.numerical_columns + cat_features
        else:
            return self.numerical_columns + self.categorical_columns
    
    def discretize_numerical(self, df: pd.DataFrame, 
                             n_bins: int = 5,
                             columns: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Discretize numerical columns into bins.
        
        This is useful for Bayesian Networks which work better with discrete data.
        
        Args:
            df: Input DataFrame
            n_bins: Number of bins
            columns: Columns to discretize (defaults to all numerical)
            
        Returns:
            DataFrame with discretized numerical columns
        """
        df = df.copy()
        columns = columns or self.numerical_columns
        
        for col in columns:
            if col in df.columns and df[col].dtype in ['int64', 'float64']:
                try:
                    df[col] = pd.qcut(df[col], q=n_bins, labels=False, duplicates='drop')
                except ValueError:
                    # Fall back to regular cut if qcut fails
                    df[col] = pd.cut(df[col], bins=n_bins, labels=False)
                    
        logger.info(f"Discretized {len(columns)} numerical columns into {n_bins} bins")
        
        return df


def preprocess_nsl_kdd(train_df: pd.DataFrame,
                       test_df: Optional[pd.DataFrame] = None,
                       config: Optional[Dict] = None) -> Tuple:
    """
    Convenience function to preprocess NSL-KDD dataset.
    
    Args:
        train_df: Training DataFrame
        test_df: Optional test DataFrame
        config: Preprocessing configuration
        
    Returns:
        Tuple of (X_train, X_test, y_train, y_test, preprocessor)
    """
    preprocessor = DataPreprocessor(config or {})
    
    # Fit on training data
    X_train, y_train = preprocessor.fit_transform(train_df)
    
    if test_df is not None:
        X_test, y_test = preprocessor.transform(test_df)
    else:
        # Split training data
        X_train, X_test, y_train, y_test = preprocessor.split_data(X_train, y_train)
    
    return X_train, X_test, y_train, y_test, preprocessor


if __name__ == "__main__":
    # Test the preprocessor
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    sample_data = pd.DataFrame({
        'duration': [0, 0, 120, 45, 0],
        'protocol_type': ['tcp', 'udp', 'tcp', 'icmp', 'tcp'],
        'service': ['http', 'dns', 'ftp', 'ecr_i', 'http'],
        'flag': ['SF', 'SF', 'S0', 'SF', 'REJ'],
        'src_bytes': [215, 45, 0, 0, 0],
        'dst_bytes': [45076, 0, 0, 0, 0],
        'binary_label': [0, 0, 1, 1, 1]
    })
    
    preprocessor = DataPreprocessor({'normalization': 'standard', 'encoding': 'label'})
    X, y = preprocessor.fit_transform(sample_data)
    
    print(f"Transformed shape: {X.shape}")
    print(f"Feature names: {preprocessor.get_feature_names()}")
