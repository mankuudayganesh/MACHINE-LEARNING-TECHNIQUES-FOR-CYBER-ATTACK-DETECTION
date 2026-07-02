"""
Visualization Module

Creates publication-quality visualizations for intrusion detection:
- Confusion matrices
- ROC curves
- Probability distributions
- Feature importance
- Bayesian Network structure
- Training history
- Attack distribution analysis
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import seaborn as sns

# Set style for publication-quality figures
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

logger = logging.getLogger(__name__)


class Visualizer:
    """
    Visualization utilities for intrusion detection analysis.
    """
    
    def __init__(self, output_dir: str = "results/figures",
                 figsize: Tuple[int, int] = (10, 8),
                 dpi: int = 150):
        """
        Initialize the visualizer.
        
        Args:
            output_dir: Directory to save figures
            figsize: Default figure size
            dpi: Resolution for saved figures
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.figsize = figsize
        self.dpi = dpi
        
        # Color palette
        self.colors = {
            'normal': '#2ecc71',  # Green
            'attack': '#e74c3c',  # Red
            'primary': '#3498db',  # Blue
            'secondary': '#9b59b6',  # Purple
            'warning': '#f39c12',  # Orange
        }
    
    def plot_confusion_matrix(self, cm: np.ndarray,
                              labels: List[str] = None,
                              title: str = "Confusion Matrix",
                              save_name: str = None,
                              normalize: bool = False) -> plt.Figure:
        """
        Plot confusion matrix as a heatmap.
        
        Args:
            cm: Confusion matrix array
            labels: Class labels
            title: Plot title
            save_name: Filename to save (optional)
            normalize: Whether to normalize values
            
        Returns:
            Matplotlib figure
        """
        labels = labels or ['Normal', 'Attack']
        
        if normalize:
            cm = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis]
            fmt = '.2%'
        else:
            fmt = 'd'
        
        fig, ax = plt.subplots(figsize=(8, 6))
        
        # Create heatmap
        sns.heatmap(cm, annot=True, fmt=fmt, cmap='Blues',
                   xticklabels=labels, yticklabels=labels,
                   ax=ax, cbar=True,
                   annot_kws={'size': 14, 'weight': 'bold'})
        
        ax.set_xlabel('Predicted Label', fontsize=12, fontweight='bold')
        ax.set_ylabel('True Label', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def plot_roc_curve(self, fpr: np.ndarray, tpr: np.ndarray,
                       auc_score: float,
                       title: str = "ROC Curve",
                       save_name: str = None,
                       compare_models: Dict = None) -> plt.Figure:
        """
        Plot ROC curve.
        
        Args:
            fpr: False positive rates
            tpr: True positive rates
            auc_score: Area under curve
            title: Plot title
            save_name: Filename to save
            compare_models: Optional dict of other models to compare
            
        Returns:
            Matplotlib figure
        """
        fig, ax = plt.subplots(figsize=(8, 8))
        
        # Plot main ROC curve
        ax.plot(fpr, tpr, color=self.colors['primary'],
                lw=2, label=f'Model (AUC = {auc_score:.3f})')
        
        # Plot comparison models if provided
        if compare_models:
            colors = plt.cm.tab10(np.linspace(0, 1, len(compare_models)))
            for i, (name, data) in enumerate(compare_models.items()):
                ax.plot(data['fpr'], data['tpr'], color=colors[i],
                       lw=2, alpha=0.7, label=f'{name} (AUC = {data["auc"]:.3f})')
        
        # Plot random classifier
        ax.plot([0, 1], [0, 1], color='gray', lw=1.5, linestyle='--',
                label='Random Classifier')
        
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel('False Positive Rate', fontsize=12, fontweight='bold')
        ax.set_ylabel('True Positive Rate', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend(loc='lower right', fontsize=10)
        ax.grid(True, alpha=0.3)
        
        # Add annotation for optimal point
        optimal_idx = np.argmax(tpr - fpr)
        ax.scatter(fpr[optimal_idx], tpr[optimal_idx], marker='o',
                  color=self.colors['warning'], s=100, zorder=5,
                  label=f'Optimal (FPR={fpr[optimal_idx]:.2f}, TPR={tpr[optimal_idx]:.2f})')
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def plot_precision_recall_curve(self, precision: np.ndarray,
                                   recall: np.ndarray,
                                   avg_precision: float,
                                   title: str = "Precision-Recall Curve",
                                   save_name: str = None) -> plt.Figure:
        """
        Plot Precision-Recall curve.
        
        Args:
            precision: Precision values
            recall: Recall values
            avg_precision: Average precision score
            title: Plot title
            save_name: Filename to save
            
        Returns:
            Matplotlib figure
        """
        fig, ax = plt.subplots(figsize=(8, 8))
        
        ax.plot(recall, precision, color=self.colors['secondary'],
                lw=2, label=f'AP = {avg_precision:.3f}')
        
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel('Recall', fontsize=12, fontweight='bold')
        ax.set_ylabel('Precision', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend(loc='lower left', fontsize=10)
        ax.grid(True, alpha=0.3)
        
        # Fill area under curve
        ax.fill_between(recall, precision, alpha=0.2, color=self.colors['secondary'])
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def plot_probability_distribution(self, y_true: np.ndarray,
                                      y_proba: np.ndarray,
                                      title: str = "Attack Probability Distribution",
                                      save_name: str = None) -> plt.Figure:
        """
        Plot distribution of predicted probabilities.
        
        Args:
            y_true: True labels
            y_proba: Predicted probabilities
            title: Plot title
            save_name: Filename to save
            
        Returns:
            Matplotlib figure
        """
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Separate probabilities by true class
        normal_proba = y_proba[y_true == 0]
        attack_proba = y_proba[y_true == 1]
        
        # Plot distributions
        bins = np.linspace(0, 1, 50)
        
        ax.hist(normal_proba, bins=bins, alpha=0.7, color=self.colors['normal'],
                label=f'Normal (n={len(normal_proba)})', density=True, edgecolor='white')
        ax.hist(attack_proba, bins=bins, alpha=0.7, color=self.colors['attack'],
                label=f'Attack (n={len(attack_proba)})', density=True, edgecolor='white')
        
        # Add threshold line
        ax.axvline(x=0.5, color='black', linestyle='--', lw=2, label='Threshold (0.5)')
        
        ax.set_xlabel('Predicted Attack Probability', fontsize=12, fontweight='bold')
        ax.set_ylabel('Density', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def plot_feature_importance(self, feature_names: List[str],
                                 importance_scores: np.ndarray,
                                 top_n: int = 20,
                                 title: str = "Feature Importance",
                                 save_name: str = None) -> plt.Figure:
        """
        Plot feature importance bar chart.
        
        Args:
            feature_names: Names of features
            importance_scores: Importance scores
            top_n: Number of top features to show
            title: Plot title
            save_name: Filename to save
            
        Returns:
            Matplotlib figure
        """
        # Sort by importance
        indices = np.argsort(importance_scores)[::-1][:top_n]
        
        top_features = [feature_names[i] for i in indices]
        top_scores = importance_scores[indices]
        
        fig, ax = plt.subplots(figsize=(10, max(6, top_n * 0.3)))
        
        # Create horizontal bar chart
        colors = plt.cm.RdYlBu_r(np.linspace(0.2, 0.8, len(top_features)))
        bars = ax.barh(range(len(top_features)), top_scores, color=colors)
        
        ax.set_yticks(range(len(top_features)))
        ax.set_yticklabels(top_features, fontsize=10)
        ax.invert_yaxis()
        
        ax.set_xlabel('Importance Score', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='x')
        
        # Add value labels
        for bar, score in zip(bars, top_scores):
            ax.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height()/2,
                   f'{score:.3f}', va='center', fontsize=9)
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def plot_attack_distribution(self, categories: np.ndarray,
                                 title: str = "Attack Type Distribution",
                                 save_name: str = None) -> plt.Figure:
        """
        Plot distribution of attack categories.
        
        Args:
            categories: Array of attack category labels
            title: Plot title
            save_name: Filename to save
            
        Returns:
            Matplotlib figure
        """
        unique, counts = np.unique(categories, return_counts=True)
        
        # Sort by count
        indices = np.argsort(counts)[::-1]
        unique = unique[indices]
        counts = counts[indices]
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # Bar chart
        colors = plt.cm.Set3(np.linspace(0, 1, len(unique)))
        axes[0].bar(range(len(unique)), counts, color=colors, edgecolor='white')
        axes[0].set_xticks(range(len(unique)))
        axes[0].set_xticklabels(unique, rotation=45, ha='right', fontsize=10)
        axes[0].set_ylabel('Count', fontsize=12, fontweight='bold')
        axes[0].set_title('Attack Counts', fontsize=12, fontweight='bold')
        axes[0].grid(True, alpha=0.3, axis='y')
        
        # Pie chart
        axes[1].pie(counts, labels=unique, autopct='%1.1f%%',
                   colors=colors, startangle=90)
        axes[1].set_title('Attack Proportions', fontsize=12, fontweight='bold')
        
        fig.suptitle(title, fontsize=14, fontweight='bold', y=1.02)
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def plot_metrics_comparison(self, results: Dict[str, Dict],
                                metrics: List[str] = None,
                                title: str = "Model Comparison",
                                save_name: str = None) -> plt.Figure:
        """
        Plot comparison of metrics across models.
        
        Args:
            results: Dictionary mapping model names to their metrics
            metrics: List of metrics to compare
            title: Plot title
            save_name: Filename to save
            
        Returns:
            Matplotlib figure
        """
        metrics = metrics or ['accuracy', 'precision', 'recall', 'f1_score']
        
        model_names = list(results.keys())
        n_models = len(model_names)
        n_metrics = len(metrics)
        
        fig, ax = plt.subplots(figsize=(max(10, n_models * 2), 6))
        
        x = np.arange(n_models)
        width = 0.8 / n_metrics
        
        colors = plt.cm.Set2(np.linspace(0, 1, n_metrics))
        
        for i, metric in enumerate(metrics):
            values = [results[m].get(metric, 0) for m in model_names]
            offset = (i - n_metrics/2 + 0.5) * width
            bars = ax.bar(x + offset, values, width, label=metric.replace('_', ' ').title(),
                         color=colors[i], edgecolor='white')
            
            # Add value labels
            for bar, val in zip(bars, values):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                       f'{val:.3f}', ha='center', va='bottom', fontsize=8, rotation=45)
        
        ax.set_ylabel('Score', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(model_names, fontsize=11)
        ax.legend(loc='upper right', fontsize=10)
        ax.set_ylim(0, 1.15)
        ax.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def plot_bayesian_network_structure(self, edges: List[Tuple[str, str]],
                                        node_colors: Dict[str, str] = None,
                                        title: str = "Bayesian Network Structure",
                                        save_name: str = None) -> plt.Figure:
        """
        Plot the Bayesian Network DAG structure.
        
        Args:
            edges: List of (parent, child) edges
            node_colors: Optional dict mapping nodes to colors
            title: Plot title
            save_name: Filename to save
            
        Returns:
            Matplotlib figure
        """
        try:
            import networkx as nx
        except ImportError:
            logger.warning("networkx not installed, cannot plot BN structure")
            return None
        
        fig, ax = plt.subplots(figsize=(12, 10))
        
        # Create graph
        G = nx.DiGraph(edges)
        
        # Layout
        try:
            pos = nx.spring_layout(G, k=2, iterations=50, seed=42)
        except:
            pos = nx.circular_layout(G)
        
        # Node colors
        if node_colors is None:
            node_colors = {node: self.colors['primary'] for node in G.nodes()}
        
        colors = [node_colors.get(node, self.colors['primary']) for node in G.nodes()]
        
        # Draw
        nx.draw_networkx_nodes(G, pos, node_color=colors, node_size=1500,
                              alpha=0.8, ax=ax)
        nx.draw_networkx_labels(G, pos, font_size=8, font_weight='bold', ax=ax)
        nx.draw_networkx_edges(G, pos, edge_color='gray', arrows=True,
                              arrowsize=20, alpha=0.6, ax=ax,
                              connectionstyle='arc3,rad=0.1')
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.axis('off')
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def plot_training_history(self, history: Dict[str, List],
                              title: str = "Training History",
                              save_name: str = None) -> plt.Figure:
        """
        Plot training history metrics.
        
        Args:
            history: Dictionary with metric names as keys and lists of values
            title: Plot title
            save_name: Filename to save
            
        Returns:
            Matplotlib figure
        """
        n_metrics = len(history)
        fig, axes = plt.subplots(1, n_metrics, figsize=(5 * n_metrics, 4))
        
        if n_metrics == 1:
            axes = [axes]
        
        colors = plt.cm.Set1(np.linspace(0, 1, n_metrics))
        
        for i, (metric, values) in enumerate(history.items()):
            axes[i].plot(values, color=colors[i], lw=2, marker='o', markersize=4)
            axes[i].set_xlabel('Epoch', fontsize=11, fontweight='bold')
            axes[i].set_ylabel(metric.replace('_', ' ').title(), fontsize=11, fontweight='bold')
            axes[i].set_title(f'{metric.replace("_", " ").title()}', fontsize=12)
            axes[i].grid(True, alpha=0.3)
        
        fig.suptitle(title, fontsize=14, fontweight='bold', y=1.02)
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def create_summary_dashboard(self, y_true: np.ndarray,
                                 y_pred: np.ndarray,
                                 y_proba: np.ndarray,
                                 cm: np.ndarray,
                                 fpr: np.ndarray,
                                 tpr: np.ndarray,
                                 auc_score: float,
                                 save_name: str = "summary_dashboard") -> plt.Figure:
        """
        Create a comprehensive summary dashboard.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_proba: Predicted probabilities
            cm: Confusion matrix
            fpr: False positive rates
            tpr: True positive rates
            auc_score: AUC score
            save_name: Filename to save
            
        Returns:
            Matplotlib figure
        """
        fig = plt.figure(figsize=(16, 12))
        
        # Grid layout
        gs = fig.add_gridspec(2, 3, hspace=0.3, wspace=0.3)
        
        # 1. Confusion Matrix
        ax1 = fig.add_subplot(gs[0, 0])
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                   xticklabels=['Normal', 'Attack'],
                   yticklabels=['Normal', 'Attack'], ax=ax1)
        ax1.set_title('Confusion Matrix', fontweight='bold')
        ax1.set_xlabel('Predicted')
        ax1.set_ylabel('Actual')
        
        # 2. ROC Curve
        ax2 = fig.add_subplot(gs[0, 1])
        ax2.plot(fpr, tpr, color=self.colors['primary'], lw=2,
                label=f'AUC = {auc_score:.3f}')
        ax2.plot([0, 1], [0, 1], 'k--', lw=1)
        ax2.set_xlim([0, 1])
        ax2.set_ylim([0, 1.05])
        ax2.set_xlabel('False Positive Rate')
        ax2.set_ylabel('True Positive Rate')
        ax2.set_title('ROC Curve', fontweight='bold')
        ax2.legend(loc='lower right')
        ax2.grid(True, alpha=0.3)
        
        # 3. Probability Distribution
        ax3 = fig.add_subplot(gs[0, 2])
        normal_proba = y_proba[y_true == 0]
        attack_proba = y_proba[y_true == 1]
        ax3.hist(normal_proba, bins=30, alpha=0.7, color=self.colors['normal'],
                label='Normal', density=True)
        ax3.hist(attack_proba, bins=30, alpha=0.7, color=self.colors['attack'],
                label='Attack', density=True)
        ax3.axvline(0.5, color='black', linestyle='--', label='Threshold')
        ax3.set_xlabel('Attack Probability')
        ax3.set_ylabel('Density')
        ax3.set_title('Probability Distribution', fontweight='bold')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 4. Metrics Summary
        ax4 = fig.add_subplot(gs[1, 0])
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
        metrics = {
            'Accuracy': accuracy_score(y_true, y_pred),
            'Precision': precision_score(y_true, y_pred, zero_division=0),
            'Recall': recall_score(y_true, y_pred, zero_division=0),
            'F1 Score': f1_score(y_true, y_pred, zero_division=0),
            'AUC': auc_score
        }
        colors = [self.colors['primary']] * len(metrics)
        ax4.barh(list(metrics.keys()), list(metrics.values()), color=colors)
        ax4.set_xlim([0, 1])
        ax4.set_xlabel('Score')
        ax4.set_title('Performance Metrics', fontweight='bold')
        for i, (k, v) in enumerate(metrics.items()):
            ax4.text(v + 0.02, i, f'{v:.3f}', va='center', fontsize=10)
        ax4.grid(True, alpha=0.3, axis='x')
        
        # 5. Class Distribution
        ax5 = fig.add_subplot(gs[1, 1])
        class_counts = [np.sum(y_true == 0), np.sum(y_true == 1)]
        ax5.pie(class_counts, labels=['Normal', 'Attack'],
               colors=[self.colors['normal'], self.colors['attack']],
               autopct='%1.1f%%', startangle=90)
        ax5.set_title('Class Distribution', fontweight='bold')
        
        # 6. Detection Statistics
        ax6 = fig.add_subplot(gs[1, 2])
        tn, fp, fn, tp = cm.ravel()
        stats = {
            'True Positives': tp,
            'True Negatives': tn,
            'False Positives': fp,
            'False Negatives': fn
        }
        bar_colors = [self.colors['normal'], self.colors['normal'],
                     self.colors['warning'], self.colors['attack']]
        ax6.bar(stats.keys(), stats.values(), color=bar_colors)
        ax6.set_ylabel('Count')
        ax6.set_title('Detection Statistics', fontweight='bold')
        plt.setp(ax6.get_xticklabels(), rotation=45, ha='right')
        ax6.grid(True, alpha=0.3, axis='y')
        
        fig.suptitle('Intrusion Detection System - Evaluation Dashboard',
                    fontsize=16, fontweight='bold', y=1.02)
        
        plt.tight_layout()
        
        if save_name:
            self._save_figure(fig, save_name)
        
        return fig
    
    def _save_figure(self, fig: plt.Figure, name: str) -> None:
        """Save figure to file."""
        # Add extension if not present
        if not any(name.endswith(ext) for ext in ['.png', '.jpg', '.pdf', '.svg']):
            name = f"{name}.png"
        
        path = self.output_dir / name
        fig.savefig(path, dpi=self.dpi, bbox_inches='tight',
                   facecolor='white', edgecolor='none')
        logger.info(f"Figure saved to {path}")
    
    def close_all(self) -> None:
        """Close all open figures."""
        plt.close('all')


if __name__ == "__main__":
    # Test the visualizer
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    np.random.seed(42)
    n_samples = 1000
    
    y_true = np.random.randint(0, 2, n_samples)
    y_pred = y_true.copy()
    errors = np.random.choice(n_samples, size=100, replace=False)
    y_pred[errors] = 1 - y_pred[errors]
    y_proba = np.clip(y_true + np.random.randn(n_samples) * 0.3, 0, 1)
    
    from sklearn.metrics import confusion_matrix, roc_curve, auc
    cm = confusion_matrix(y_true, y_pred)
    fpr, tpr, _ = roc_curve(y_true, y_proba)
    auc_score = auc(fpr, tpr)
    
    # Create visualizer
    viz = Visualizer(output_dir="results/figures")
    
    # Test plots
    viz.plot_confusion_matrix(cm, save_name="test_confusion_matrix")
    viz.plot_roc_curve(fpr, tpr, auc_score, save_name="test_roc_curve")
    viz.plot_probability_distribution(y_true, y_proba, save_name="test_prob_dist")
    
    # Test dashboard
    viz.create_summary_dashboard(y_true, y_pred, y_proba, cm, fpr, tpr, auc_score,
                                save_name="test_dashboard")
    
    print("Test visualizations created in results/figures/")
    
    viz.close_all()
