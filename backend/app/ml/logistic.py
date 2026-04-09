"""
QuantScope — Logistic Regression Model
Multinomial Logistic Regression with L2 regularization for signal classification.
"""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report,
)


class LogisticSignalModel:
    """Logistic Regression for Buy/Hold/Sell classification."""

    def __init__(self, C: float = 1.0, max_iter: int = 1000):
        self.model = LogisticRegression(
            C=C,
            solver="lbfgs",
            max_iter=max_iter,
            class_weight="balanced",  # handles imbalanced BUY/HOLD/SELL distribution
            random_state=42,
        )
        self.scaler = StandardScaler()
        self.is_fitted = False
        self.classes_ = None
        self.feature_names = None

    def fit(self, X: np.ndarray, y: np.ndarray, feature_names: list[str] = None):
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled, y)
        self.is_fitted = True
        self.classes_ = self.model.classes_
        self.feature_names = feature_names
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)

    def evaluate(self, X: np.ndarray, y_true: np.ndarray) -> dict:
        y_pred = self.predict(X)
        y_proba = self.predict_proba(X)

        return {
            "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "precision": round(float(precision_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
            "recall": round(float(recall_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
            "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
            "classification_report": classification_report(y_true, y_pred, output_dict=True, zero_division=0),
        }

    def get_coefficients(self) -> dict:
        """Return model coefficients for interpretability."""
        if not self.is_fitted:
            return {}

        coefs = self.model.coef_
        names = self.feature_names or [f"feature_{i}" for i in range(coefs.shape[1])]
        label_map = {0: "sell", 1: "hold", 2: "buy"}

        result = {}
        for i, class_idx in enumerate(self.classes_):
            label = label_map.get(int(class_idx), str(class_idx))
            result[label] = {
                name: round(float(coefs[i, j]), 6)
                for j, name in enumerate(names)
            }
        return result

    @property
    def model_name(self) -> str:
        return "Logistic Regression"
