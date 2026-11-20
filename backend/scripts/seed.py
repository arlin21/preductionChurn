"""Initialisation complète de la base de démonstration.

Ce script :

1. crée les tables manquantes ;
2. crée les comptes de démonstration (administrateur, analyste, client) ;
3. importe le jeu de données structuré de démonstration s'il est absent ;
4. importe les textes clients de démonstration s'ils sont absents ;
5. rattache le compte client de démonstration à un client.

Les fichiers utilisés sont générés par ``scripts/generate_demo_data.py`` et
placés dans ``data/demo/``. Les données sont synthétiques et clairement
identifiées comme telles.

Usage :
    python scripts/seed.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Rend le paquet ``app`` importable lorsque le script est lancé directement.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session  # noqa: E402

import app.models  # noqa: F401,E402
from app.core.config import settings  # noqa: E402
from app.core.logging import configure_logging, get_logger  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from app.repositories.customer_repository import CustomerRepository  # noqa: E402
from app.seed import link_demo_client, seed_demo_accounts  # noqa: E402
from app.services.dataset_service import DatasetService  # noqa: E402

logger = get_logger(__name__)

DEMO_DIR = settings.data_path / "demo"
TABULAR_FILE = DEMO_DIR / "clients_structures.csv"
TEXT_FILE = DEMO_DIR / "textes_clients.csv"


def _import_file(db: Session, path: Path, dataset_type: str, name: str) -> None:
    service = DatasetService(db)
    result = service.import_csv(
        filename=path.name,
        content=path.read_bytes(),
        dataset_type=dataset_type,
        name=name,
        description="Jeu de données synthétique de démonstration.",
        actor=None,
    )
    logger.info(
        "Import %s : %s ligne(s) acceptée(s), %s rejetée(s).",
        path.name,
        result["accepted_rows"],
        result["rejected_rows"],
    )
    for error in result["errors"][:5]:
        logger.warning("  %s", error)


def main() -> None:
    configure_logging()
    settings.ensure_directories()

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        seed_demo_accounts(db)

        customers = CustomerRepository(db)
        if customers.count() == 0:
            if TABULAR_FILE.exists():
                _import_file(db, TABULAR_FILE, "TABULAR", "Clients structurés (démonstration)")
            else:
                logger.warning(
                    "Fichier de démonstration introuvable : %s. "
                    "Lancez d'abord « python scripts/generate_demo_data.py ».",
                    TABULAR_FILE,
                )
        else:
            logger.info("%s clients déjà présents : import structuré ignoré.", customers.count())

        if customers.count_with_texts() == 0:
            if TEXT_FILE.exists():
                _import_file(db, TEXT_FILE, "TEXT", "Textes clients (démonstration)")
            else:
                logger.warning("Fichier de textes introuvable : %s.", TEXT_FILE)
        else:
            logger.info("Des textes clients sont déjà présents : import textuel ignoré.")

        link_demo_client(db)

    logger.info("Initialisation de la démonstration terminée.")


if __name__ == "__main__":
    main()
