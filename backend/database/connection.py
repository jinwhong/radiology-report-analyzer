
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


async def init_db() -> None:
    """Initialise the async engine and create tables."""
    global _engine, _session_factory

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

        async with _engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database initialized successfully (%s)", settings.database_type)

    except Exception as exc:
        logger.error("Failed to initialize database: %s", exc)
        raise


async def close_db() -> None:
    """Dispose the engine if it exists."""
    global _engine

    if _engine:
        await _engine.dispose()
        logger.info("Database connection closed")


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
