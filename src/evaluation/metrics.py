"""
Evaluation Metrics Module

Comprehensive evaluation of intrusion detection models including:
- Classification metrics (accuracy, precision, recall, F1)
- Confusion matrix analysis
- ROC and AUC curves
- Comparison with baselines
- Report generation
"""

import logging
import json
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path
from datetime import datetime

from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_curve, auc,
    precision_recall_curve, average_precision_score,
    matthews_corrcoef, cohen_kappa_score
)

logger = logging.getLogger(__name__)


class MetricsCalculator:
    """
    Calculate and store evaluation metrics for intrusion detection.
    """
    
    def __init__(self):
        """Initialize the metrics calculator."""
        self.metrics_history = []
        
    def compute_all_metrics(self, y_true: np.ndarray, 
                           y_pred: np.ndarray,
                           y_proba: Optional[np.ndarray] = None,
                           average: str = 'binary') -> Dict:
        """
        Compute all relevant classification metrics.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_proba: Predicted probabilities (optional)
            average: Averaging strategy for multi-class
            
        Returns:
            Dictionary of metrics
        """
        metrics = {
            'accuracy': float(accuracy_score(y_true, y_pred)),
            'precision': float(precision_score(y_true, y_pred, average=average, zero_division=0)),
            'recall': float(recall_score(y_true, y_pred, average=average, zero_division=0)),
            'f1_score': float(f1_score(y_true, y_pred, average=average, zero_division=0)),
            'specificity': self._compute_specificity(y_true, y_pred),
            'mcc': float(matthews_corrcoef(y_true, y_pred)),
            'cohen_kappa': float(cohen_kappa_score(y_true, y_pred))
        }
        
        # Add probability-based metrics if available
        if y_proba is not None:
            try:
                fpr, tpr, thresholds = roc_curve(y_true, y_proba)
                metrics['roc_auc'] = float(auc(fpr, tpr))
                metrics['fpr'] = fpr.tolist()
                metrics['tpr'] = tpr.tolist()
                metrics['roc_thresholds'] = thresholds.tolist()
                
                precision_curve, recall_curve, pr_thresholds = precision_recall_curve(y_true, y_proba)
                metrics['avg_precision'] = float(average_precision_score(y_true, y_proba))
                metrics['precision_curve'] = precision_curve.tolist()
                metrics['recall_curve'] = recall_curve.tolist()
            except Exception as e:
                logger.warning(f"Could not compute ROC/PR metrics: {e}")
        
        # Store in history
        self.metrics_history.append({
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics.copy()
        })
        
        return metrics
    
    def _compute_specificity(self, y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Compute specificity (true negative rate)."""
        cm = confusion_matrix(y_true, y_pred)
        if cm.shape == (2, 2):
            tn, fp, fn, tp = cm.ravel()
            return float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
        return 0.0
    
    def compute_confusion_matrix(self, y_true: np.ndarray, 
                                  y_pred: np.ndarray,
                                  labels: Optional[List] = None) -> Dict:
        """
        Compute confusion matrix with analysis.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            labels: Optional class labels
            
        Returns:
            Dictionary with confusion matrix and analysis
        """
        cm = confusion_matrix(y_true, y_pred, labels=labels)
        
        result = {
            'matrix': cm.tolist(),
            'labels': labels if labels else ['Normal', 'Attack']
        }
        
        if cm.shape == (2, 2):
            tn, fp, fn, tp = cm.ravel()
            result['true_negatives'] = int(tn)
            result['false_positives'] = int(fp)
            result['false_negatives'] = int(fn)
            result['true_positives'] = int(tp)
            result['false_positive_rate'] = float(fp / (fp + tn)) if (fp + tn) > 0 else 0
            result['false_negative_rate'] = float(fn / (fn + tp)) if (fn + tp) > 0 else 0
            result['detection_rate'] = float(tp / (tp + fn)) if (tp + fn) > 0 else 0
        
        return result
    
    def compute_per_class_metrics(self, y_true: np.ndarray,
                                   y_pred: np.ndarray,
                                   class_names: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Compute metrics for each class.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            class_names: Optional list of class names
            
        Returns:
            DataFrame with per-class metrics
        """
        report = classification_report(y_true, y_pred, output_dict=True)
        
        # Convert to DataFrame
        classes = [k for k in report.keys() if k not in ['accuracy', 'macro avg', 'weighted avg']]
        
        data = []
        for cls in classes:
            row = {
                'class': class_names[int(cls)] if class_names and cls.isdigit() else cls,
                'precision': report[cls]['precision'],
                'recall': report[cls]['recall'],
                'f1_score': report[cls]['f1-score'],
                'support': report[cls]['support']
            }
            data.append(row)
        
        return pd.DataFrame(data)
    
    def compare_models(self, results: Dict[str, Dict]) -> pd.DataFrame:
        """
        Compare metrics across multiple models.
        
        Args:
            results: Dictionary mapping model names to their metrics
            
        Returns:
            Comparison DataFrame
        """
        data = []
        for model_name, metrics in results.items():
            row = {'model': model_name}
            row.update({k: v for k, v in metrics.items() if isinstance(v, (int, float))})
            data.append(row)
        
        df = pd.DataFrame(data)
        
        # Sort by F1 score
        if 'f1_score' in df.columns:
            df = df.sort_values('f1_score', ascending=False)
        
        return df
    
    def get_best_threshold(self, y_true: np.ndarray,
                            y_proba: np.ndarray,
                            metric: str = 'f1') -> Tuple[float, Dict]:
        """
        Find the optimal classification threshold.
        
        Args:
            y_true: True labels
            y_proba: Predicted probabilities
            metric: Metric to optimize ('f1', 'precision', 'recall', 'accuracy')
            
        Returns:
            Tuple of (best_threshold, metrics_at_threshold)
        """
        thresholds = np.arange(0.1, 0.95, 0.05)
        best_threshold = 0.5
        best_score = 0
        best_metrics = {}
        
        for thresh in thresholds:
            y_pred = (y_proba >= thresh).astype(int)
            
            current_metrics = {
                'accuracy': accuracy_score(y_true, y_pred),
                'precision': precision_score(y_true, y_pred, zero_division=0),
                'recall': recall_score(y_true, y_pred, zero_division=0),
                'f1_score': f1_score(y_true, y_pred, zero_division=0)
            }
            
            if metric == 'f1':
                score = current_metrics['f1_score']
            elif metric == 'precision':
                score = current_metrics['precision']
            elif metric == 'recall':
                score = current_metrics['recall']
            else:
                score = current_metrics['accuracy']
            
            if score > best_score:
                best_score = score
                best_threshold = thresh
                best_metrics = current_metrics
        
        logger.info(f"Best threshold for {metric}: {best_threshold:.2f} (score: {best_score:.4f})")
        
        return float(best_threshold), best_metrics


class EvaluationReport:
    """
    Generate comprehensive evaluation reports.
    """
    
    def __init__(self, model_name: str = "Cyber Attack Detector"):
        """
        Initialize the report generator.
        
        Args:
            model_name: Name of the model being evaluated
        """
        self.model_name = model_name
        self.metrics_calc = MetricsCalculator()
        self.results = {}
        
    def generate_report(self, y_true: np.ndarray,
                        y_pred: np.ndarray,
                        y_proba: Optional[np.ndarray] = None,
                        attack_categories: Optional[np.ndarray] = None,
                        save_path: Optional[str] = None) -> Dict:
        """
        Generate a comprehensive evaluation report.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_proba: Predicted probabilities
            attack_categories: Optional attack category labels for detailed analysis
            save_path: Optional path to save the report
            
        Returns:
            Dictionary containing the full report
        """
        logger.info(f"Generating evaluation report for {self.model_name}...")
        
        report = {
            'model_name': self.model_name,
            'timestamp': datetime.now().isoformat(),
            'dataset_info': {
                'total_samples': len(y_true),
                'normal_samples': int(np.sum(y_true == 0)),
                'attack_samples': int(np.sum(y_true == 1)),
                'class_ratio': float(np.mean(y_true))
            }
        }
        
        # Overall metrics
        report['overall_metrics'] = self.metrics_calc.compute_all_metrics(
            y_true, y_pred, y_proba
        )
        
        # Confusion matrix
        report['confusion_matrix'] = self.metrics_calc.compute_confusion_matrix(
            y_true, y_pred
        )
        
        # Per-class metrics
        per_class = self.metrics_calc.compute_per_class_metrics(y_true, y_pred)
        report['per_class_metrics'] = per_class.to_dict('records')
        
        # Best threshold analysis
        if y_proba is not None:
            best_thresh, thresh_metrics = self.metrics_calc.get_best_threshold(
                y_true, y_proba
            )
            report['threshold_analysis'] = {
                'default_threshold': 0.5,
                'optimal_threshold': best_thresh,
                'metrics_at_optimal': thresh_metrics
            }
        
        # Attack category analysis (if available)
        if attack_categories is not None:
            report['attack_category_analysis'] = self._analyze_attack_categories(
                y_true, y_pred, attack_categories
            )
        
        # Summary statistics
        report['summary'] = self._generate_summary(report)
        
        self.results = report
        
        # Save if path provided
        if save_path:
            self.save_report(save_path)
        
        logger.info("Report generation complete")
        return report
    
    def _analyze_attack_categories(self, y_true: np.ndarray,
                                   y_pred: np.ndarray,
                                   categories: np.ndarray) -> Dict:
        """Analyze detection performance by attack category."""
        unique_categories = np.unique(categories)
        
        results = {}
        for cat in unique_categories:
            if cat == 'Normal':
                continue
                
            mask = categories == cat
            if np.sum(mask) == 0:
                continue
                
            cat_true = y_true[mask]
            cat_pred = y_pred[mask]
            
            results[cat] = {
                'total': int(np.sum(mask)),
                'detected': int(np.sum(cat_pred)),
                'detection_rate': float(np.mean(cat_pred)),
                'recall': float(recall_score(cat_true, cat_pred, zero_division=0))
            }
        
        return results
    
    def _generate_summary(self, report: Dict) -> Dict:
        """Generate a human-readable summary."""
        metrics = report['overall_metrics']
        cm = report['confusion_matrix']
        
        summary = {
            'accuracy_percentage': f"{metrics['accuracy'] * 100:.2f}%",
            'f1_score_percentage': f"{metrics['f1_score'] * 100:.2f}%",
            'false_positive_rate_percentage': f"{cm['false_positive_rate'] * 100:.2f}%",
            'detection_rate_percentage': f"{cm['detection_rate'] * 100:.2f}%",
        }
        
        # Add interpretation
        if metrics['f1_score'] >= 0.9:
            summary['performance_level'] = 'Excellent'
        elif metrics['f1_score'] >= 0.8:
            summary['performance_level'] = 'Good'
        elif metrics['f1_score'] >= 0.7:
            summary['performance_level'] = 'Satisfactory'
        else:
            summary['performance_level'] = 'Needs Improvement'
        
        if cm['false_positive_rate'] < 0.05:
            summary['false_positive_assessment'] = 'Very Low'
        elif cm['false_positive_rate'] < 0.15:
            summary['false_positive_assessment'] = 'Acceptable'
        else:
            summary['false_positive_assessment'] = 'High - May cause alert fatigue'
        
        return summary
    
    def save_report(self, path: str) -> None:
        """Save the report to a JSON file."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        logger.info(f"Report saved to {path}")
    
    def print_summary(self) -> None:
        """Print a summary to the console."""
        if not self.results:
            print("No report generated yet.")
            return
        
        print("\n" + "=" * 60)
        print(f"  Evaluation Report: {self.model_name}")
        print("=" * 60)
        
        metrics = self.results.get('overall_metrics', {})
        summary = self.results.get('summary', {})
        
        print(f"\n📊 Overall Performance:")
        print(f"   Accuracy:    {metrics.get('accuracy', 0):.4f}")
        print(f"   Precision:   {metrics.get('precision', 0):.4f}")
        print(f"   Recall:      {metrics.get('recall', 0):.4f}")
        print(f"   F1-Score:    {metrics.get('f1_score', 0):.4f}")
        
        if 'roc_auc' in metrics:
            print(f"   ROC-AUC:     {metrics.get('roc_auc', 0):.4f}")
        
        cm = self.results.get('confusion_matrix', {})
        print(f"\n🎯 Detection Statistics:")
        print(f"   True Positives:  {cm.get('true_positives', 'N/A')}")
        print(f"   True Negatives:  {cm.get('true_negatives', 'N/A')}")
        print(f"   False Positives: {cm.get('false_positives', 'N/A')}")
        print(f"   False Negatives: {cm.get('false_negatives', 'N/A')}")
        
        print(f"\n📈 Assessment:")
        print(f"   Performance Level:      {summary.get('performance_level', 'N/A')}")
        print(f"   False Positive Status:  {summary.get('false_positive_assessment', 'N/A')}")
        
        print("\n" + "=" * 60)


if __name__ == "__main__":
    # Test the evaluation module
    logging.basicConfig(level=logging.INFO)
    
    # Create sample predictions
    np.random.seed(42)
    n_samples = 1000
    
    y_true = np.random.randint(0, 2, n_samples)
    # Simulate predictions with some errors
    y_pred = y_true.copy()
    errors = np.random.choice(n_samples, size=100, replace=False)
    y_pred[errors] = 1 - y_pred[errors]
    
    y_proba = np.clip(y_true + np.random.randn(n_samples) * 0.3, 0, 1)
    
    # Test metrics calculator
    calc = MetricsCalculator()
    metrics = calc.compute_all_metrics(y_true, y_pred, y_proba)
    
    print("\nMetrics:")
    for k, v in metrics.items():
        if isinstance(v, float):
            print(f"  {k}: {v:.4f}")
    
    # Test report generator
    report_gen = EvaluationReport("Test Model")
    report = report_gen.generate_report(y_true, y_pred, y_proba)
    report_gen.print_summary()
