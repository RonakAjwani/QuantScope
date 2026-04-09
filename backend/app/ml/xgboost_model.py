"""
QuantScope — XGBoost / LightGBM Model
Gradient boosting classifiers for signal classification with SHAP-style importance.
"""

import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report,
)
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier


class XGBoostSignalModel:
    """XGBoost / LightGBM classifier for Buy/Hold/Sell classification."""

    def __init__(
        self,
        n_estimators: int = 300,
        max_depth: int = 5,
        learning_rate: float = 0.05,
        use_lightgbm: bool = False,
    ):
        self.use_lightgbm = use_lightgbm
        self.scaler = StandardScaler()

        if use_lightgbm:
            self.model = LGBMClassifier(
                n_estimators=n_estimators,
                max_depth=max_depth,
                learning_rate=learning_rate,
                num_leaves=31,
                min_child_samples=20,      # prevents tiny leaf overfitting
                subsample=0.8,             # row subsampling per tree
                colsample_bytree=0.8,      # feature subsampling per tree
                reg_alpha=0.1,             # L1 regularization
                reg_lambda=1.0,            # L2 regularization
                class_weight="balanced",
                random_state=42,
                verbose=-1,
            )
        else:
            self.model = XGBClassifier(
                n_estimators=n_estimators,
                max_depth=max_depth,
                learning_rate=learning_rate,
                subsample=0.8,             # row subsampling — reduces overfitting
                colsample_bytree=0.8,      # feature subsampling
                min_child_weight=5,        # prevents noisy small splits
                gamma=0.1,                 # min loss reduction to make a split
                reg_alpha=0.1,             # L1 regularization
                reg_lambda=1.0,            # L2 regularization
                eval_metric="mlogloss",
                objective="multi:softprob",
                num_class=3,
                random_state=42,
            )

        self.is_fitted = False
        self.classes_ = None
        self.feature_names = None

    def fit(self, X: np.ndarray, y: np.ndarray, feature_names: list[str] = None):
        from sklearn.utils.class_weight import compute_sample_weight
        X_scaled = self.scaler.fit_transform(X)
        if self.use_lightgbm:
            self.model.fit(X_scaled, y)
        else:
            # XGBoost: pass sample weights to balance BUY/HOLD/SELL
            sample_weights = compute_sample_weight(class_weight="balanced", y=y)
            self.model.fit(X_scaled, y, sample_weight=sample_weights)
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

    def get_feature_importance(self) -> list[dict]:
        """Return feature importance from tree model."""
        if not self.is_fitted:
            return []

        importances = self.model.feature_importances_
        names = self.feature_names or [f"feature_{i}" for i in range(len(importances))]

        result = [
            {"feature": name, "importance": round(float(imp), 6)}
            for name, imp in zip(names, importances)
        ]
        result.sort(key=lambda x: x["importance"], reverse=True)
        return result

    @property
    def model_name(self) -> str:
        return "LightGBM" if self.use_lightgbm else "XGBoost"
