"""
Train unified UNSW-NB15 intrusion detector - MULTI-CLASS VERSION
- Classifies: Normal, DoS, Exploits, Generic, Reconnaissance
- Uses attack_cat column for multi-class targets
- Normalizes schemas with official feature list
- Tries multiple models (RF + HistGB), applies class weighting
- Saves joblib artifact with schema for inference
"""

from pathlib import Path
from typing import List, Tuple
import logging
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder, LabelEncoder
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / 'data' / 'unsw-nb15'
MODEL_PATH = PROJECT_ROOT / 'results' / 'models' / 'hybrid_model_multiclass.pkl'


def normalize_col(name: str) -> str:
    return name.strip().lower().replace(' ', '_').replace('-', '_').replace('\ufeff', '')


def load_feature_names() -> List[str]:
    """Load official UNSW-NB15 feature names (49 total, excluding label)."""
    feats = pd.read_csv(DATA_DIR / 'NUSW-NB15_features.csv', encoding='ISO-8859-1')
    names = feats['Name'].apply(normalize_col).tolist()
    if len(names) != 49:
        raise ValueError(f"Expected 49 feature names, found {len(names)}")
    # Last feature is 'Label' (binary), second-to-last is 'attack_cat' (multi-class)
    # We want features 0-46 (first 47 features)
    return names[:47]


def load_datasets() -> pd.DataFrame:
    """Load and concatenate all UNSW-NB15 CSV files."""
    csv_files = sorted(DATA_DIR.glob('UNSW-NB15_*.CSV'))
    logger.info(f"Found {len(csv_files)} CSV files")
    
    dfs = []
    feature_names = load_feature_names()
    
    for csv_file in csv_files:
        logger.info(f"Loading {csv_file.name}")
        try:
            df = pd.read_csv(csv_file, header=None, low_memory=False)
            
            # Assign feature names (columns 0-46 are features, 47=attack_cat, 48=label)
            df.columns = feature_names + ['attack_cat', 'label']
            
            # Keep only rows with attack_cat (target for multi-class)
            df = df[df['attack_cat'].notna()]
            
            dfs.append(df)
            logger.info(f"  Loaded {len(df)} rows from {csv_file.name}")
        except Exception as e:
            logger.warning(f"  Error loading {csv_file.name}: {e}")
    
    if not dfs:
        raise ValueError("No data loaded from CSV files")
    
    combined = pd.concat(dfs, ignore_index=True)
    logger.info(f"Total rows combined: {len(combined)}")
    logger.info(f"Attack types: {combined['attack_cat'].value_counts().to_dict()}")
    
    return combined


def prepare_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Extract features and targets, ensure consistent dtypes."""
    feature_names = load_feature_names()
    X = df[feature_names].copy()
    y = df['attack_cat'].copy()
    
    # Map attack types: keep them as-is for multi-class
    y = y.str.strip().str.lower()
    
    # Ensure all columns are properly typed
    for col in X.columns:
        try:
            # Try to convert to numeric
            X[col] = pd.to_numeric(X[col], errors='coerce')
            # If conversion resulted in all NaNs, revert to string
            if X[col].isna().all():
                X[col] = df[col].astype(str).fillna('missing')
        except (ValueError, TypeError):
            # Column is categorical - convert to string
            X[col] = X[col].astype(str).fillna('missing')
    
    logger.info(f"Target distribution:\n{y.value_counts()}")
    logger.info(f"Features shape: {X.shape}, Target shape: {y.shape}")
    
    return X, y


def build_preprocessor(df: pd.DataFrame) -> ColumnTransformer:
    """Build preprocessing pipeline."""
    feature_names = load_feature_names()
    
    # Identify categorical and numeric columns
    categorical_cols = []
    numeric_cols = []
    
    for col in feature_names:
        if col in df.columns:
            # Try to convert to numeric; if it fails, treat as categorical
            try:
                pd.to_numeric(df[col], errors='raise')
                numeric_cols.append(col)
            except (ValueError, TypeError):
                categorical_cols.append(col)
    
    logger.info(f"Categorical columns: {len(categorical_cols)}")
    logger.info(f"Numeric columns: {len(numeric_cols)}")
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OrdinalEncoder(handle_unknown='use_encoded_value', unknown_value=-1), categorical_cols),
            ('num', 'passthrough', numeric_cols),
        ],
        remainder='drop'
    )
    
    return preprocessor, categorical_cols, numeric_cols


def model_candidates() -> List[Tuple[str, object]]:
    """Return candidate models for multi-class."""
    return [
        ("rf_b400", RandomForestClassifier(
            n_estimators=400,
            max_depth=None,
            n_jobs=-1,
            class_weight='balanced',
            random_state=42,
        )),
        ("rf_b600", RandomForestClassifier(
            n_estimators=600,
            max_depth=None,
            n_jobs=-1,
            class_weight='balanced_subsample',
            random_state=42,
        )),
        ("hgb_lr005", HistGradientBoostingClassifier(
            learning_rate=0.05,
            max_depth=12,
            max_iter=200,
            class_weight='balanced',
            random_state=42,
        )),
        ("hgb_lr01", HistGradientBoostingClassifier(
            learning_rate=0.1,
            max_depth=10,
            max_iter=150,
            class_weight='balanced',
            random_state=42,
        )),
    ]


def train_and_evaluate(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    preprocessor: ColumnTransformer,
    categorical_cols: List[str],
    numeric_cols: List[str],
):
    """Train models and select best one."""
    best_model = None
    best_score = 0
    best_name = None
    best_pipeline = None
    
    for name, clf in model_candidates():
        logger.info(f"\n{'='*60}")
        logger.info(f"Training: {name}")
        logger.info(f"{'='*60}")
        
        pipeline = Pipeline([
            ('preprocessor', preprocessor),
            ('classifier', clf),
        ])
        
        pipeline.fit(X_train, y_train)
        
        # Validate
        y_val_pred = pipeline.predict(X_val)
        val_f1 = f1_score(y_val, y_val_pred, average='weighted', zero_division=0)
        
        logger.info(f"Validation F1 (weighted): {val_f1:.4f}")
        
        if val_f1 > best_score:
            best_score = val_f1
            best_model = clf
            best_name = name
            best_pipeline = pipeline
    
    # Evaluate on test set
    logger.info(f"\n{'='*60}")
    logger.info(f"BEST MODEL: {best_name}")
    logger.info(f"{'='*60}")
    
    y_test_pred = best_pipeline.predict(X_test)
    y_test_proba = best_pipeline.predict_proba(X_test) if hasattr(best_pipeline.named_steps['classifier'], 'predict_proba') else None
    
    acc = accuracy_score(y_test, y_test_pred)
    logger.info(f"Test Accuracy: {acc:.4f}")
    
    logger.info(f"\nClassification Report:\n{classification_report(y_test, y_test_pred, zero_division=0)}")
    
    cm = confusion_matrix(y_test, y_test_pred)
    logger.info(f"\nConfusion Matrix:\n{cm}")
    
    # Save results
    results = {
        'model_name': best_name,
        'test_accuracy': float(acc),
        'test_f1_weighted': float(f1_score(y_test, y_test_pred, average='weighted', zero_division=0)),
        'test_precision': float(precision_score(y_test, y_test_pred, average='weighted', zero_division=0)),
        'test_recall': float(recall_score(y_test, y_test_pred, average='weighted', zero_division=0)),
        'classes': best_pipeline.named_steps['classifier'].classes_.tolist(),
        'confusion_matrix': cm.tolist(),
        'classification_report': classification_report(y_test, y_test_pred, output_dict=True, zero_division=0),
    }
    
    return best_pipeline, results


def main():
    logger.info("Starting multi-class UNSW-NB15 model training...")
    
    # Load data
    df = load_datasets()
    X, y = prepare_data(df)
    
    # Build preprocessor
    preprocessor, categorical_cols, numeric_cols = build_preprocessor(df)
    
    # Split: 80% train+val, 20% test
    splitter = StratifiedShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_val_idx, test_idx = next(splitter.split(X, y))
    X_train_val, X_test = X.iloc[train_val_idx], X.iloc[test_idx]
    y_train_val, y_test = y.iloc[train_val_idx], y.iloc[test_idx]
    
    # Split train+val into train (80%) and val (20%)
    splitter2 = StratifiedShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, val_idx = next(splitter2.split(X_train_val, y_train_val))
    X_train, X_val = X_train_val.iloc[train_idx], X_train_val.iloc[val_idx]
    y_train, y_val = y_train_val.iloc[train_idx], y_train_val.iloc[val_idx]
    
    logger.info(f"Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")
    
    # Train
    pipeline, results = train_and_evaluate(
        X_train, y_train, X_val, y_val, X_test, y_test,
        preprocessor, categorical_cols, numeric_cols
    )
    
    # Save artifact
    artifact = {
        'model': pipeline,
        'feature_names': load_feature_names(),
        'categorical_cols': categorical_cols,
        'numeric_cols': numeric_cols,
    }
    
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)
    logger.info(f"Model saved to {MODEL_PATH}")
    
    # Save results
    results_json_path = PROJECT_ROOT / 'results' / 'results_multiclass.json'
    import json
    results_json_path.parent.mkdir(parents=True, exist_ok=True)
    with open(results_json_path, 'w') as f:
        json.dump(results, f, indent=2)
    logger.info(f"Results saved to {results_json_path}")


if __name__ == '__main__':
    main()
