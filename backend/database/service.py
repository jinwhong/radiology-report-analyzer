"""
Database service layer for entity and translation operations.
"""

import asyncio
import logging
from typing import List, Optional, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime

from sqlalchemy import select, update, delete, and_, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from .models import Entity, Translation
from .connection import get_session, is_database_configured
from services.ner.schemas import Entity as NEREntity, EntityType
from core.logging_utils import ContextLogger

# Initialize structured logger with request context support
logger = ContextLogger(logging.getLogger(__name__))


class DatabaseService:
    """Service for database operations on entities and translations."""
    
    @staticmethod
    async def save_entities(ner_entities: List[NEREntity]) -> List[Entity]:
        """
        Save or update entities from NER extraction.
        
        If an entity with the same text and type exists, increment its occurrence count.
        Otherwise, create a new entity.
        
        Args:
            ner_entities: List of NER Entity objects to save
            
        Returns:
            List of saved database Entity objects
        """
        if not is_database_configured():
            logger.debug(
                "Database not configured, skipping entity save",
                entities_count=len(ner_entities)
            )
            return []
        
        saved_entities = []
        
        async with get_session() as session:
            for ner_entity in ner_entities:
                try:
                    # Check if entity already exists
                    stmt = select(Entity).where(
                        and_(
                            Entity.text == ner_entity.text,
                            Entity.type == ner_entity.type.value
                        )
                    )
                    result = await session.execute(stmt)
                    existing_entity = result.scalar_one_or_none()
                    
                    if existing_entity:
                        # Update occurrence count
                        existing_entity.occurrence_count += 1
                        saved_entities.append(existing_entity)
                        logger.debug(
                            "Updated entity occurrence count",
                            entity_text=existing_entity.text,
                            entity_type=existing_entity.type,
                            new_occurrence_count=existing_entity.occurrence_count
                        )
                    else:
                        # Create new entity
                        new_entity = Entity(
                            text=ner_entity.text,
                            type=ner_entity.type.value,
                            base_difficulty=ner_entity.difficulty
                        )
                        session.add(new_entity)
                        saved_entities.append(new_entity)
                        logger.debug(
                            "Created new entity",
                            entity_text=new_entity.text,
                            entity_type=new_entity.type,
                            base_difficulty=new_entity.base_difficulty
                        )
                        
                except Exception as e:
                    logger.error(
                        "Error saving entity",
                        entity_text=ner_entity.text,
                        entity_type=ner_entity.type.value,
                        error_type=type(e).__name__,
                        error_message=str(e)
                    )
                    continue
            
            await session.commit()
            logger.info(
                "Entities saved/updated to database",
                entities_processed=len(saved_entities),
                entities_created=len([e for e in saved_entities if e.occurrence_count == 1]),
                entities_updated=len([e for e in saved_entities if e.occurrence_count > 1])
            )
        
        return saved_entities
    
    
    @staticmethod
    async def search_entities(
        search_text: str,
        entity_type: Optional[str] = None,
        min_difficulty: Optional[int] = None,
        max_difficulty: Optional[int] = None,
        limit: int = 50
    ) -> List[Entity]:
        """
        Search for entities with filters.
        
        Args:
            search_text: Text to search for (case-insensitive)
            entity_type: Optional entity type filter
            min_difficulty: Minimum difficulty level
            max_difficulty: Maximum difficulty level
            limit: Maximum number of results
            
        Returns:
            List of matching Entity objects
        """
        if not is_database_configured():
            return []
        
        async with get_session() as session:
            stmt = select(Entity).where(
                Entity.text.ilike(f"%{search_text}%")
            )
            
            if entity_type:
                stmt = stmt.where(Entity.type == entity_type)
            
            if min_difficulty is not None:
                stmt = stmt.where(Entity.base_difficulty >= min_difficulty)
            
            if max_difficulty is not None:
                stmt = stmt.where(Entity.base_difficulty <= max_difficulty)
            
            stmt = stmt.order_by(Entity.occurrence_count.desc()).limit(limit)
            
            result = await session.execute(stmt)
            return result.scalars().all()
    
    @staticmethod
    async def get_entity_stats() -> Dict[str, Any]:
        """
        Get statistics about entities in the database.
        
        Returns:
            Dictionary with entity statistics
        """
        if not is_database_configured():
            return {"database_configured": False}
        
        async with get_session() as session:
            # Total entities
            total_stmt = select(Entity)
            total_result = await session.execute(total_stmt)
            total_entities = len(total_result.scalars().all())
            
            # Entities by type
            type_stats = {}
            for entity_type in EntityType:
                stmt = select(Entity).where(Entity.type == entity_type.value)
                result = await session.execute(stmt)
                count = len(result.scalars().all())
                if count > 0:
                    type_stats[entity_type.value] = count
            
            # Total translations
            trans_stmt = select(Translation)
            trans_result = await session.execute(trans_stmt)
            total_translations = len(trans_result.scalars().all())
            
            return {
                "database_configured": True,
                "total_entities": total_entities,
                "entities_by_type": type_stats,
                "total_translations": total_translations
            }
    
    @staticmethod
    async def get_translations_bulk(
        entities: List[Dict[str, str]], 
        min_difficulty: int = 6
    ) -> Dict[str, str]:
        """
        Get existing translations for a list of entities, filtered by difficulty.
        
        Only returns translations for entities with difficulty >= min_difficulty
        to keep context focused on challenging medical terms.
        
        Args:
            entities: List of dicts with 'text' and 'type' keys
            min_difficulty: Minimum difficulty level to include (default 6)
            
        Returns:
            Dictionary mapping entity text to translation
        """
        if not is_database_configured() or not entities:
            return {}
        
        async with get_session() as session:
            # Build a query to get all matching entities with their translations
            # Only include entities meeting the minimum difficulty threshold
            entity_conditions = []
            for entity in entities:
                entity_conditions.append(
                    and_(
                        Entity.text == entity['text'],
                        Entity.type == entity['type'],
                        Entity.base_difficulty >= min_difficulty  # Filter by difficulty
                    )
                )
            
            if not entity_conditions:
                return {}
            
            # Use OR to match any of the entities
            from sqlalchemy import or_
            stmt = select(Entity).where(
                or_(*entity_conditions)
            ).options(selectinload(Entity.translations))
            
            result = await session.execute(stmt)
            found_entities = result.scalars().all()
            
            # Build translation map
            translation_map = {}
            for entity in found_entities:
                if entity.translations:
                    # Get the translation (should be only one)
                    translation = entity.translations[0] if entity.translations else None
                    if translation:
                        translation_map[entity.text] = translation.translation
            
            logger.info(
                "Retrieved translations for entities with difficulty filter",
                translations_found=len(translation_map),
                entities_requested=len(entities),
                min_difficulty=min_difficulty,
                cache_hit_rate=len(translation_map) / len(entities) if entities else 0.0
            )
            return translation_map
    
    @staticmethod
    async def get_translation_examples(
        entity_type: str, 
        limit: int = 5,
        min_difficulty: int = 6
    ) -> List[Dict[str, str]]:
        """
        Get example translations for a specific entity type to use as context.
        
        Only returns examples for entities with difficulty >= min_difficulty
        to provide relevant context for challenging terms.
        
        Args:
            entity_type: Type of entity to get examples for
            limit: Maximum number of examples to return
            min_difficulty: Minimum difficulty level to include (default 6)
            
        Returns:
            List of example translations with entity text and translation
        """
        if not is_database_configured():
            return []
        
        async with get_session() as session:
            # Get entities of this type with high difficulty and translations
            stmt = select(Entity).where(
                and_(
                    Entity.type == entity_type,
                    Entity.base_difficulty >= min_difficulty  # Filter by difficulty
                )
            ).options(
                selectinload(Entity.translations)
            ).order_by(
                Entity.occurrence_count.desc()  # Prioritize common terms
            ).limit(limit * 2)  # Get extra to filter
            
            result = await session.execute(stmt)
            entities = result.scalars().all()
            
            examples = []
            for entity in entities:
                if entity.translations and len(examples) < limit:
                    # Get the translation (should be only one)
                    translation = entity.translations[0] if entity.translations else None
                    if translation:
                        examples.append({
                            'entity_text': entity.text,
                            'translation': translation.translation,
                            'entity_type': entity.type
                        })
            
            logger.info(
                "Retrieved translation examples for entity type",
                examples_found=len(examples),
                entity_type=entity_type,
                min_difficulty=min_difficulty,
                limit_requested=limit,
                entities_checked=len(entities)
            )
            return examples
    
    @staticmethod
    async def save_translation_mappings(mappings: List[Dict[str, Any]]) -> int:
        """
        Save multiple entity-translation mappings efficiently.
        
        Args:
            mappings: List of dicts with 'entity_text', 'entity_type', 'translation'
            
        Returns:
            Number of new translations saved
        """
        if not is_database_configured() or not mappings:
            return 0
        
        async with get_session() as session:
            saved_count = 0
            
            for mapping in mappings:
                try:
                    # Find or create entity
                    entity_stmt = select(Entity).where(
                        and_(
                            Entity.text == mapping['entity_text'],
                            Entity.type == mapping['entity_type']
                        )
                    )
                    entity_result = await session.execute(entity_stmt)
                    entity = entity_result.scalar_one_or_none()
                    
                    if not entity:
                        # Create new entity
                        entity = Entity(
                            id=uuid4(),
                            text=mapping['entity_text'],
                            type=mapping['entity_type'],
                            base_difficulty=mapping.get('difficulty', 5),  # Default difficulty
                            occurrence_count=1,
                            created_at=datetime.now(),
                            updated_at=datetime.now()
                        )
                        session.add(entity)
                        await session.flush()  # Get entity ID
                    else:
                        # Update occurrence count
                        entity.occurrence_count += 1
                        entity.updated_at = datetime.now()
                    
                    # Check if translation already exists
                    existing_translation_stmt = select(Translation).where(
                        Translation.entity_id == entity.id
                    )
                    existing_result = await session.execute(existing_translation_stmt)
                    existing_translation = existing_result.scalar_one_or_none()
                    
                    if existing_translation:
                        # Update existing translation
                        existing_translation.translation = mapping['translation']
                        existing_translation.updated_at = datetime.now()
                    else:
                        # Create new translation
                        translation = Translation(
                            id=uuid4(),
                            entity_id=entity.id,
                            translation=mapping['translation'],
                            created_at=datetime.now(),
                            updated_at=datetime.now()
                        )
                        session.add(translation)
                        saved_count += 1
                        
                except Exception as e:
                    logger.warning(
                        "Failed to save translation mapping",
                        entity_text=mapping.get('entity_text', 'unknown'),
                        entity_type=mapping.get('entity_type', 'unknown'),
                        error_type=type(e).__name__,
                        error_message=str(e)
                    )
                    continue
            
            await session.commit()
            return saved_count
    
    @staticmethod
    async def update_entity_translations(entity_translations: Dict[str, str]) -> Dict[str, Any]:
        """
        Update multiple entity translations from a dictionary mapping.
        
        Args:
            entity_translations: Dictionary mapping entity text to translation
            
        Returns:
            Dictionary with update statistics
        """
        if not is_database_configured() or not entity_translations:
            return {
                "success": False,
                "entities_updated": 0,
                "entities_created": 0,
                "total_processed": 0,
                "errors": ["Database not configured"] if not is_database_configured() else []
            }
        
        async with get_session() as session:
            entities_updated = 0
            entities_created = 0
            errors = []
            
            for entity_text, translation in entity_translations.items():
                try:
                    # Try to extract entities to get type
                    from services.ner.ner_service import NERService
                    ner_service = NERService()
                    
                    # Extract entities from the text containing this entity
                    ner_result = await ner_service.extract_entities(entity_text, include_confidence=False)
                    
                    if not ner_result.entities:
                        # If no entity extracted, skip
                        errors.append(f"Could not extract entity type for: {entity_text}")
                        continue
                    
                    # Take the first extracted entity
                    ner_entity = ner_result.entities[0]
                    
                    # Find or create entity
                    entity_stmt = select(Entity).where(
                        and_(
                            Entity.text == entity_text,
                            Entity.type == ner_entity.type
                        )
                    )
                    entity_result = await session.execute(entity_stmt)
                    entity = entity_result.scalar_one_or_none()
                    
                    if not entity:
                        # Create new entity
                        entity = Entity(
                            text=entity_text,
                            type=ner_entity.type,
                            base_difficulty=ner_entity.difficulty
                        )
                        session.add(entity)
                        await session.flush()
                        entities_created += 1
                    else:
                        entity.occurrence_count += 1
                        entities_updated += 1
                    
                    # Save or update translation
                    trans_stmt = select(Translation).where(Translation.entity_id == entity.id)
                    trans_result = await session.execute(trans_stmt)
                    existing_translation = trans_result.scalar_one_or_none()
                    
                    if existing_translation:
                        existing_translation.translation = translation
                        existing_translation.updated_at = datetime.now()
                    else:
                        new_translation = Translation(
                            entity_id=entity.id,
                            translation=translation
                        )
                        session.add(new_translation)
                    
                except Exception as e:
                    errors.append(f"Error processing {entity_text}: {str(e)}")
                    logger.warning(
                        "Failed to update translation for entity",
                        entity_text=entity_text,
                        error_type=type(e).__name__,
                        error_message=str(e)
                    )
                    continue
            
            await session.commit()
            
            return {
                "success": len(errors) == 0,
                "entities_updated": entities_updated,
                "entities_created": entities_created,
                "total_processed": entities_updated + entities_created,
                "errors": errors
            }
    
    # Report CRUD Operations
    @staticmethod
    async def save_report(report_data: Dict[str, Any]) -> Optional[str]:
        """
        Save a new report to the database.
        
        Args:
            report_data: Complete report data including metadata
            
        Returns:
            Report ID if saved successfully, None otherwise
        """
        if not is_database_configured():
            logger.debug("Database not configured, skipping report save")
            return None
        
        try:
            import json
            from .models import Report
            
            # Extract metadata
            metadata = report_data.get("_metadata", {})
            patient = report_data.get("patient", {})
            exam = report_data.get("exam", {})
            
            # Parse exam date if available
            exam_date = None
            if exam.get("date"):
                try:
                    from datetime import datetime
                    exam_date = datetime.fromisoformat(exam["date"])
                except (ValueError, TypeError):
                    pass
            
            async with get_session() as session:
                report = Report(
                    id=metadata.get("report_id"),
                    filename=metadata.get("original_filename", "unknown.pdf"),
                    patient_name=patient.get("name"),
                    exam_date=exam_date,
                    raw_data=json.dumps(report_data),
                    has_translation="translated_findings" in report_data,
                    has_analysis="enhanced_impressions" in report_data,
                    has_entities="extracted_entities" in report_data
                )
                
                session.add(report)
                await session.commit()
                
                logger.info(
                    "Report saved to database",
                    report_id=str(report.id),
                    filename=report.filename,
                    patient_name=report.patient_name
                )
                
                return str(report.id)
                
        except Exception as e:
            logger.error(
                "Error saving report to database",
                error_type=type(e).__name__,
                error_message=str(e)
            )
            return None
    
    @staticmethod
    async def get_report_by_id(report_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a report by ID from the database.
        
        Args:
            report_id: Report UUID
            
        Returns:
            Report data dictionary or None if not found
        """
        if not is_database_configured():
            return None
        
        try:
            import json
            from .models import Report
            
            async with get_session() as session:
                stmt = select(Report).where(Report.id == report_id)
                result = await session.execute(stmt)
                report = result.scalar_one_or_none()
                
                if not report:
                    return None
                
                # Parse raw_data JSON
                report_data = json.loads(report.raw_data)
                
                # Add NER and translation results if available
                if report.ner_results:
                    report_data["extracted_entities"] = json.loads(report.ner_results)
                
                if report.translation_results:
                    translation_data = json.loads(report.translation_results)
                    report_data.update(translation_data)
                
                return report_data
                
        except Exception as e:
            logger.error(
                "Error retrieving report from database",
                report_id=report_id,
                error_type=type(e).__name__,
                error_message=str(e),
                exc_info=True
            )
            return None
    
    @staticmethod
    async def list_reports(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """
        List reports with pagination.
        
        Args:
            limit: Maximum number of reports to return
            offset: Number of reports to skip
            
        Returns:
            List of report summary dictionaries
        """
        if not is_database_configured():
            return []
        
        try:
            from .models import Report
            import json
            
            async with get_session() as session:
                stmt = select(Report).order_by(Report.upload_timestamp.desc()).limit(limit).offset(offset)
                result = await session.execute(stmt)
                reports = result.scalars().all()
                
                report_list = []
                for report in reports:
                    patient_name = report.patient_name
                    patient_dob = None
                    patient_gender = None
                    exam_date_value = report.exam_date.isoformat() if report.exam_date else None

                    try:
                        raw_data = json.loads(report.raw_data) if report.raw_data else {}
                        patient_data = raw_data.get("patient", {})
                        exam_data = raw_data.get("exam", {})
                        patient_name = patient_name or patient_data.get("name")
                        patient_dob = patient_data.get("dob")
                        patient_gender = patient_data.get("sex") or patient_data.get("gender")
                        if not exam_date_value:
                            exam_date_value = exam_data.get("date")
                    except (json.JSONDecodeError, TypeError):
                        pass

                    report_list.append({
                        "id": str(report.id),
                        "filename": report.filename,
                        "patient_name": patient_name,
                        "patient_dob": patient_dob,
                        "patient_gender": patient_gender,
                        "exam_date": exam_date_value,
                        "upload_timestamp": report.upload_timestamp.isoformat(),
                        "has_translation": report.has_translation,
                        "has_analysis": report.has_analysis,
                        "has_entities": report.has_entities
                    })
                
                return report_list
                
        except Exception as e:
            logger.error(
                "Error listing reports from database",
                error_type=type(e).__name__,
                error_message=str(e)
            )
            return []
    
    @staticmethod
    async def update_report_ner(report_id: str, ner_data: Dict[str, Any]) -> bool:
        """
        Update report with NER extraction results.
        
        Args:
            report_id: Report UUID
            ner_data: NER extraction results
            
        Returns:
            True if updated successfully, False otherwise
        """
        if not is_database_configured():
            return False
        
        try:
            import json
            from .models import Report
            
            async with get_session() as session:
                stmt = select(Report).where(Report.id == report_id)
                result = await session.execute(stmt)
                report = result.scalar_one_or_none()
                
                if not report:
                    return False
                
                report.ner_results = json.dumps(ner_data)
                report.has_entities = True
                
                await session.commit()
                
                logger.info(
                    "Report NER results updated",
                    report_id=report_id
                )
                
                return True
                
        except Exception as e:
            logger.error(
                "Error updating report NER results",
                report_id=report_id,
                error_type=type(e).__name__,
                error_message=str(e)
            )
            return False
    
    @staticmethod
    async def update_report_translation(report_id: str, translation_data: Dict[str, Any]) -> bool:
        """
        Update report with translation results.
        
        Args:
            report_id: Report UUID
            translation_data: Translation results
            
        Returns:
            True if updated successfully, False otherwise
        """
        if not is_database_configured():
            return False
        
        try:
            import json
            from .models import Report
            
            async with get_session() as session:
                stmt = select(Report).where(Report.id == report_id)
                result = await session.execute(stmt)
                report = result.scalar_one_or_none()
                
                if not report:
                    return False
                
                report.translation_results = json.dumps(translation_data)
                report.has_translation = "translated_findings" in translation_data
                report.has_analysis = "enhanced_impressions" in translation_data
                
                await session.commit()
                
                logger.info(
                    "Report translation results updated",
                    report_id=report_id
                )
                
                return True
                
        except Exception as e:
            logger.error(
                "Error updating report translation results",
                report_id=report_id,
                error_type=type(e).__name__,
                error_message=str(e)
            )
            return False
    
    @staticmethod
    async def link_entities_to_report(report_id: str, entity_ids: List[str]) -> bool:
        """
        Link entities to a report in the many-to-many relationship table.
        
        Args:
            report_id: Report UUID
            entity_ids: List of entity UUIDs to link
            
        Returns:
            True if linked successfully, False otherwise
        """
        if not is_database_configured() or not entity_ids:
            return False
        
        try:
            from .models import ReportEntity, Report, Entity
            
            async with get_session() as session:
                # Verify report exists
                report_stmt = select(Report).where(Report.id == report_id)
                report_result = await session.execute(report_stmt)
                if not report_result.scalar_one_or_none():
                    return False
                
                # Remove existing links for this report
                delete_stmt = select(ReportEntity).where(ReportEntity.report_id == report_id)
                existing_result = await session.execute(delete_stmt)
                existing_links = existing_result.scalars().all()
                for link in existing_links:
                    await session.delete(link)
                
                # Create new links
                links_created = 0
                for entity_id in entity_ids:
                    # Verify entity exists
                    entity_stmt = select(Entity).where(Entity.id == entity_id)
                    entity_result = await session.execute(entity_stmt)
                    if entity_result.scalar_one_or_none():
                        link = ReportEntity(
                            report_id=report_id,
                            entity_id=entity_id
                        )
                        session.add(link)
                        links_created += 1
                
                await session.commit()
                
                logger.info(
                    "Entities linked to report",
                    report_id=report_id,
                    entities_linked=links_created
                )
                
                return True
                
        except Exception as e:
            logger.error(
                "Error linking entities to report",
                report_id=report_id,
                error_type=type(e).__name__,
                error_message=str(e)
            )
            return False
    
    @staticmethod
    async def get_report_entities(report_id: str) -> List[Entity]:
        """
        Get all entities linked to a report.
        
        Args:
            report_id: Report UUID
            
        Returns:
            List of Entity objects linked to the report
        """
        if not is_database_configured():
            return []
        
        try:
            from .models import Report
            
            async with get_session() as session:
                stmt = select(Report).where(Report.id == report_id).options(selectinload(Report.entities))
                result = await session.execute(stmt)
                report = result.scalar_one_or_none()
                
                if not report:
                    return []
                
                return list(report.entities)
                
        except Exception as e:
            logger.error(
                "Error retrieving report entities",
                report_id=report_id,
                error_type=type(e).__name__,
                error_message=str(e)
            )
            return []
    
    @staticmethod
    async def delete_report_cascade(report_id: str) -> bool:
        """
        Delete a report and all associated database records.
        
        Deletes in the following order to avoid foreign key constraint violations:
        1. ReportEntity associations (many-to-many links)
        2. Report record
        3. Optionally clean up orphaned entities (entities with no remaining reports)
        
        Args:
            report_id: Report UUID to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        if not is_database_configured():
            logger.debug("Database not configured, skipping report deletion", report_id=report_id)
            return True
        
        try:
            from .models import Report, ReportEntity, Entity
            
            async with get_session() as session:
                # Convert report_id to proper UUID format if needed
                try:
                    from uuid import UUID
                    if isinstance(report_id, str):
                        report_uuid = UUID(report_id)
                    else:
                        report_uuid = report_id
                except ValueError:
                    logger.error("Invalid report ID format", report_id=report_id)
                    return False
                
                # First verify the report exists
                report_stmt = select(Report).where(Report.id == report_uuid)
                report_result = await session.execute(report_stmt)
                report = report_result.scalar_one_or_none()
                
                if not report:
                    logger.warning("Report not found in database", report_id=report_id)
                    return False
                
                # Get associated entities before deletion for potential cleanup
                entity_stmt = select(Entity).join(ReportEntity).where(ReportEntity.report_id == report_uuid)
                entity_result = await session.execute(entity_stmt)
                associated_entities = entity_result.scalars().all()
                
                logger.info(
                    "Starting cascade deletion for report",
                    report_id=report_id,
                    report_uuid=str(report_uuid),
                    filename=report.filename,
                    associated_entities_count=len(associated_entities)
                )
                
                # Step 1: Check which entities will be orphaned BEFORE deleting associations
                orphaned_entities = []
                for entity in associated_entities:
                    remaining_links_stmt = (
                        select(func.count())
                        .select_from(ReportEntity)
                        .where(ReportEntity.entity_id == entity.id)
                    )
                    remaining_count = await session.execute(remaining_links_stmt)
                    link_count = remaining_count.scalar_one()

                    if link_count == 1:
                        orphaned_entities.append(entity)
                
                # Step 2: Delete ReportEntity associations using bulk delete
                delete_associations_stmt = delete(ReportEntity).where(ReportEntity.report_id == report_uuid)
                associations_result = await session.execute(delete_associations_stmt)
                await session.flush()

                associations_deleted = associations_result.rowcount
                if associations_deleted is None or associations_deleted < 0:
                    associations_deleted = len(associated_entities)
                
                # Step 3: Delete the Report record
                delete_report = session.delete(report)
                if asyncio.iscoroutine(delete_report):
                    await delete_report
                
                # Step 4: Clean up orphaned entities (entities with no remaining reports)
                orphaned_entities_cleaned = 0
                for entity in orphaned_entities:
                    # Delete the orphaned entity (translations will cascade delete due to relationship)
                    delete_entity = session.delete(entity)
                    if asyncio.iscoroutine(delete_entity):
                        await delete_entity
                    orphaned_entities_cleaned += 1
                    logger.debug(
                        "Cleaned up orphaned entity",
                        entity_id=str(entity.id),
                        entity_text=entity.text,
                        entity_type=entity.type
                    )
                
                await session.commit()
                
                logger.info(
                    "Successfully deleted report and associated records",
                    report_id=report_id,
                    report_uuid=str(report_uuid),
                    associations_deleted=associations_deleted,
                    orphaned_entities_cleaned=orphaned_entities_cleaned,
                    total_entities_before=len(associated_entities),
                    orphaned_entities_identified=len(orphaned_entities)
                )
                
                return True
                
        except Exception as e:
            logger.error(
                "Error during cascade deletion of report",
                report_id=report_id,
                error_type=type(e).__name__,
                error_message=str(e)
            )
            return False
