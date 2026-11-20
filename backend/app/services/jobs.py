"""Gestionnaire de tâches longues (entraînement, prétraitement…).

Les opérations longues sont exécutées dans un fil de discussion dédié afin de
ne jamais bloquer les requêtes HTTP. La progression est suivie en mémoire et
consultable via l'API.
"""

from __future__ import annotations

import threading
import traceback
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

from app.core.constants import JobStatus
from app.core.logging import get_logger

logger = get_logger(__name__)

ProgressCallback = Callable[[int, str], None]


@dataclass
class Job:
    job_id: str
    job_type: str
    status: str = JobStatus.PENDING.value
    progress: int = 0
    message: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "job_type": self.job_type,
            "status": self.status,
            "progress": self.progress,
            "message": self.message,
            "result": self.result,
            "error": self.error,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }


class JobManager:
    """Registre en mémoire des tâches longues."""

    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()

    def create(self, job_type: str, **payload: Any) -> Job:
        job = Job(job_id=uuid.uuid4().hex[:12], job_type=job_type, payload=payload)
        with self._lock:
            self._jobs[job.job_id] = job
        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self, limit: int = 50) -> list[Job]:
        with self._lock:
            jobs = list(self._jobs.values())
        jobs.sort(key=lambda job: job.started_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        return jobs[:limit]

    def update(self, job_id: str, **fields: Any) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            for key, value in fields.items():
                if hasattr(job, key):
                    setattr(job, key, value)

    def progress_callback(self, job_id: str) -> ProgressCallback:
        def callback(progress: int, message: str) -> None:
            self.update(job_id, progress=max(0, min(100, int(progress))), message=message)

        return callback

    def run(self, job: Job, target: Callable[..., dict[str, Any] | None]) -> Job:
        """Exécute ``target(progress)`` dans un fil dédié."""

        def runner() -> None:
            self.update(
                job.job_id,
                status=JobStatus.RUNNING.value,
                started_at=datetime.now(tz=timezone.utc),
                message="Tâche démarrée",
            )
            try:
                result = target(self.progress_callback(job.job_id))
                self.update(
                    job.job_id,
                    status=JobStatus.SUCCEEDED.value,
                    progress=100,
                    result=result or {},
                    message="Tâche terminée",
                    finished_at=datetime.now(tz=timezone.utc),
                )
            except Exception as exc:  # noqa: BLE001 - on veut conserver l'erreur pour l'API
                logger.error("Échec de la tâche %s : %s", job.job_id, exc)
                logger.debug(traceback.format_exc())
                self.update(
                    job.job_id,
                    status=JobStatus.FAILED.value,
                    error=str(exc),
                    message="Tâche en échec",
                    finished_at=datetime.now(tz=timezone.utc),
                )

        thread = threading.Thread(target=runner, name=f"job-{job.job_id}", daemon=True)
        thread.start()
        return job


job_manager = JobManager()
