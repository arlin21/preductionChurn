"""Architecture du modèle de Deep Learning : BiLSTM avec attention.

Choix d'architecture
--------------------
Les textes du projet sont majoritairement **en français**, le volume de
données est **faible à modéré** et les ressources de calcul sont **limitées**
(pas de GPU garanti). Dans ce contexte, un BiLSTM entraîné de bout en bout avec
plongements de mots appris est préférable à un Transformer préentraîné :

* un Transformer préentraîné exigerait beaucoup plus de données et de temps de
  calcul pour être correctement affiné et risque fortement le surapprentissage ;
* un BiLSTM reste compétitif sur de petits corpus, s'entraîne rapidement et
  produit des attributions de tokens fiables.

La variante Transformer préentraîné (Hugging Face) n'est donc pas retenue pour
cette itération ; elle constitue une extension identifiée et documentée dans le
README.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class BiLSTMClassifier(nn.Module):
    """Classifieur de séquences : Embedding -> BiLSTM -> Attention -> Dense."""

    def __init__(
        self,
        vocab_size: int,
        embedding_dim: int = 128,
        hidden_dim: int = 128,
        num_layers: int = 2,
        dropout: float = 0.4,
        pad_id: int = 0,
    ) -> None:
        super().__init__()
        self.pad_id = pad_id
        self.embedding = nn.Embedding(vocab_size, embedding_dim, padding_idx=pad_id)
        self.dropout = nn.Dropout(dropout)
        self.lstm = nn.LSTM(
            input_size=embedding_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        # Attention additive : pondère les étapes temporelles utiles.
        self.attention = nn.Linear(hidden_dim * 2, 1, bias=False)
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1),
        )

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        mask = (token_ids != self.pad_id).float()
        embedded = self.dropout(self.embedding(token_ids))
        outputs, _ = self.lstm(embedded)
        scores = self.attention(outputs).squeeze(-1)
        scores = scores.masked_fill(mask == 0, -1e9)
        weights = F.softmax(scores, dim=1)
        pooled = torch.bmm(weights.unsqueeze(1), outputs).squeeze(1)
        logits = self.classifier(pooled).squeeze(-1)
        return logits

    def forward_with_weights(self, token_ids: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Retourne également les poids d'attention (utilisés pour l'explicabilité)."""
        mask = (token_ids != self.pad_id).float()
        embedded = self.dropout(self.embedding(token_ids))
        outputs, _ = self.lstm(embedded)
        scores = self.attention(outputs).squeeze(-1)
        scores = scores.masked_fill(mask == 0, -1e9)
        weights = F.softmax(scores, dim=1)
        pooled = torch.bmm(weights.unsqueeze(1), outputs).squeeze(1)
        logits = self.classifier(pooled).squeeze(-1)
        return logits, weights
