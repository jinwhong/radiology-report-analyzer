"""
Database package for managing entities and translations.

This package provides database models and services for storing:
- Medical entities extracted by NER
- Patient-friendly translations
"""

from .models import Entity, Translation, Base
from .connection import get_session, init_db, close_db
from .service import DatabaseService

__all__ = [
    "Entity",
    "Translation", 
    "Base",
    "get_session",
    "init_db",
    "close_db",
    "DatabaseService"
]