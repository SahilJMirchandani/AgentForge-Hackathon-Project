"""
ARA OCR — Database Engine and Session Management

Supports PostgreSQL (Render / Local Server) and automatic SQLite fallback
when local PostgreSQL is not running or database 'ara_ocr' is uninitialized.
"""

import importlib.util
import structlog
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

logger = structlog.get_logger(__name__)


def _normalize_pg_driver(url: str) -> str:
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if url.startswith("postgresql://"):
        has_psycopg3 = importlib.util.find_spec("psycopg") is not None
        has_psycopg2 = importlib.util.find_spec("psycopg2") is not None
        if not has_psycopg3 and has_psycopg2:
            url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


def _resolve_database_url() -> str:
    url = _normalize_pg_driver(settings.DATABASE_URL)

    # If pointing at default localhost PostgreSQL, verify actual connection & database exist;
    # otherwise gracefully fall back to local SQLite so dev/demo boots cleanly.
    if url.startswith("postgresql") and ("@localhost:" in url or "@127.0.0.1:" in url):
        try:
            probe_engine = create_engine(url, connect_args={"connect_timeout": 1})
            with probe_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            probe_engine.dispose()
            return url
        except Exception as e:
            settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
            sqlite_path = (settings.DATA_DIR / "ara_ocr.db").resolve()
            logger.warning(
                "postgres_unavailable_using_sqlite_fallback",
                reason=str(e),
                sqlite_path=str(sqlite_path),
            )
            return f"sqlite:///{sqlite_path.as_posix()}"

    return url


RESOLVED_DATABASE_URL = _resolve_database_url()

if RESOLVED_DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        RESOLVED_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(
        RESOLVED_DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""
    pass


def get_db() -> Session:
    """
    FastAPI dependency that provides a database session.
    Ensures the session is closed after the request completes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
