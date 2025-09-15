"""
API router for entity and translation management.
"""

import logging
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy import desc, asc, func, select
from sqlalchemy.orm import selectinload

from api.schemas.entities import (
    EntityResponse,
    EntityWithTranslationsResponse,
    TranslationResponse,
    EntityListRequest,
    EntityListResponse,
    EntitySearchRequest,
    TranslationCreateRequest,
    TranslationUpdateRequest,
    EntityStatsResponse,
    BulkEntityRequest,
    BulkEntityResponse
)
from database.service import DatabaseService
from database.connection import get_session, is_database_configured
from database.models import Entity, Translation
from services.ner.schemas import EntityType

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/entities",
    tags=["entities"]
)


@router.get("/", response_model=EntityListResponse)
async def list_entities(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    min_difficulty: Optional[int] = Query(None, ge=1, le=10),
    max_difficulty: Optional[int] = Query(None, ge=1, le=10),
    min_occurrence: Optional[int] = Query(None, ge=1),
    sort_by: str = Query("occurrence_count", pattern="^(text|type|base_difficulty|occurrence_count|created_at)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$")
):
    """List entities with pagination and filtering"""
    
    if not is_database_configured():
        raise HTTPException(status_code=503, detail="Database not configured")
    
    try:
        async with get_session() as session:
            # Build base query with translation text
            stmt = select(
                Entity.id,
                Entity.text,
                Entity.type,
                Entity.base_difficulty,
                Entity.occurrence_count,
                Entity.created_at,
                Entity.updated_at,
                Translation.translation.label('translation')
            ).outerjoin(Translation, Entity.id == Translation.entity_id)
            
            count_stmt = select(func.count(Entity.id))
            
            # Apply filters
            filters = []
            if search:
                filters.append(Entity.text.ilike(f"%{search}%"))
            
            if entity_type:
                filters.append(Entity.type == entity_type)
            
            if min_difficulty is not None:
                filters.append(Entity.base_difficulty >= min_difficulty)
            
            if max_difficulty is not None:
                filters.append(Entity.base_difficulty <= max_difficulty)
            
            if min_occurrence is not None:
                filters.append(Entity.occurrence_count >= min_occurrence)
            
            # Apply filters to both statements
            if filters:
                for filter_condition in filters:
                    stmt = stmt.where(filter_condition)
                    count_stmt = count_stmt.where(filter_condition)
            
            # Get total count
            count_result = await session.execute(count_stmt)
            total_count = count_result.scalar()
            
            # Apply sorting
            sort_column = getattr(Entity, sort_by)
            
            if sort_order == "desc":
                stmt = stmt.order_by(desc(sort_column))
            else:
                stmt = stmt.order_by(asc(sort_column))
            
            # Apply pagination
            offset = (page - 1) * page_size
            stmt = stmt.offset(offset).limit(page_size)
            
            # Execute query
            result = await session.execute(stmt)
            rows = result.fetchall()
            
            # Convert to response models
            entity_responses = []
            for row in rows:
                entity_data = {
                    'id': row.id,
                    'text': row.text,
                    'type': row.type,
                    'base_difficulty': row.base_difficulty,
                    'occurrence_count': row.occurrence_count,
                    'translation': row.translation,  # This will be None if no translation exists
                    'created_at': row.created_at,
                    'updated_at': row.updated_at
                }
                entity_responses.append(EntityResponse.model_validate(entity_data))
            
            total_pages = (total_count + page_size - 1) // page_size
            
            return EntityListResponse(
                entities=entity_responses,
                total_count=total_count,
                page=page,
                page_size=page_size,
                total_pages=total_pages
            )
    
    except Exception as e:
        logger.error(f"Error listing entities: {e}")
        raise HTTPException(status_code=500, detail="Failed to list entities")


@router.get("/stats", response_model=EntityStatsResponse)
async def get_entity_stats():
    """Get statistics about entities and translations"""
    
    if not is_database_configured():
        raise HTTPException(status_code=503, detail="Database not configured")
    
    try:
        stats = await DatabaseService.get_entity_stats()
        
        if not stats.get("database_configured", False):
            raise HTTPException(status_code=503, detail="Database not configured")
        
        # Get additional stats
        async with get_session() as session:
            # Entities with translations - simplified query
            entities_with_translations_stmt = select(Entity.id).join(Translation).distinct()
            entities_with_trans_result = await session.execute(entities_with_translations_stmt)
            entities_with_translations = len(entities_with_trans_result.scalars().all())
            
            # Average difficulty
            avg_difficulty_stmt = select(func.avg(Entity.base_difficulty))
            avg_difficulty_result = await session.execute(avg_difficulty_stmt)
            avg_difficulty = avg_difficulty_result.scalar() or 0.0
            
            # Difficulty distribution
            difficulty_dist_stmt = select(
                Entity.base_difficulty, 
                func.count(Entity.id)
            ).group_by(Entity.base_difficulty)
            difficulty_dist_result = await session.execute(difficulty_dist_stmt)
            difficulty_distribution = {
                str(row[0]): row[1] for row in difficulty_dist_result.fetchall()
            }
            
            # Recent entities (last 7 days)
            from datetime import datetime, timedelta
            week_ago = datetime.now() - timedelta(days=7)
            recent_stmt = select(func.count(Entity.id)).where(Entity.created_at >= week_ago)
            recent_result = await session.execute(recent_stmt)
            recent_entities_count = recent_result.scalar() or 0
            
            # Top entities by occurrence
            top_entities_stmt = select(Entity).order_by(
                desc(Entity.occurrence_count)
            ).limit(10)
            top_entities_result = await session.execute(top_entities_stmt)
            top_entities = top_entities_result.scalars().all()
            
            return EntityStatsResponse(
                total_entities=stats["total_entities"],
                entities_by_type=stats["entities_by_type"],
                total_translations=stats["total_translations"],
                entities_with_translations=entities_with_translations,
                avg_difficulty=round(avg_difficulty, 2),
                difficulty_distribution=difficulty_distribution,
                recent_entities_count=recent_entities_count,
                top_entities=[EntityResponse.model_validate(entity) for entity in top_entities]
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting entity stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get entity statistics")


@router.get("/{entity_id}", response_model=EntityWithTranslationsResponse)
async def get_entity(entity_id: UUID):
    """Get a single entity with its translations"""
    
    if not is_database_configured():
        raise HTTPException(status_code=503, detail="Database not configured")
    
    try:
        async with get_session() as session:
            # Get entity
            entity_stmt = select(Entity).where(Entity.id == entity_id)
            entity_result = await session.execute(entity_stmt)
            entity = entity_result.scalar_one_or_none()
            
            if not entity:
                raise HTTPException(status_code=404, detail="Entity not found")
            
            # Get translations separately
            translation_stmt = select(Translation).where(
                Translation.entity_id == entity_id
            ).order_by(desc(Translation.created_at))
            
            translation_result = await session.execute(translation_stmt)
            translations = translation_result.scalars().all()
            
            # Convert to response
            translation_responses = [
                TranslationResponse.model_validate(translation) for translation in translations
            ]
            
            entity_response = EntityResponse.model_validate(entity)
            return EntityWithTranslationsResponse(
                **entity_response.model_dump(),
                translations=translation_responses
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting entity {entity_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get entity")


@router.post("/{entity_id}/translations", response_model=TranslationResponse)
async def create_translation(entity_id: UUID, request: TranslationCreateRequest):
    """Create a new translation for an entity"""
    
    if not is_database_configured():
        raise HTTPException(status_code=503, detail="Database not configured")
    
    try:
        # Verify entity exists
        async with get_session() as session:
            entity_stmt = select(Entity).where(Entity.id == entity_id)
            entity_result = await session.execute(entity_stmt)
            entity = entity_result.scalar_one_or_none()
            
            if not entity:
                raise HTTPException(status_code=404, detail="Entity not found")
        
        # Create translation
        translation = await DatabaseService.save_translation(
            entity_id=entity_id,
            translation=request.translation,
            context_notes=request.context_notes
        )
        
        return TranslationResponse.model_validate(translation)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating translation for entity {entity_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to create translation")


@router.put("/translations/{translation_id}", response_model=TranslationResponse)
async def update_translation(translation_id: UUID, request: TranslationUpdateRequest):
    """Update a translation"""
    
    if not is_database_configured():
        raise HTTPException(status_code=503, detail="Database not configured")
    
    try:
        async with get_session() as session:
            # Get translation
            stmt = select(Translation).where(Translation.id == translation_id)
            result = await session.execute(stmt)
            translation = result.scalar_one_or_none()
            
            if not translation:
                raise HTTPException(status_code=404, detail="Translation not found")
            
            # Update fields
            if request.translation is not None:
                translation.translation = request.translation
            
            if request.context_notes is not None:
                translation.context_notes = request.context_notes
            
            await session.commit()
            await session.refresh(translation)
            
            return TranslationResponse.model_validate(translation)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating translation {translation_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update translation")


@router.delete("/translations/{translation_id}")
async def delete_translation(translation_id: UUID):
    """Delete a translation"""
    
    if not is_database_configured():
        raise HTTPException(status_code=503, detail="Database not configured")
    
    try:
        async with get_session() as session:
            # Get translation
            stmt = select(Translation).where(Translation.id == translation_id)
            result = await session.execute(stmt)
            translation = result.scalar_one_or_none()
            
            if not translation:
                raise HTTPException(status_code=404, detail="Translation not found")
            
            # Delete translation
            await session.delete(translation)
            await session.commit()
            
            return {"success": True, "message": "Translation deleted successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting translation {translation_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete translation")


@router.get("/search", response_model=List[EntityResponse])
async def search_entities(
    query: str = Query(..., min_length=1),
    entity_types: Optional[List[str]] = Query(None),
    min_difficulty: Optional[int] = Query(None, ge=1, le=10),
    max_difficulty: Optional[int] = Query(None, ge=1, le=10),
    limit: int = Query(50, ge=1, le=100)
):
    """Advanced search for entities"""
    
    if not is_database_configured():
        raise HTTPException(status_code=503, detail="Database not configured")
    
    try:
        entities = await DatabaseService.search_entities(
            search_text=query,
            entity_type=entity_types[0] if entity_types else None,
            min_difficulty=min_difficulty,
            max_difficulty=max_difficulty,
            limit=limit
        )
        
        return [EntityResponse.model_validate(entity) for entity in entities]
    
    except Exception as e:
        logger.error(f"Error searching entities: {e}")
        raise HTTPException(status_code=500, detail="Failed to search entities")