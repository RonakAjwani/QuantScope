"""
QuantScope — Isolation Forest Anomaly Detection
Detects anomalous market behavior in price patterns and features.
"""

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


class AnomalyDetector:
    """Isolation Forest for detecting unusual market behavior."""

    def __init__(
        self,
        contamination: float = 0.05,
        n_estimators: int = 100,
        random_state: int = 42,
    ):
        self.model = IsolationForest(
            contamination=contamination,
            n_estimators=n_estimators,
            random_state=random_state,
        )
        self.scaler = StandardScaler()
        self.is_fitted = False
        self.feature_names = None

    def fit(self, X: np.ndarray, feature_names: list[str] = None):
        self.feature_names = feature_names
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled)
        self.is_fitted = True
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Returns: 1 = normal, -1 = anomaly."""
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)

    def score_samples(self, X: np.ndarray) -> np.ndarray:
        """Returns anomaly scores (lower = more anomalous)."""
        X_scaled = self.scaler.transform(X)
        return self.model.score_samples(X_scaled)

    def detect(self, X: np.ndarray) -> dict:
        """Full anomaly detection with scores and labels."""
        predictions = self.predict(X)
        scores = self.score_samples(X)

        anomaly_mask = predictions == -1
        anomaly_indices = np.where(anomaly_mask)[0]

        return {
            "total_samples": int(len(X)),
            "anomaly_count": int(anomaly_mask.sum()),
            "anomaly_pct": round(float(anomaly_mask.mean()) * 100, 2),
            "anomaly_indices": [int(i) for i in anomaly_indices],
            "scores": [round(float(s), 6) for s in scores],
            "labels": [int(p) for p in predictions],
            "score_threshold": round(float(np.percentile(scores, 5)), 6),
        }

    @property
    def model_name(self) -> str:
        return "Isolation Forest"
