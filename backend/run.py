#!/usr/bin/env python3
"""
Simple script to run the backend server.
This handles the Python path setup automatically.
"""

import os
import sys
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))


def _get_bool_env(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int_env(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


if __name__ == "__main__":
    base_dir = Path(__file__).parent

    try:
        from dotenv import load_dotenv
    except ImportError:
        load_dotenv = None

    if load_dotenv:
        load_dotenv(base_dir / ".env")

    host = os.getenv("BACKEND_HOST", "0.0.0.0")
    port = _get_int_env("BACKEND_PORT", 8000)
    reload_enabled = _get_bool_env("BACKEND_RELOAD", True)
    log_level = os.getenv("BACKEND_LOG_LEVEL", "info")

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload_enabled,
        log_level=log_level,
    )
