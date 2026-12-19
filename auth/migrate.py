"""Safe, idempotent database and vector migration entrypoint."""

import argparse
from pathlib import Path
import sys

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from config.settings import MYSQL_URL
from utils.logger import get_logger

logger = get_logger(__name__)
_ALEMBIC_INI_PATH = Path(__file__).resolve().parent.parent / "alembic.ini"


def _build_alembic_config(database_url: str | None = None) -> Config:
    cfg = Config(str(_ALEMBIC_INI_PATH))
    cfg.set_main_option("script_location", str(_ALEMBIC_INI_PATH.parent / "alembic"))
    if database_url:
        # Escape '%' for ConfigParser interpolation before storing sqlalchemy.url.
        cfg.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    return cfg


def run_schema_migrations(database_url: str | None = None) -> str:
    """
    Upgrade any fresh, pre-Alembic Phase 1-7, or Phase 8 database cleanly to head.
    Returns the migration mode applied for observability and testing.
    """
    resolved_url = database_url or MYSQL_URL
    cfg = _build_alembic_config(resolved_url)

    engine = create_engine(resolved_url, pool_pre_ping=True)
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()

    if "alembic_version" in tables:
        command.upgrade(cfg, "head")
        logger.info("Alembic schema migration completed (existing alembic_version -> head).")
        return "upgraded_from_alembic"

    if "users" not in tables:
        command.upgrade(cfg, "head")
        logger.info("Alembic schema initialized from scratch (empty -> head).")
        return "initialized_fresh"

    if "chat_citations" not in tables:
        # Legacy pre-Phase 8 database created by SQLAlchemy create_all(): preserve all tables/rows.
        command.stamp(cfg, "0001_initial_schema")
        command.upgrade(cfg, "head")
        logger.info("Stamped legacy database at 0001_initial_schema and upgraded to head.")
        return "upgraded_legacy_pre_citations"

    # Existing Phase 8 database already has chat_citations created via create_all().
    command.stamp(cfg, "head")
    logger.info("Stamped existing Phase 8 database cleanly at Alembic head.")
    return "stamped_existing_phase8"


def run_vector_backfill(database_url: str | None = None) -> dict[str, int]:
    """Idempotently attach document_id metadata to legacy single-filename Chroma chunks."""
    from rag.migration import backfill_document_ids

    resolved_url = database_url or MYSQL_URL
    engine = create_engine(resolved_url, pool_pre_ping=True)
    SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionFactory()
    try:
        stats = backfill_document_ids(db)
        logger.info("Vector document_id backfill finished: %s", stats)
        return stats
    finally:
        db.close()
        engine.dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run DocMind AI database & vector migrations.")
    parser.add_argument(
        "--backfill-vectors",
        action="store_true",
        help="Also run idempotent document_id metadata backfill on ChromaDB collections.",
    )
    args = parser.parse_args(argv)

    run_schema_migrations()
    if args.backfill_vectors:
        run_vector_backfill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
