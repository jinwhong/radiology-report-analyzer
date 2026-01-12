"""
API schemas for entity and translation management endpoints.
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

from services.ner.schemas import EntityType


class EntityResponse(BaseModel):
    """Response model for a single entity"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    text: str
    type: str  # EntityType enum value
    base_difficulty: int = Field(..., ge=1, le=10)
    occurrence_count: int
    translation: Optional[str] = Field(default=None, description="Patient-friendly translation text for this entity")
    created_at: datetime
    updated_at: Optional[datetime] = None


class EntityWithTranslationsResponse(EntityResponse):
    """Entity response with its translations included"""
    translations: List['TranslationResponse'] = []


class TranslationResponse(BaseModel):
    """Response model for a translation"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    entity_id: UUID
    translation: str
    created_at: datetime
    updated_at: Optional[datetime] = None


class EntityListRequest(BaseModel):
    """Request parameters for listing entities"""
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=100)
    search: Optional[str] = None
    entity_type: Optional[str] = None
    min_difficulty: Optional[int] = Field(default=None, ge=1, le=10)
    max_difficulty: Optional[int] = Field(default=None, ge=1, le=10)
    min_occurrence: Optional[int] = Field(default=None, ge=1)
    sort_by: str = Field(default="occurrence_count", pattern="^(text|type|base_difficulty|occurrence_count|created_at)$")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$")


class EntityListResponse(BaseModel):
    """Response for entity listing"""
    entities: List[EntityResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class EntitySearchRequest(BaseModel):
    """Advanced search request for entities"""
    query: str = Field(..., min_length=1)
    entity_types: Optional[List[str]] = None
    difficulty_range: Optional[List[int]] = Field(default=None, min_length=2, max_length=2)
    limit: int = Field(default=50, ge=1, le=100)


class TranslationCreateRequest(BaseModel):
    """Request to create a new translation"""
    translation: str = Field(..., min_length=1)
    context_notes: Optional[str] = None


class TranslationUpdateRequest(BaseModel):
    """Request to update a translation"""
    translation: Optional[str] = Field(default=None, min_length=1)
    context_notes: Optional[str] = None


class EntityStatsResponse(BaseModel):
    """Statistics about entities in the database"""
    total_entities: int
    entities_by_type: Dict[str, int]
    total_translations: int
    entities_with_translations: int
    avg_difficulty: float
    difficulty_distribution: Dict[str, int]  # {"1": count, "2": count, ...}
    recent_entities_count: int  # Last 7 days
    top_entities: List[EntityResponse]  # Top 10 by occurrence


class BulkEntityRequest(BaseModel):
    """Request for bulk operations on entities"""
    entity_ids: List[UUID] = Field(..., min_length=1)
    operation: str = Field(..., pattern="^(delete|export)$")


class BulkEntityResponse(BaseModel):
    """Response for bulk operations"""
    success: bool
    processed_count: int
    failed_count: int
    message: str
    errors: Optional[List[str]] = None


class EntityExportResponse(BaseModel):
    """Response for entity export"""
    success: bool
    download_url: Optional[str] = None
    file_name: Optional[str] = None
    entity_count: int
    message: str


# Forward reference resolution
EntityWithTranslationsResponse.model_rebuild()