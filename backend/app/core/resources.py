"""Mesure des ressources consommées (temps, mémoire, taille des modèles)."""

from __future__ import annotations

import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import psutil


def current_process_memory_mb() -> float:
    """Mémoire résidente (RSS) du processus courant, en Mo."""
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / (1024 * 1024)


@contextmanager
def measure_resources() -> Iterator[dict[str, Any]]:
    """Mesure la durée et le pic de mémoire autour d'un bloc de code.

    La mémoire est approchée par la différence de RSS du processus avant et
    après l'exécution (mesure documentée comme indicative, non exhaustive).
    """
    rss_before = current_process_memory_mb()
    start = time.perf_counter()
    report: dict[str, Any] = {}
    try:
        yield report
    finally:
        elapsed = time.perf_counter() - start
        rss_after = current_process_memory_mb()
        report["duration_seconds"] = round(elapsed, 4)
        report["memory_delta_mb"] = round(rss_after - rss_before, 3)
        report["memory_rss_mb"] = round(rss_after, 3)


def directory_size_bytes(path: str | Path) -> int | None:
    """Taille cumulée d'un fichier ou d'un répertoire, en octets."""
    target = Path(path)
    if not target.exists():
        return None
    if target.is_file():
        return target.stat().st_size
    total = 0
    for file in target.rglob("*"):
        if file.is_file():
            total += file.stat().st_size
    return total
