"""
Data Loader Module

Handles loading of various intrusion detection datasets,
with primary support for NSL-KDD dataset.
"""

import os
import logging
import pandas as pd
import numpy as np
from typing import Tuple, Optional, Dict, List
from pathlib import Path

logger = logging.getLogger(__name__)


# NSL-KDD column names (41 features + label + difficulty)
NSL_KDD_COLUMNS = [
    'duration', 'protocol_type', 'service', 'flag', 'src_bytes', 'dst_bytes',
    'land', 'wrong_fragment', 'urgent', 'hot', 'num_failed_logins', 'logged_in',
    'num_compromised', 'root_shell', 'su_attempted', 'num_root', 'num_file_creations',
    'num_shells', 'num_access_files', 'num_outbound_cmds', 'is_host_login',
    'is_guest_login', 'count', 'srv_count', 'serror_rate', 'srv_serror_rate',
    'rerror_rate', 'srv_rerror_rate', 'same_srv_rate', 'diff_srv_rate',
    'srv_diff_host_rate', 'dst_host_count', 'dst_host_srv_count',
    'dst_host_same_srv_rate', 'dst_host_diff_srv_rate', 'dst_host_same_src_port_rate',
    'dst_host_srv_diff_host_rate', 'dst_host_serror_rate', 'dst_host_srv_serror_rate',
    'dst_host_rerror_rate', 'dst_host_srv_rerror_rate', 'label', 'difficulty_level'
]

# Attack type to category mapping
ATTACK_CATEGORIES = {
    # Normal
    'normal': 'Normal',
    
    # DoS attacks
    'back': 'DoS', 'land': 'DoS', 'neptune': 'DoS', 'pod': 'DoS',
    'smurf': 'DoS', 'teardrop': 'DoS', 'apache2': 'DoS', 'udpstorm': 'DoS',
    'processtable': 'DoS', 'mailbomb': 'DoS',
    
    # Probe attacks
    'satan': 'Probe', 'ipsweep': 'Probe', 'nmap': 'Probe', 'portsweep': 'Probe',
    'mscan': 'Probe', 'saint': 'Probe',
    
    # R2L attacks
    'guess_passwd': 'R2L', 'ftp_write': 'R2L', 'imap': 'R2L', 'phf': 'R2L',
    'multihop': 'R2L', 'warezmaster': 'R2L', 'warezclient': 'R2L', 'spy': 'R2L',
    'xlock': 'R2L', 'xsnoop': 'R2L', 'snmpguess': 'R2L', 'snmpgetattack': 'R2L',
    'httptunnel': 'R2L', 'sendmail': 'R2L', 'named': 'R2L', 'worm': 'R2L',
    
    # U2R attacks
    'buffer_overflow': 'U2R', 'loadmodule': 'U2R', 'rootkit': 'U2R', 'perl': 'U2R',
    'sqlattack': 'U2R', 'xterm': 'U2R', 'ps': 'U2R'
}


class DataLoader:
    """
    Data loader class for intrusion detection datasets.
    
    Supports loading NSL-KDD and custom CSV datasets with
    automatic column detection and label mapping.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the data loader.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.data = None
        self.train_data = None
        self.test_data = None
        
    def load_csv(self, filepath: str, columns: Optional[List[str]] = None,
                 has_header: bool = True) -> pd.DataFrame:
        """
        Load data from a CSV file.
        
        Args:
            filepath: Path to the CSV file
            columns: Optional list of column names
            has_header: Whether the file has a header row
            
        Returns:
            Loaded DataFrame
        """
        filepath = Path(filepath)
        
        if not filepath.exists():
            raise FileNotFoundError(f"Dataset file not found: {filepath}")
        
        logger.info(f"Loading data from {filepath}")
        
        if has_header:
            df = pd.read_csv(filepath)
        else:
            df = pd.read_csv(filepath, header=None, names=columns)
            
        logger.info(f"Loaded {len(df)} records with {len(df.columns)} features")
        
        return df
    
    def load_nsl_kdd(self, train_path: Optional[str] = None,
                     test_path: Optional[str] = None,
                     data_dir: str = "data/raw") -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Load the NSL-KDD dataset.
        
        Args:
            train_path: Path to training file (KDDTrain+.csv or KDDTrain+.txt)
            test_path: Path to test file (KDDTest+.csv or KDDTest+.txt)
            data_dir: Directory containing the dataset files
            
        Returns:
            Tuple of (train_df, test_df)
        """
        data_dir = Path(data_dir)
        
        # Auto-detect file paths if not provided
        if train_path is None:
            for ext in ['.csv', '.txt']:
                candidate = data_dir / f'KDDTrain+{ext}'
                if candidate.exists():
                    train_path = candidate
                    break
                    
        if test_path is None:
            for ext in ['.csv', '.txt']:
                candidate = data_dir / f'KDDTest+{ext}'
                if candidate.exists():
                    test_path = candidate
                    break
        
        if train_path is None or not Path(train_path).exists():
            raise FileNotFoundError(
                f"NSL-KDD training file not found. Please download the dataset and place "
                f"KDDTrain+.csv or KDDTrain+.txt in {data_dir}"
            )
            
        # Determine if files have headers
        train_path = Path(train_path)
        has_header = self._check_has_header(train_path)
        
        # Load training data
        if has_header:
            self.train_data = pd.read_csv(train_path)
        else:
            self.train_data = pd.read_csv(
                train_path, header=None, names=NSL_KDD_COLUMNS
            )
        
        logger.info(f"Loaded training data: {len(self.train_data)} samples")
        
        # Load test data if available
        if test_path and Path(test_path).exists():
            test_path = Path(test_path)
            has_header = self._check_has_header(test_path)
            
            if has_header:
                self.test_data = pd.read_csv(test_path)
            else:
                self.test_data = pd.read_csv(
                    test_path, header=None, names=NSL_KDD_COLUMNS
                )
                
            logger.info(f"Loaded test data: {len(self.test_data)} samples")
        else:
            logger.warning("Test file not found. Using train/test split instead.")
            self.test_data = None
            
        return self.train_data, self.test_data
    
    def _check_has_header(self, filepath: Path) -> bool:
        """Check if a CSV file has a header row."""
        with open(filepath, 'r') as f:
            first_line = f.readline().strip()
            # If first value is 'duration' or other known column name, has header
            first_val = first_line.split(',')[0]
            return first_val in NSL_KDD_COLUMNS or not first_val.replace('.', '').isdigit()
    
    def add_attack_category(self, df: pd.DataFrame, 
                            label_column: str = 'label') -> pd.DataFrame:
        """
        Add attack category column based on attack type.
        
        Args:
            df: Input DataFrame
            label_column: Name of the label column
            
        Returns:
            DataFrame with added 'attack_category' column
        """
        df = df.copy()
        
        # Map attack types to categories
        df['attack_category'] = df[label_column].map(
            lambda x: ATTACK_CATEGORIES.get(x.lower().strip(), 'Unknown')
        )
        
        # Log category distribution
        category_counts = df['attack_category'].value_counts()
        logger.info(f"Attack category distribution:\n{category_counts}")
        
        return df
    
    def create_binary_labels(self, df: pd.DataFrame,
                             label_column: str = 'label') -> pd.DataFrame:
        """
        Create binary labels (Normal=0, Attack=1).
        
        Args:
            df: Input DataFrame
            label_column: Name of the label column
            
        Returns:
            DataFrame with added 'binary_label' column
        """
        df = df.copy()
        
        df['binary_label'] = df[label_column].apply(
            lambda x: 0 if x.lower().strip() == 'normal' else 1
        )
        
        # Log distribution
        normal_count = (df['binary_label'] == 0).sum()
        attack_count = (df['binary_label'] == 1).sum()
        logger.info(f"Binary label distribution: Normal={normal_count}, Attack={attack_count}")
        
        return df
    
    def get_dataset_info(self, df: pd.DataFrame) -> Dict:
        """
        Get summary information about the dataset.
        
        Args:
            df: Input DataFrame
            
        Returns:
            Dictionary with dataset statistics
        """
        info = {
            'num_samples': len(df),
            'num_features': len(df.columns),
            'columns': list(df.columns),
            'dtypes': df.dtypes.to_dict(),
            'missing_values': df.isnull().sum().to_dict(),
            'memory_usage': df.memory_usage(deep=True).sum() / 1024 / 1024,  # MB
        }
        
        # Add label distribution if present
        if 'label' in df.columns:
            info['label_distribution'] = df['label'].value_counts().to_dict()
            
        if 'attack_category' in df.columns:
            info['category_distribution'] = df['attack_category'].value_counts().to_dict()
            
        return info
    
    def get_feature_columns(self, df: pd.DataFrame,
                            exclude: Optional[List[str]] = None) -> Tuple[List[str], List[str]]:
        """
        Get numerical and categorical feature columns.
        
        Args:
            df: Input DataFrame
            exclude: Columns to exclude
            
        Returns:
            Tuple of (numerical_columns, categorical_columns)
        """
        exclude = exclude or ['label', 'binary_label', 'attack_category', 'difficulty_level']
        
        numerical_cols = []
        categorical_cols = []
        
        for col in df.columns:
            if col in exclude:
                continue
                
            if df[col].dtype in ['int64', 'float64']:
                numerical_cols.append(col)
            else:
                categorical_cols.append(col)
                
        return numerical_cols, categorical_cols


def load_nsl_kdd(data_dir: str = "data/raw", 
                 binary: bool = True) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Convenience function to load NSL-KDD dataset.
    
    Args:
        data_dir: Directory containing the dataset
        binary: If True, create binary labels
        
    Returns:
        Tuple of (train_df, test_df)
    """
    loader = DataLoader()
    train_df, test_df = loader.load_nsl_kdd(data_dir=data_dir)
    
    # Add attack categories
    train_df = loader.add_attack_category(train_df)
    if test_df is not None:
        test_df = loader.add_attack_category(test_df)
    
    # Add binary labels if requested
    if binary:
        train_df = loader.create_binary_labels(train_df)
        if test_df is not None:
            test_df = loader.create_binary_labels(test_df)
    
    return train_df, test_df


if __name__ == "__main__":
    # Test the loader
    logging.basicConfig(level=logging.INFO)
    
    try:
        train_df, test_df = load_nsl_kdd()
        loader = DataLoader()
        print("\nDataset Info:")
        print(loader.get_dataset_info(train_df))
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("\nPlease download the NSL-KDD dataset from:")
        print("https://www.unb.ca/cic/datasets/nsl.html")
        print("or from Kaggle and place files in data/raw/")
