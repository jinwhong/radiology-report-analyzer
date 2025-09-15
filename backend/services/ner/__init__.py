"""
Named Entity Recognition (NER) service for radiology reports.

This module provides LLM-based extraction of medical entities from radiology
report text, including anatomy, conditions, measurements, and findings.
"""

from .schemas import (
    EntityType,
    Entity,
    NERResult,
    TextSegment,
    BatchNERRequest,
    BatchNERResponse
)

__all__ = [
    'EntityType',
    'Entity', 
    'NERResult',
    'TextSegment',
    'BatchNERRequest',
    'BatchNERResponse'
]