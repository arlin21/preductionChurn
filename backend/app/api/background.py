"""Exécution des tâches longues en arrière-plan.

Chaque tâche ouvre sa propre session SQLAlchemy : la session liée à la requête
HTTP est fermée dès la réponse renvoyée, elle ne peut donc pas être réutilisée
dans le fil d'exécution.
"""

from __future__ import annotations

from typing import Any, Callable

from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.user import User
from app.services.jobs import Job, job_manager

JobWorker = Callable[[Session, "User | None", Callable[[int, str], None]], dict[str, Any] | None]


def launch_job(job_type: str, actor_id: int | None, worker: JobWorker) -> Job:
    """Crée et démarre une tâche longue, retourne immédiatement la tâche."""

    def target(progress: Callable[[int, str], None]) -> dict[str, Any] | None:
        db = SessionLocal()
        try:
            actor = db.get(User, actor_id) if actor_id is not None else None
            return worker(db, actor, progress)
        finally:
            db.close()

    job = job_manager.create(job_type)
    return job_manager.run(job, target)
