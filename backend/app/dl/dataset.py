"""Préparation des séquences textuelles pour le modèle de Deep Learning."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np
from torch.utils.data import Dataset

from app.dl.vocabulary import Vocabulary

MAX_TOKENS_DEFAULT = 200


@dataclass
class TextExample:
    """Exemple textuel : un client, ses tokens et son étiquette."""

    customer_id: str
    token_ids: list[int]
    label: int | None


def build_customer_documents(texts_by_customer: dict[str, list[tuple[str, str]]], max_tokens: int = MAX_TOKENS_DEFAULT) -> dict[str, str]:
    """Construit un document textuel par client.

    Voir ``text_cleaning.texts_to_document`` pour la stratégie de regroupement :
    concaténation chronologique puis troncature. Les ``texts_by_customer`` sont
    déjà triés par date croissante.
    """
    from app.dl.text_cleaning import texts_to_document

    return {
        customer_id: texts_to_document(texts, max_tokens=max_tokens)
        for customer_id, texts in texts_by_customer.items()
    }


def pad_sequences(sequences: Sequence[Sequence[int]], max_len: int, pad_id: int) -> np.ndarray:
    """Complète/tronque les séquences à une longueur fixe."""
    output = np.full((len(sequences), max_len), pad_id, dtype=np.int64)
    for row, sequence in enumerate(sequences):
        truncated = list(sequence)[:max_len]
        output[row, : len(truncated)] = truncated
    return output


class TextSequenceDataset(Dataset):
    """Jeu de données PyTorch pour la classification de séquences."""

    def __init__(self, examples: Sequence[TextExample], max_len: int, pad_id: int) -> None:
        self.examples = list(examples)
        self.max_len = max_len
        self.pad_id = pad_id

    def __len__(self) -> int:
        return len(self.examples)

    def __getitem__(self, index: int) -> tuple[Any, Any]:
        import torch

        example = self.examples[index]
        sequence = list(example.token_ids)[: self.max_len]
        padded = sequence + [self.pad_id] * (self.max_len - len(sequence))
        tensor = torch.tensor(padded, dtype=torch.long)
        label = -1 if example.label is None else int(example.label)
        return tensor, torch.tensor(label, dtype=torch.float32)


def documents_to_examples(
    documents: dict[str, str],
    vocabulary: Vocabulary,
    labels: dict[str, int | None] | None = None,
) -> list[TextExample]:
    """Convertit les documents en exemples encodés."""
    labels = labels or {}
    return [
        TextExample(
            customer_id=customer_id,
            token_ids=vocabulary.encode(document),
            label=labels.get(customer_id),
        )
        for customer_id, document in documents.items()
    ]
