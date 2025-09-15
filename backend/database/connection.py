"""
Database connection management for PostgreSQL, SQLite, and DuckDB.
"""

import logging
from typing import AsyncGenerator, Optional, Union
from contextlib import asynccontextmanager
import asyncio
import threading

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker
)
from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool, QueuePool

from app.config import settings
from .models import Base

logger = logging.getLogger(__name__)

# Global engine and session factory
_engine: Optional[Union[AsyncEngine, Engine]] = None
_session_factory: Optional[Union[async_sessionmaker, sessionmaker]] = None
_is_async: bool = True  # Track whether we're using async or sync engine


def get_database_url() -> Optional[str]:
    """Get the database URL with proper async driver."""
    if not settings.database_url:
        return None
    
    url = settings.database_url
    
    # Convert to async driver URLs
    if url.startswith("postgresql://"):
        # Replace with asyncpg driver
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif url.startswith("sqlite://"):
        # Replace with aiosqlite driver
        url = url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    elif url.startswith("duckdb://"):
        # DuckDB uses the duckdb-engine, no async driver needed
        # URL format: duckdb:///path/to/file.duckdb or duckdb:///:memory:
        pass
    
    return url


async def init_db() -> None:
    """Initialize database connection and create tables if needed."""
    global _engine, _session_factory, _is_async
    
    db_url = get_database_url()
    if not db_url:
        logger.info("No database URL configured, skipping database initialization")
        return
    
    try:
        if settings.database_type == "duckdb":
            # DuckDB uses synchronous engine (no async support)
            _is_async = False
            _engine = create_engine(
                db_url,
                echo=settings.database_echo,
                poolclass=NullPool  # DuckDB doesn't need connection pooling
            )
            
            # Create synchronous session factory
            _session_factory = sessionmaker(
                _engine,
                expire_on_commit=False
            )
            
            # Create tables if they don't exist (synchronous)
            Base.metadata.create_all(_engine)
            
        else:
            # Async engines for PostgreSQL and SQLite
            _is_async = True
            if settings.database_type == "sqlite":
                # SQLite specific settings
                connect_args = {"check_same_thread": False}
                _engine = create_async_engine(
                    db_url,
                    echo=settings.database_echo,
                    connect_args=connect_args,
                    poolclass=NullPool  # SQLite doesn't need connection pooling
                )
            else:
                # PostgreSQL specific settings
                _engine = create_async_engine(
                    db_url,
                    echo=settings.database_echo,
                    pool_size=settings.database_pool_size,
                    max_overflow=settings.database_max_overflow,
                    poolclass=QueuePool
                )
            
            # Create async session factory
            _session_factory = async_sessionmaker(
                _engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # Create tables if they don't exist (async)
            async with _engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        
        logger.info(f"Database initialized successfully ({settings.database_type})")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


async def close_db() -> None:
    """Close database connection."""
    global _engine, _is_async
    
    if _engine:
        if _is_async:
            await _engine.dispose()
        else:
            # For sync engines, dispose in thread pool
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, _engine.dispose)
        logger.info("Database connection closed")


class AsyncSessionWrapper:
    """Wrapper to provide async interface for sync DuckDB sessions."""
    
    def __init__(self, sync_session: Session):
        self.sync_session = sync_session
        self._loop = asyncio.get_event_loop()
    
    async def execute(self, stmt):
        """Execute statement in thread pool."""
        return await self._loop.run_in_executor(None, self.sync_session.execute, stmt)
    
    async def commit(self):
        """Commit in thread pool."""
        await self._loop.run_in_executor(None, self.sync_session.commit)
    
    async def rollback(self):
        """Rollback in thread pool."""
        await self._loop.run_in_executor(None, self.sync_session.rollback)
    
    async def close(self):
        """Close in thread pool."""
        await self._loop.run_in_executor(None, self.sync_session.close)
    
    def add(self, instance):
        """Add instance (sync operation)."""
        return self.sync_session.add(instance)
    
    async def flush(self):
        """Flush in thread pool."""
        await self._loop.run_in_executor(None, self.sync_session.flush)
    
    def __getattr__(self, name):
        """Delegate other attributes to sync session."""
        return getattr(self.sync_session, name)


@asynccontextmanager
async def get_session() -> AsyncGenerator[Union[AsyncSession, AsyncSessionWrapper], None]:
    """
    Get a database session (async or wrapped sync for DuckDB).
    
    Usage:
        async with get_session() as session:
            # Use session here
            pass
    """
    if not _session_factory:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    
    if _is_async:
        # Standard async session for PostgreSQL/SQLite
        async with _session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
    else:
        # Wrapped sync session for DuckDB
        sync_session = _session_factory()
        wrapped_session = AsyncSessionWrapper(sync_session)
        try:
            yield wrapped_session
            await wrapped_session.commit()
        except Exception:
            await wrapped_session.rollback()
            raise
        finally:
            await wrapped_session.close()


def is_database_configured() -> bool:
    """Check if database is configured and available."""
    return _engine is not None and settings.database_url is not None