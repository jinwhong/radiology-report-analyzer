"""
SQLAlchemy models for entities and translations.
"""

from datetime import datetime
from uuid import uuid4
from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, UniqueConstraint, Boolean
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.types import TypeDecorator, CHAR
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func
import uuid

Base = declarative_base()


class UUID(TypeDecorator):
    """Platform-independent UUID type.
    
    Uses PostgreSQL's UUID type when available, otherwise uses CHAR(36) for SQLite and DuckDB.
    """
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PostgreSQLUUID(as_uuid=True))
        else:
            # SQLite, DuckDB, and other databases use CHAR(36)
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == 'postgresql':
            return str(value)
        else:
            if not isinstance(value, uuid.UUID):
                return str(value)
            else:
                return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        else:
            if not isinstance(value, uuid.UUID):
                return uuid.UUID(value)
            return value


class Entity(Base):
    """
    Medical entity extracted from radiology reports.
    
    Stores unique medical terms with their type and difficulty level.
    """
    __tablename__ = "entities"
    
    id = Column(
        UUID(), 
        primary_key=True, 
        default=uuid4,
        nullable=False
    )
    text = Column(String(500), nullable=False)
    type = Column(String(50), nullable=False)  # EntityType enum value
    base_difficulty = Column(Integer, nullable=False)  # 1-10 scale
    occurrence_count = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    translations = relationship("Translation", back_populates="entity", cascade="all, delete-orphan")
    reports = relationship("Report", secondary="report_entities", back_populates="entities")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('text', 'type', name='_entity_text_type_uc'),
    )
    
    def __repr__(self):
        return f"<Entity(text='{self.text}', type='{self.type}', difficulty={self.base_difficulty})>"


class Translation(Base):
    """
    Patient-friendly translations for medical entities.
    
    Each entity has exactly one translation (1:1 relationship).
    """
    __tablename__ = "translations"
    
    id = Column(
        UUID(), 
        primary_key=True, 
        default=uuid4,
        nullable=False
    )
    entity_id = Column(UUID(), ForeignKey("entities.id"), nullable=False, unique=True)
    translation = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    entity = relationship("Entity", back_populates="translations")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('entity_id', name='_translation_entity_uc'),
    )
    
    def __repr__(self):
        return f"<Translation(entity_id='{self.entity_id}', translation='{self.translation[:50]}...')>"


class Report(Base):
    """
    Radiology report with raw data, NER results, and translation results.
    
    Stores complete report information including processing results.
    """
    __tablename__ = "reports"
    
    id = Column(
        UUID(),
        primary_key=True,
        default=uuid4,
        nullable=False
    )
    filename = Column(String(255), nullable=False)
    patient_name = Column(String(255), nullable=True)
    exam_date = Column(DateTime(timezone=True), nullable=True)
    upload_timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # JSON fields for storing report data
    raw_data = Column(Text, nullable=False)  # Complete parsed PDF data as JSON
    ner_results = Column(Text, nullable=True)  # NER extraction results as JSON
    translation_results = Column(Text, nullable=True)  # LLM translation results as JSON
    
    # Processing status flags
    has_translation = Column(Boolean, default=False, nullable=False)
    has_analysis = Column(Boolean, default=False, nullable=False) 
    has_entities = Column(Boolean, default=False, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    entities = relationship("Entity", secondary="report_entities", back_populates="reports")
    
    def __repr__(self):
        return f"<Report(filename='{self.filename}', patient='{self.patient_name}', uploaded='{self.upload_timestamp}')>"


class ReportEntity(Base):
    """
    Association table linking reports to entities (many-to-many relationship).
    
    Tracks which entities were extracted from which reports.
    """
    __tablename__ = "report_entities"
    
    report_id = Column(UUID(), ForeignKey("reports.id"), primary_key=True)
    entity_id = Column(UUID(), ForeignKey("entities.id"), primary_key=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<ReportEntity(report_id='{self.report_id}', entity_id='{self.entity_id}')>"