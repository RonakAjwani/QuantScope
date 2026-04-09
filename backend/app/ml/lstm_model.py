"""
QuantScope — LSTM/GRU Sequence Model (PyTorch)
Recurrent neural network for multi-class signal classification.
"""

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report,
)


class LSTMNetwork(nn.Module):
    """LSTM/GRU network for sequence classification."""

    def __init__(
        self,
        input_size: int,
        hidden_size: int = 64,
        num_layers: int = 2,
        dropout: float = 0.2,
        num_classes: int = 3,
        use_gru: bool = False,
    ):
        super().__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers

        rnn_class = nn.GRU if use_gru else nn.LSTM
        self.rnn = rnn_class(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout if num_layers > 1 else 0,
            batch_first=True,
        )
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(hidden_size, num_classes)

    def forward(self, x):
        rnn_out, _ = self.rnn(x)
        # Take the last time step output
        last_out = rnn_out[:, -1, :]
        out = self.dropout(last_out)
        out = self.fc(out)
        return out


class LSTMSignalModel:
    """LSTM/GRU model wrapper for Buy/Hold/Sell classification."""

    def __init__(
        self,
        sequence_length: int = 20,
        hidden_size: int = 64,
        num_layers: int = 2,
        dropout: float = 0.2,
        learning_rate: float = 0.001,
        epochs: int = 50,
        batch_size: int = 32,
        use_gru: bool = False,
    ):
        self.sequence_length = sequence_length
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.dropout = dropout
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.batch_size = batch_size
        self.use_gru = use_gru

        self.scaler = StandardScaler()
        self.model = None
        self.is_fitted = False
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.training_history = []
        self.feature_names = None

    def _create_sequences(self, X: np.ndarray, y: np.ndarray = None):
        """Create windowed sequences from flat feature array."""
        sequences = []
        targets = []

        for i in range(len(X) - self.sequence_length):
            sequences.append(X[i:i + self.sequence_length])
            if y is not None:
                targets.append(y[i + self.sequence_length])

        X_seq = np.array(sequences)
        if y is not None:
            y_seq = np.array(targets)
            return X_seq, y_seq
        return X_seq

    def fit(self, X: np.ndarray, y: np.ndarray, feature_names: list[str] = None):
        self.feature_names = feature_names
        X_scaled = self.scaler.fit_transform(X)
        X_seq, y_seq = self._create_sequences(X_scaled, y)

        input_size = X_seq.shape[2]
        self.model = LSTMNetwork(
            input_size=input_size,
            hidden_size=self.hidden_size,
            num_layers=self.num_layers,
            dropout=self.dropout,
            num_classes=3,
            use_gru=self.use_gru,
        ).to(self.device)

        # Prepare data
        X_tensor = torch.FloatTensor(X_seq).to(self.device)
        y_tensor = torch.LongTensor(y_seq).to(self.device)

        dataset = TensorDataset(X_tensor, y_tensor)
        dataloader = DataLoader(dataset, batch_size=self.batch_size, shuffle=True)

        # Training
        criterion = nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=self.learning_rate)

        self.training_history = []
        self.model.train()
        for epoch in range(self.epochs):
            epoch_loss = 0.0
            correct = 0
            total = 0

            for batch_X, batch_y in dataloader:
                optimizer.zero_grad()
                outputs = self.model(batch_X)
                loss = criterion(outputs, batch_y)
                loss.backward()
                optimizer.step()

                epoch_loss += loss.item()
                _, predicted = torch.max(outputs, 1)
                total += batch_y.size(0)
                correct += (predicted == batch_y).sum().item()

            epoch_acc = correct / total if total > 0 else 0
            self.training_history.append({
                "epoch": epoch + 1,
                "loss": round(epoch_loss / len(dataloader), 6),
                "accuracy": round(epoch_acc, 4),
            })

        self.is_fitted = True
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        X_scaled = self.scaler.transform(X)
        X_seq = self._create_sequences(X_scaled)

        self.model.eval()
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X_seq).to(self.device)
            outputs = self.model(X_tensor)
            _, predicted = torch.max(outputs, 1)

        return predicted.cpu().numpy()

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        X_scaled = self.scaler.transform(X)
        X_seq = self._create_sequences(X_scaled)

        self.model.eval()
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X_seq).to(self.device)
            outputs = self.model(X_tensor)
            proba = torch.softmax(outputs, dim=1)

        return proba.cpu().numpy()

    def evaluate(self, X: np.ndarray, y_true: np.ndarray) -> dict:
        X_scaled = self.scaler.transform(X)
        X_seq, y_seq = self._create_sequences(X_scaled, y_true)

        self.model.eval()
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X_seq).to(self.device)
            outputs = self.model(X_tensor)
            _, y_pred = torch.max(outputs, 1)
            y_pred = y_pred.cpu().numpy()

        return {
            "accuracy": round(float(accuracy_score(y_seq, y_pred)), 4),
            "precision": round(float(precision_score(y_seq, y_pred, average="weighted", zero_division=0)), 4),
            "recall": round(float(recall_score(y_seq, y_pred, average="weighted", zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_seq, y_pred, average="weighted", zero_division=0)), 4),
            "confusion_matrix": confusion_matrix(y_seq, y_pred).tolist(),
            "classification_report": classification_report(y_seq, y_pred, output_dict=True, zero_division=0),
        }

    @property
    def model_name(self) -> str:
        return "GRU" if self.use_gru else "LSTM"
