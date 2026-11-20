"""Vocabulaire appris sur les textes d'entraînement (modèle DL)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Iterable

PAD_TOKEN = "<pad>"
UNK_TOKEN = "<unk>"


class Vocabulary:
    """Vocabulaire token -> identifiant, appris uniquement sur l'entraînement."""

    def __init__(self, token_to_id: dict[str, int] | None = None) -> None:
        self.token_to_id: dict[str, int] = token_to_id or {
            PAD_TOKEN: 0,
            UNK_TOKEN: 1,
        }
        self.id_to_token: dict[int, str] = {index: token for token, index in self.token_to_id.items()}

    def __len__(self) -> int:
        return len(self.token_to_id)

    @property
    def pad_id(self) -> int:
        return self.token_to_id[PAD_TOKEN]

    @property
    def unk_id(self) -> int:
        return self.token_to_id[UNK_TOKEN]

    @classmethod
    def build(
        cls,
        documents: Iterable[str],
        max_vocab_size: int = 20000,
        min_frequency: int = 1,
    ) -> "Vocabulary":
        """Construit le vocabulaire à partir des documents d'entraînement."""
        counter: Counter[str] = Counter()
        for document in documents:
            counter.update(document.split())

        most_common = [
            token
            for token, frequency in counter.most_common(max_vocab_size)
            if frequency >= min_frequency
        ]
        token_to_id = {PAD_TOKEN: 0, UNK_TOKEN: 1}
        for index, token in enumerate(most_common, start=2):
            token_to_id[token] = index
        return cls(token_to_id)

    def encode(self, document: str) -> list[int]:
        return [self.token_to_id.get(token, self.unk_id) for token in document.split()]

    def to_dict(self) -> dict[str, int]:
        return dict(self.token_to_id)

    def save(self, path: str | Path) -> Path:
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(json.dumps(self.to_dict(), ensure_ascii=False), encoding="utf-8")
        return file_path

    @classmethod
    def load(cls, path: str | Path) -> "Vocabulary":
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Vocabulaire introuvable : {file_path}")
        data = json.loads(file_path.read_text(encoding="utf-8"))
        return cls({str(token): int(index) for token, index in data.items()})
