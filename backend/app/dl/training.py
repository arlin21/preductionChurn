"""Entraînement du modèle de Deep Learning sur les textes clients."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Sequence

import numpy as np
import torch
import torch.nn as nn
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader

from app.core.metrics import classification_metrics
from app.core.resources import directory_size_bytes, measure_resources
from app.dl.artifacts import save_artifact, save_vocabulary
from app.dl.dataset import (
    MAX_TOKENS_DEFAULT,
    TextExample,
    TextSequenceDataset,
    documents_to_examples,
    pad_sequences,
)
from app.dl.model import BiLSTMClassifier
from app.dl.text_cleaning import TEXT_CLEANING_DESCRIPTION
from app.dl.vocabulary import Vocabulary

DEFAULT_DL_HYPERPARAMETERS: dict[str, Any] = {
    "embedding_dim": 128,
    "hidden_dim": 128,
    "num_layers": 2,
    "dropout": 0.4,
    "batch_size": 32,
    "epochs": 12,
    "learning_rate": 1e-3,
    "weight_decay": 1e-5,
    "patience": 4,
}


@dataclass
class DLTrainingResult:
    algorithm: str
    version: str
    metrics: dict[str, Any]
    train_metrics: dict[str, Any]
    validation_metrics: dict[str, Any]
    test_metrics: dict[str, Any]
    training_time: float
    inference_time: float
    memory_usage: float
    model_path: str
    model_size_bytes: int | None
    customer_ids: dict[str, list[str]]
    oof_probabilities: dict[str, float] = field(default_factory=dict)
    hyperparameters: dict[str, Any] = field(default_factory=dict)
    text_summary: dict[str, Any] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)


def _set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def _split_examples(
    examples: Sequence[TextExample], test_size: float, validation_size: float, random_state: int
) -> dict[str, list[TextExample]]:
    labels = np.array([int(example.label) for example in examples])
    stratify = labels if len(np.unique(labels)) > 1 and min(np.bincount(labels)) >= 2 else None

    train_val, test = train_test_split(
        list(examples), test_size=test_size, random_state=random_state, stratify=stratify
    )
    if validation_size and validation_size > 0 and len(train_val) > 4:
        relative_val = min(max(validation_size / (1.0 - test_size), 0.05), 0.5)
        train_labels = np.array([int(example.label) for example in train_val])
        stratify_tv = (
            train_labels
            if len(np.unique(train_labels)) > 1 and min(np.bincount(train_labels)) >= 2
            else None
        )
        train, validation = train_test_split(
            train_val, test_size=relative_val, random_state=random_state, stratify=stratify_tv
        )
    else:
        train, validation = train_val, []
    return {"train": list(train), "validation": list(validation), "test": list(test)}


def _max_sequence_length(documents: Sequence[str], vocabulary: Vocabulary) -> int:
    lengths = [len(vocabulary.encode(document)) for document in documents]
    if not lengths:
        return 32
    percentile = int(np.percentile(lengths, 95)) if len(lengths) > 5 else max(lengths)
    return int(min(max(percentile, 16), MAX_TOKENS_DEFAULT))


def _build_model(vocab_size: int, hyperparameters: dict[str, Any], pad_id: int) -> BiLSTMClassifier:
    return BiLSTMClassifier(
        vocab_size=vocab_size,
        embedding_dim=int(hyperparameters["embedding_dim"]),
        hidden_dim=int(hyperparameters["hidden_dim"]),
        num_layers=int(hyperparameters["num_layers"]),
        dropout=float(hyperparameters["dropout"]),
        pad_id=pad_id,
    )


def _predict_probabilities(
    model: BiLSTMClassifier, token_ids: np.ndarray, batch_size: int = 128
) -> np.ndarray:
    model.eval()
    probabilities: list[np.ndarray] = []
    with torch.no_grad():
        for start in range(0, len(token_ids), batch_size):
            batch = torch.tensor(token_ids[start : start + batch_size], dtype=torch.long)
            logits = model(batch)
            probabilities.append(torch.sigmoid(logits).cpu().numpy())
    if not probabilities:
        return np.array([])
    return np.concatenate(probabilities)


def _as_probability_dict(
    examples: Sequence[TextExample], probabilities: np.ndarray
) -> dict[str, float]:
    """Convertit un vecteur de probabilités en dictionnaire client -> probabilité."""
    return {
        example.customer_id: float(probability)
        for example, probability in zip(examples, probabilities)
    }


def _fit_model(
    model: BiLSTMClassifier,
    train_examples: Sequence[TextExample],
    validation_examples: Sequence[TextExample],
    max_len: int,
    pad_id: int,
    hyperparameters: dict[str, Any],
    device: torch.device,
) -> tuple[BiLSTMClassifier, list[dict[str, Any]]]:
    train_dataset = TextSequenceDataset(train_examples, max_len, pad_id)
    train_loader = DataLoader(
        train_dataset,
        batch_size=int(hyperparameters["batch_size"]),
        shuffle=True,
    )

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=float(hyperparameters["learning_rate"]),
        weight_decay=float(hyperparameters["weight_decay"]),
    )

    # Gestion du déséquilibre des classes via le poids de la classe positive.
    labels = np.array([int(example.label) for example in train_examples])
    positives = int(labels.sum())
    negatives = int(len(labels) - positives)
    pos_weight = torch.tensor(
        [max(negatives / positives, 1.0) if positives > 0 else 1.0], dtype=torch.float32
    ).to(device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)

    validation_token_ids = pad_sequences(
        [example.token_ids for example in validation_examples], max_len, pad_id
    )
    validation_labels = np.array([int(example.label) for example in validation_examples])

    best_state = {key: value.detach().clone() for key, value in model.state_dict().items()}
    best_score = -1.0
    history: list[dict[str, Any]] = []
    patience = int(hyperparameters["patience"])
    epochs_without_improvement = 0

    for epoch in range(1, int(hyperparameters["epochs"]) + 1):
        model.train()
        epoch_loss = 0.0
        for batch_tokens, batch_labels in train_loader:
            batch_tokens = batch_tokens.to(device)
            batch_labels = batch_labels.to(device)
            optimizer.zero_grad()
            logits = model(batch_tokens)
            loss = criterion(logits, batch_labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()
            epoch_loss += float(loss.item()) * len(batch_tokens)

        train_loss = epoch_loss / max(len(train_dataset), 1)

        if len(validation_examples):
            probabilities = _predict_probabilities(model, validation_token_ids)
            metrics = classification_metrics(validation_labels, probabilities)
            score = metrics.get("f1_score") or 0.0
            history.append(
                {"epoch": epoch, "train_loss": round(train_loss, 5), "val_f1": score,
                 "val_loss": None}
            )
            if score >= best_score:
                best_score = score
                best_state = {key: value.detach().clone() for key, value in model.state_dict().items()}
                epochs_without_improvement = 0
            else:
                epochs_without_improvement += 1
        else:
            history.append({"epoch": epoch, "train_loss": round(train_loss, 5)})
            best_state = {key: value.detach().clone() for key, value in model.state_dict().items()}
            epochs_without_improvement += 1

        if epochs_without_improvement >= patience:
            break

    model.load_state_dict(best_state)
    return model, history


def train_dl_model(
    text_records: Sequence[tuple[str, str, int | None]],
    algorithm: str = "bilstm",
    version: str = "v1",
    test_size: float = 0.2,
    validation_size: float = 0.1,
    random_state: int = 42,
    hyperparameters: dict[str, Any] | None = None,
    compute_oof: bool = True,
    vocab_max_size: int = 20000,
) -> DLTrainingResult:
    """Entraîne un modèle DL sur les textes et retourne le résultat complet.

    Paramètres
    ----------
    text_records : séquence de tuples ``(customer_id, document, label)`` où
        ``document`` est le texte regroupé au niveau du client.
    """
    if algorithm not in ("bilstm", "auto"):
        raise ValueError(
            "Seule l'architecture BiLSTM est implémentée pour l'entraînement direct. "
            "Valeur attendue : « bilstm » (ou « auto »)."
        )

    hyperparameters = {**DEFAULT_DL_HYPERPARAMETERS, **(hyperparameters or {})}
    _set_seed(random_state)
    device = torch.device("cpu")

    labeled = [(cid, doc, int(label)) for cid, doc, label in text_records if label is not None]
    if len(labeled) < 20:
        raise ValueError(
            f"Données textuelles étiquetées insuffisantes : {len(labeled)} client(s). "
            "Au moins 20 clients étiquetés sont nécessaires pour entraîner le modèle DL."
        )

    documents = {cid: doc for cid, doc, _ in labeled}
    labels = {cid: label for cid, _, label in labeled}
    if len(set(labels.values())) < 2:
        raise ValueError(
            "Les textes étiquetés ne contiennent qu'une seule classe : entraînement impossible."
        )

    # Le découpage se fait au niveau du client, avant toute construction du vocabulaire.
    splits = _split_examples(
        [TextExample(cid, [], label) for cid, label in labels.items()],
        test_size,
        validation_size,
        random_state,
    )

    train_documents = [documents[example.customer_id] for example in splits["train"]]
    vocabulary = Vocabulary.build(
        train_documents, max_vocab_size=vocab_max_size, min_frequency=1
    )
    max_len = _max_sequence_length(train_documents, vocabulary)

    examples_by_split = {
        name: documents_to_examples(
            {example.customer_id: documents[example.customer_id] for example in split},
            vocabulary,
            labels,
        )
        for name, split in splits.items()
    }

    model = _build_model(len(vocabulary), hyperparameters, vocabulary.pad_id).to(device)

    resources: dict[str, Any] = {}
    with measure_resources() as resources:
        model, history = _fit_model(
            model,
            examples_by_split["train"],
            examples_by_split["validation"],
            max_len,
            vocabulary.pad_id,
            hyperparameters,
            device,
        )

    def probabilities_for(split_name: str) -> np.ndarray:
        split_examples = examples_by_split[split_name]
        if not split_examples:
            return np.array([])
        token_ids = pad_sequences(
            [example.token_ids for example in split_examples], max_len, vocabulary.pad_id
        )
        return _predict_probabilities(model, token_ids)

    inference_resources: dict[str, Any] = {}
    with measure_resources() as inference_resources:
        test_probabilities = probabilities_for("test")

    train_probabilities = probabilities_for("train")
    validation_probabilities = probabilities_for("validation")

    y_train = np.array([int(e.label) for e in examples_by_split["train"]])
    y_validation = np.array([int(e.label) for e in examples_by_split["validation"]])
    y_test = np.array([int(e.label) for e in examples_by_split["test"]])

    train_metrics = classification_metrics(y_train, train_probabilities)
    validation_metrics = (
        classification_metrics(y_validation, validation_probabilities)
        if len(y_validation)
        else {}
    )
    test_metrics = classification_metrics(y_test, test_probabilities)

    # Probabilités hors échantillon (out-of-fold) pour le stacking de la fusion
    oof: dict[str, float] = {}
    if compute_oof:
        oof = _out_of_fold_probabilities(
            examples_by_split["train"], documents, labels, hyperparameters, max_len, random_state
        )

    payload = {
        "kind": "dl",
        "algorithm": "bilstm",
        "version": version,
        "vocab_size": len(vocabulary),
        "max_len": max_len,
        "pad_id": vocabulary.pad_id,
        "hyperparameters": hyperparameters,
        "train_customer_ids": [e.customer_id for e in examples_by_split["train"]],
        "validation_customer_ids": [e.customer_id for e in examples_by_split["validation"]],
        "test_customer_ids": [e.customer_id for e in examples_by_split["test"]],
        "train_probabilities": _as_probability_dict(
            examples_by_split["train"], train_probabilities
        ),
        "validation_probabilities": _as_probability_dict(
            examples_by_split["validation"], validation_probabilities
        ),
        "test_probabilities": _as_probability_dict(
            examples_by_split["test"], test_probabilities
        ),
        "oof_probabilities": oof,
        "metrics": {
            "train": train_metrics,
            "validation": validation_metrics,
            "test": test_metrics,
        },
        "history": history,
        "text_cleaning": TEXT_CLEANING_DESCRIPTION,
        "grouping_strategy": (
            "Concaténation chronologique des textes du client, tokenisation, "
            f"troncature à {max_len} tokens."
        ),
        "trained_at": datetime.now(tz=timezone.utc).isoformat(),
    }

    directory = save_artifact(payload, "bilstm", version, model.state_dict())
    save_vocabulary(vocabulary, "bilstm", version)

    metrics = {
        **test_metrics,
        "evaluation_split": "test",
        "train_metrics": train_metrics,
        "validation_metrics": validation_metrics,
        "test_metrics": test_metrics,
        "algorithm": "bilstm",
        "version": version,
    }

    return DLTrainingResult(
        algorithm="bilstm",
        version=version,
        metrics=metrics,
        train_metrics=train_metrics,
        validation_metrics=validation_metrics,
        test_metrics=test_metrics,
        training_time=float(resources.get("duration_seconds", 0.0)),
        inference_time=float(inference_resources.get("duration_seconds", 0.0)),
        memory_usage=float(resources.get("memory_delta_mb", 0.0)),
        model_path=str(directory),
        model_size_bytes=directory_size_bytes(directory),
        customer_ids={
            "train": payload["train_customer_ids"],
            "validation": payload["validation_customer_ids"],
            "test": payload["test_customer_ids"],
        },
        oof_probabilities=oof,
        hyperparameters=hyperparameters,
        text_summary={
            "examples": len(labeled),
            "vocab_size": len(vocabulary),
            "max_len": max_len,
            "train_size": len(examples_by_split["train"]),
            "validation_size": len(examples_by_split["validation"]),
            "test_size": len(examples_by_split["test"]),
            "cleaning": TEXT_CLEANING_DESCRIPTION,
        },
        history=history,
    )


def _out_of_fold_probabilities(
    train_examples: Sequence[TextExample],
    documents: dict[str, str],
    labels: dict[str, int],
    hyperparameters: dict[str, Any],
    max_len: int,
    random_state: int,
    n_splits: int = 5,
) -> dict[str, float]:
    """Probabilités hors échantillon sur la partition d'entraînement (stacking)."""
    from sklearn.model_selection import StratifiedKFold

    train_labels = np.array([int(example.label) for example in train_examples])
    if len(np.unique(train_labels)) < 2:
        return {}
    folds = int(min(n_splits, np.bincount(train_labels).min()))
    if folds < 2:
        return {}

    splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=random_state)
    oof: dict[str, float] = {}

    for fold_index, (fit_index, valid_index) in enumerate(
        splitter.split(np.zeros(len(train_examples)), train_labels)
    ):
        _set_seed(random_state + fold_index)
        fit_examples = [train_examples[i] for i in fit_index]
        valid_examples = [train_examples[i] for i in valid_index]

        fold_vocabulary = Vocabulary.build(
            [documents[example.customer_id] for example in fit_examples],
            max_vocab_size=20000,
            min_frequency=1,
        )
        fold_fit = documents_to_examples(
            {e.customer_id: documents[e.customer_id] for e in fit_examples}, fold_vocabulary, labels
        )
        fold_valid = documents_to_examples(
            {e.customer_id: documents[e.customer_id] for e in valid_examples}, fold_vocabulary, labels
        )

        model = _build_model(len(fold_vocabulary), hyperparameters, fold_vocabulary.pad_id)
        model, _ = _fit_model(
            model,
            fold_fit,
            fold_valid,
            max_len,
            fold_vocabulary.pad_id,
            hyperparameters,
            torch.device("cpu"),
        )
        token_ids = pad_sequences(
            [example.token_ids for example in fold_valid], max_len, fold_vocabulary.pad_id
        )
        probabilities = _predict_probabilities(model, token_ids)
        for example, probability in zip(fold_valid, probabilities):
            oof[example.customer_id] = float(probability)

    return oof
