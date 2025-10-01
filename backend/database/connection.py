
"""
Database connection management for PostgreSQL (primary) and optional SQLite.
"""

import logging
from typing import AsyncGenerator, Optional
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import settings
from .models import Base

logger = logging.getLogger(__name__)

_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker] = None
_schema_ensured: bool = False

async def _ensure_schema(engine: AsyncEngine) -> None:
    global _schema_ensured

    if _schema_ensured:
        logger.debug("Database schema already ensured; skipping automatic creation")
        return

    if settings.database_type == "postgresql":
        logger.info(
            "Skipping automatic schema creation for PostgreSQL; run Alembic migrations to manage the schema."
        )
        _schema_ensured = True
        return

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    _schema_ensured = True
    logger.info("Database schema ensured (%s)", settings.database_type or "unknown")



def get_database_url() -> Optional[str]:
    """Return an async SQLAlchemy URL for supported databases."""
    if not settings.database_url:
        return None

    url = settings.database_url

    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)

    if url.startswith("sqlite://"):
        return url.replace("sqlite://", "sqlite+aiosqlite://", 1)

    raise ValueError(
        "Unsupported database URL scheme. Configure PostgreSQL (recommended) or SQLite."
    )


async def init_db(*, create_schema: bool = True) -> None:
    """Initialise the async engine and optionally create tables."""
    global _engine, _session_factory, _schema_ensured

    if _engine is not None:
        if create_schema:
            await _ensure_schema(_engine)
        else:
            logger.debug("Database engine already initialised; skipping reinitialisation")
        return

    db_url = get_database_url()
    if not db_url:
        logger.info("No database URL configured, skipping database initialization")
        return

    try:
        engine_kwargs = {"echo": settings.database_echo}

        if settings.database_type == "sqlite":
            engine_kwargs["connect_args"] = {"check_same_thread": False}
            engine_kwargs["poolclass"] = NullPool
        else:
            engine_kwargs["pool_size"] = settings.database_pool_size
            engine_kwargs["max_overflow"] = settings.database_max_overflow

        _engine = create_async_engine(db_url, **engine_kwargs)
        _session_factory = async_sessionmaker(
            _engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

        if create_schema:
            await _ensure_schema(_engine)
        else:
            logger.debug("Database engine initialised without schema creation (%s)", settings.database_type)

        logger.info("Database engine initialised (%s)", settings.database_type)

    except Exception as exc:
        logger.error("Failed to initialize database: %s", exc)
        raise


async def close_db() -> None:
    """Dispose the engine if it exists."""
    global _engine, _session_factory, _schema_ensured

    if _engine:
        await _engine.dispose()
        logger.info("Database connection closed")
    _engine = None
    _session_factory = None
    _schema_ensured = False


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide an async session context manager."""
    if not _session_factory:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    async with _session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def is_database_configured() -> bool:
    """Return True when a database URL and engine are set."""
    return _engine is not None and settings.database_url is not None






