"""Task modules for Celery background workers."""

# Import submodules so Celery autodiscovery registers tasks.
from . import translation  # noqa: F401

__all__ = ["translation"]
