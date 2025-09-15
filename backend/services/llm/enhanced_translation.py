"""
Database-enhanced translation service that leverages existing translations 
and builds a knowledge base for improved performance and consistency.
"""

import logging
import time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from functools import lru_cache
from datetime import datetime, timedelta

from services.llm.translation import TranslationService, TranslationResult
from api.schemas.llm import TranslationResponse
from services.llm.translation_context import TranslationContextBuilder, TranslationContext
from services.llm.prompts import get_prompt
from database.service import DatabaseService
from core.logging_utils import ContextLogger
from core.middleware import DatabaseMetricsMiddleware, LLMMetricsContext

# Langfuse imports for span management
try:
    from langfuse import get_client
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False

# Initialize structured logger with request context support
logger = ContextLogger(logging.getLogger(__name__))


@dataclass
class CacheEntry:
    """Cache entry with timestamp for TTL management"""
    data: Any
    timestamp: datetime
    
    def is_expired(self, ttl_seconds: int = 3600) -> bool:
        """Check if cache entry is expired (default 1 hour TTL)"""
        return datetime.now() - self.timestamp > timedelta(seconds=ttl_seconds)


class TranslationCache:
    """In-memory cache for translation lookups with TTL support"""
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, CacheEntry] = {}
        self._access_order: List[str] = []  # For LRU eviction
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache if exists and not expired"""
        if key not in self._cache:
            return None
        
        entry = self._cache[key]
        if entry.is_expired(self.ttl_seconds):
            self._remove(key)
            return None
        
        # Update access order for LRU
        self._access_order.remove(key)
        self._access_order.append(key)
        return entry.data
    
    def set(self, key: str, value: Any) -> None:
        """Set value in cache with current timestamp"""
        # Remove existing entry if present
        if key in self._cache:
            self._access_order.remove(key)
        
        # Add new entry
        self._cache[key] = CacheEntry(data=value, timestamp=datetime.now())
        self._access_order.append(key)
        
        # Evict oldest entries if cache is full
        while len(self._cache) > self.max_size:
            oldest_key = self._access_order.pop(0)
            del self._cache[oldest_key]
    
    def _remove(self, key: str) -> None:
        """Remove entry from cache"""
        if key in self._cache:
            del self._cache[key]
            self._access_order.remove(key)
    
    def clear_expired(self) -> int:
        """Remove all expired entries and return count removed"""
        expired_keys = [
            key for key, entry in self._cache.items() 
            if entry.is_expired(self.ttl_seconds)
        ]
        
        for key in expired_keys:
            self._remove(key)
        
        return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            'size': len(self._cache),
            'max_size': self.max_size,
            'ttl_seconds': self.ttl_seconds,
            'expired_count': len([
                entry for entry in self._cache.values() 
                if entry.is_expired(self.ttl_seconds)
            ])
        }


@dataclass
class EnhancedTranslationResult(TranslationResult):
    """Extended translation result with database integration metrics"""
    cache_hit_rate: float = 0.0
    entities_cached: int = 0
    entities_total: int = 0
    new_translations_saved: int = 0
    context_examples_used: int = 0
    memory_cache_hits: int = 0
    memory_cache_misses: int = 0
    entity_translations: Dict[str, str] = None  # Entity text -> translation mapping
    extracted_entities: Dict[str, Any] = None  # NER-formatted entities for saving to report


class DatabaseEnhancedTranslationService(TranslationService):
    """
    Enhanced translation service that integrates with the entity database
    to reuse existing translations and build translation knowledge.
    """
    
    def __init__(self, translation_mode: str = "grouped", difficulty_threshold: int = 6):
        """
        Initialize enhanced translation service.
        
        Args:
            translation_mode: Translation mode - "individual", "batch", or "grouped"
            difficulty_threshold: Minimum difficulty level for context inclusion (default 6)
        """
        super().__init__(translation_mode)
        self.context_builder = TranslationContextBuilder()
        self._current_context = None  # Store context for prompt methods
        self.difficulty_threshold = difficulty_threshold  # Configurable threshold
        
        # Initialize caches
        self.translation_cache = TranslationCache(max_size=1000, ttl_seconds=3600)  # 1 hour TTL
        self.examples_cache = TranslationCache(max_size=200, ttl_seconds=1800)  # 30 min TTL
        
        # Cache statistics
        self._cache_hits = 0
        self._cache_misses = 0
        
        # Initialize Langfuse client
        self.langfuse = None
        if LANGFUSE_AVAILABLE:
            try:
                self.langfuse = get_client()
            except Exception as e:
                logger.warning(f"Failed to initialize Langfuse client in translation service: {e}")
    
    def get_single_prompt(self) -> str:
        """Get enhanced single translation prompt with context support"""
        base_prompt = get_prompt("translation", "enhanced_single")
        if self._current_context:
            context_str = self.context_builder.format_context_for_prompt(self._current_context)
            return base_prompt.format(context=context_str)
        else:
            return base_prompt.format(context="")
    
    def get_batch_prompt(self) -> str:
        """Get enhanced batch translation prompt with context support"""
        base_prompt = get_prompt("translation", "enhanced_batch")
        if self._current_context:
            context_str = self.context_builder.format_context_for_prompt(self._current_context)
            return base_prompt.format(context=context_str)
        else:
            return base_prompt.format(context="")
    
    async def get_translations_bulk_cached(
        self, 
        entities: List[Dict[str, str]], 
        min_difficulty: int = 6
    ) -> Dict[str, str]:
        """Get translations with memory cache optimization and difficulty filtering"""
        translations = {}
        uncached_entities = []
        
        # Check cache first
        for entity in entities:
            cache_key = f"trans_{entity['text']}_{entity['type']}"
            cached_translation = self.translation_cache.get(cache_key)
            
            if cached_translation is not None:
                translations[entity['text']] = cached_translation
                self._cache_hits += 1
            else:
                uncached_entities.append(entity)
                self._cache_misses += 1
        
        # Get uncached translations from database with difficulty filtering
        if uncached_entities:
            db_translations = await DatabaseService.get_translations_bulk(
                uncached_entities, 
                min_difficulty=min_difficulty
            )
            translations.update(db_translations)
            
            # Cache the new translations
            for entity in uncached_entities:
                if entity['text'] in db_translations:
                    cache_key = f"trans_{entity['text']}_{entity['type']}"
                    self.translation_cache.set(cache_key, db_translations[entity['text']])
        
        return translations
    
    async def get_translation_examples_cached(
        self, 
        entity_type: str, 
        limit: int = 5,
        min_difficulty: int = 6
    ) -> List[Dict[str, str]]:
        """Get translation examples with memory cache optimization and difficulty filtering"""
        cache_key = f"examples_{entity_type}_{limit}_{min_difficulty}"
        cached_examples = self.examples_cache.get(cache_key)
        
        if cached_examples is not None:
            self._cache_hits += 1
            return cached_examples
        
        # Get from database and cache with difficulty filtering
        examples = await DatabaseService.get_translation_examples(
            entity_type, 
            limit, 
            min_difficulty=min_difficulty
        )
        self.examples_cache.set(cache_key, examples)
        self._cache_misses += 1
        
        return examples
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics"""
        return {
            'translation_cache': self.translation_cache.get_stats(),
            'examples_cache': self.examples_cache.get_stats(),
            'session_hits': self._cache_hits,
            'session_misses': self._cache_misses,
            'hit_rate': self._cache_hits / (self._cache_hits + self._cache_misses) if (self._cache_hits + self._cache_misses) > 0 else 0.0
        }
    
    def clear_expired_cache_entries(self) -> Dict[str, int]:
        """Clear expired entries from all caches"""
        return {
            'translation_expired': self.translation_cache.clear_expired(),
            'examples_expired': self.examples_cache.clear_expired()
        }
        
    async def translate_findings(
        self, 
        findings: Dict[str, List[Dict[str, Any]]],
        difficulty_threshold: Optional[int] = None
    ) -> EnhancedTranslationResult:
        """
        Translate medical findings with database enhancement.
        
        This method:
        1. Extracts entities from findings
        2. Looks up existing translations from database
        3. Builds enhanced context for LLM
        4. Performs translation with context
        5. Extracts and saves new translation mappings
        
        Args:
            findings: Medical findings organized by body part
            difficulty_threshold: Override the default difficulty threshold for this translation
            
        Returns:
            EnhancedTranslationResult with translation and database metrics
        """
        start_time = time.time()
        
        # Use provided threshold or fall back to instance default
        effective_threshold = difficulty_threshold if difficulty_threshold is not None else self.difficulty_threshold
        
        # Count input findings for logging
        total_findings = sum(len(finding_list) for finding_list in findings.values())
        body_parts = list(findings.keys())
        
        logger.info(
            f"Starting enhanced translation: {total_findings} findings across {len(body_parts)} body parts using '{self.translation_mode}' mode",
            total_findings=total_findings,
            body_parts_count=len(body_parts),
            body_parts=body_parts,
            translation_mode=self.translation_mode,
            difficulty_threshold=effective_threshold,
            custom_threshold=difficulty_threshold is not None
        )
        
        try:
            # Step 1: Build translation context with caching (add span management)
            logger.debug("Building translation context with database cache lookup")
            if self.langfuse:
                with self.langfuse.start_as_current_span(name="context-building") as context_span:
                    context_span.update_trace(
                        tags=["context-building", "database-lookup", "entity-extraction"]
                    )
                    with DatabaseMetricsMiddleware("build_translation_context"):
                        context = await self._build_context_with_cache(findings, effective_threshold)
            else:
                with DatabaseMetricsMiddleware("build_translation_context"):
                    context = await self._build_context_with_cache(findings, effective_threshold)
            
            logger.info(
                "Translation context built successfully",
                cache_hit_rate=context.cache_hit_rate,
                entities_cached=len(context.existing_translations),
                entity_types=list(context.entity_types_present),
                examples_count=len(context.examples)
            )
            
            # Calculate entity reuse metrics for business intelligence
            entities_reused_from_database = len(context.existing_translations)
            entities_requiring_llm_translation = context.entities_total - entities_reused_from_database
            
            logger.info(
                "Entity translation strategy determined",
                entities_total=context.entities_total,
                entities_reused_from_database=entities_reused_from_database,
                entities_requiring_llm_translation=entities_requiring_llm_translation,
                reuse_percentage=round((entities_reused_from_database / context.entities_total) * 100, 1) if context.entities_total else 0,
                database_efficiency=f"{entities_reused_from_database}/{context.entities_total} entities from cache"
            )
            
            # Store context for prompt methods
            self._current_context = context
            
            # Step 2: Check if we can fulfill some translations from cache
            enhanced_findings = await self._apply_cached_translations(findings, context)
            
            # Step 3: Perform LLM translation with enhanced context (add span management)
            logger.debug("Starting LLM translation with enhanced context")
            if self.langfuse:
                with self.langfuse.start_as_current_span(name="llm-translation") as translation_span:
                    translation_span.update_trace(
                        tags=["llm-translation", "patient-friendly", "medical-terminology"]
                    )
                    translation_result = await super().translate_findings(enhanced_findings)
            else:
                translation_result = await super().translate_findings(enhanced_findings)
            
            # Step 4: Use entity translations directly from LLM response and save new mappings
            entity_translations = translation_result.entity_translations or {}
            new_mappings_saved = 0
            if translation_result.success and entity_translations:
                logger.debug(f"Using entity translations directly from LLM response: {len(entity_translations)} mappings")
                try:
                    # Get original entities from context (avoid second NER call)
                    # We already extracted entities during context building, reuse them
                    original_entities = context.entities or []
                    if not original_entities:
                        # Fallback: re-extract if not available in context (this should not happen normally)
                        logger.warning("Entities not found in context, re-extracting (this should not happen)")
                        original_entities = await self.context_builder._extract_entities_from_findings(findings)
                    
                    # Create mappings from LLM entity translations and original entities
                    mappings = []
                    for entity in original_entities:
                        entity_text = entity['text']
                        if entity_text in entity_translations:
                            mappings.append({
                                'entity_text': entity_text,
                                'entity_type': entity['type'],
                                'translation': entity_translations[entity_text],
                                'difficulty': entity.get('difficulty', 6)  # Use original difficulty or default to 6
                            })
                    
                    logger.info(
                        "Entity-translation mappings prepared from LLM response",
                        mappings_prepared=len(mappings),
                        llm_translations_available=len(entity_translations),
                        success=True
                    )
                    
                    # Save new mappings to database (add span management)
                    if mappings:
                        logger.debug(f"Saving {len(mappings)} new translation mappings to database")
                        if self.langfuse:
                            with self.langfuse.start_as_current_span(name="entity-saving") as save_span:
                                save_span.update_trace(
                                    tags=["entity-saving", "database-write", "knowledge-building"]
                                )
                                with DatabaseMetricsMiddleware("save_translation_mappings"):
                                    new_mappings_saved = await DatabaseService.save_translation_mappings(mappings)
                        else:
                            with DatabaseMetricsMiddleware("save_translation_mappings"):
                                new_mappings_saved = await DatabaseService.save_translation_mappings(mappings)
                        
                        logger.info(
                            "Translation mappings saved to database",
                            new_mappings_saved=new_mappings_saved,
                            mappings_attempted=len(mappings),
                            success=True
                        )
                        
                        # Add business intelligence logging for new translations
                        logger.info(
                            "New entity translations processed by LLM",
                            entities_newly_translated=new_mappings_saved,
                            entities_attempted_for_translation=len(mappings),
                            llm_translation_success_rate=round((new_mappings_saved / len(mappings)) * 100, 1) if mappings else 0,
                            new_knowledge_added=f"{new_mappings_saved} new entity translations added to database"
                        )
                    else:
                        logger.info("No new translation mappings to save")
                        
                except Exception as e:
                    logger.error(
                        "Failed to save translation mappings", 
                        exc_info=True,
                        mappings_count=len(mappings) if 'mappings' in locals() else 0,
                        error_type=type(e).__name__,
                        error_message=str(e)
                    )
            elif translation_result.success:
                # Translation succeeded but no entity translations were provided by LLM
                logger.info("Translation completed but no entity translations were provided by LLM")
            
            # Step 5: Format extracted entities for NER viewer compatibility
            formatted_extracted_entities = None
            if translation_result.success and context.entities:
                formatted_extracted_entities = await self._format_entities_for_ner_viewer(findings, context.entities)
                logger.info(
                    "Formatted extracted entities for NER viewer",
                    entities_count=len(context.entities),
                    body_parts_with_entities=len(formatted_extracted_entities) if formatted_extracted_entities else 0
                )
            
            # Step 6: Create enhanced result
            duration = time.time() - start_time
            
            if translation_result.success:
                # Calculate final entity translation metrics
                entities_reused = len(context.existing_translations)
                entities_newly_translated = new_mappings_saved
                
                logger.info(
                    "Enhanced translation completed successfully",
                    cache_hit_rate=context.cache_hit_rate,
                    new_mappings_saved=new_mappings_saved,
                    duration_seconds=round(duration, 3),
                    provider_used=translation_result.provider_used,
                    entities_total=context.entities_total,
                    context_examples_used=len(context.examples),
                    memory_cache_hits=self._cache_hits,
                    memory_cache_misses=self._cache_misses
                )
                
                # Comprehensive entity translation breakdown for business intelligence
                logger.info(
                    "Translation process completed with entity breakdown",
                    entities_total=context.entities_total,
                    entities_reused_from_database=entities_reused,
                    entities_newly_translated_by_llm=entities_newly_translated,
                    entity_reuse_rate=round((entities_reused / context.entities_total) * 100, 1) if context.entities_total else 0,
                    new_translation_rate=round((entities_newly_translated / context.entities_total) * 100, 1) if context.entities_total else 0,
                    database_efficiency_summary=f"Reused {entities_reused}, Added {entities_newly_translated} out of {context.entities_total} total entities"
                )
            
            result = EnhancedTranslationResult(
                success=translation_result.success,
                translated_findings=translation_result.translated_findings,
                provider_used=translation_result.provider_used,
                error_message=translation_result.error_message,
                cache_hit_rate=context.cache_hit_rate,
                entities_cached=len(context.existing_translations),
                entities_total=context.entities_total,
                new_translations_saved=new_mappings_saved,
                context_examples_used=len(context.examples),
                memory_cache_hits=self._cache_hits,
                memory_cache_misses=self._cache_misses,
                entity_translations=entity_translations,
                extracted_entities=formatted_extracted_entities
            )
            
            # Clear context after successful translation
            self._current_context = None
            return result
                
        except Exception as e:
            duration = time.time() - start_time
            logger.error(
                "Enhanced translation failed",
                exc_info=True,
                duration_seconds=round(duration, 3),
                error_type=type(e).__name__,
                error_message=str(e),
                translation_mode=self.translation_mode,
                total_findings=total_findings,
                body_parts_count=len(body_parts)
            )
            
            # Clear context on error
            self._current_context = None
            
            return EnhancedTranslationResult(
                success=False,
                translated_findings={},
                provider_used="error",
                error_message=str(e),
                cache_hit_rate=0.0,
                entities_cached=0,
                entities_total=0,
                new_translations_saved=0,
                context_examples_used=0,
                memory_cache_hits=self._cache_hits,
                memory_cache_misses=self._cache_misses,
                entity_translations={}
            )
    
    async def _apply_cached_translations(
        self, 
        findings: Dict[str, List[Dict[str, Any]]], 
        context: TranslationContext
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Apply cached translations to findings where possible.
        
        For now, this returns the original findings unchanged, but could be enhanced
        to pre-substitute known translations to reduce LLM workload.
        
        Args:
            findings: Original findings
            context: Translation context with cached translations
            
        Returns:
            Potentially modified findings with some translations pre-applied
        """
        # TODO: In a future enhancement, we could:
        # 1. Replace known medical terms with their translations
        # 2. Mark which parts still need LLM translation
        # 3. Only send the untranslated parts to LLM
        
        # For now, return original findings - the context will be used in prompts
        return findings
    
    async def _build_context_with_cache(self, findings: Dict[str, List[Dict[str, Any]]], difficulty_threshold: int) -> TranslationContext:
        """
        Build translation context using cached database lookups for better performance.
        
        Args:
            findings: Report findings organized by body part
            difficulty_threshold: Minimum difficulty level for entity inclusion
            
        Returns:
            TranslationContext with existing translations and examples
        """
        logger.info(
            "Building translation context with memory cache",
            difficulty_threshold=difficulty_threshold
        )
        
        # Extract all entities from the findings
        entities = await self.context_builder._extract_entities_from_findings(findings)
        
        if not entities:
            logger.warning(
                "No entities extracted from findings", 
                findings_body_parts=list(findings.keys()),
                total_findings=sum(len(f) for f in findings.values())
            )
            return TranslationContext(
                existing_translations={},
                examples=[],
                entity_types_present=set(),
                cache_hit_rate=0.0,
                entities_total=0,
                entities=[],
                entities_requiring_translation=[]
            )
        
        # Filter entities by difficulty threshold (only high-difficulty entities need translation)
        high_difficulty_entities = [e for e in entities if e.get('difficulty', 0) >= difficulty_threshold]
        
        # Get existing translations using cached lookup for high-difficulty entities
        existing_translations = await self.get_translations_bulk_cached(high_difficulty_entities, min_difficulty=difficulty_threshold)
        
        # Identify entities requiring translation (high difficulty, no existing translation)
        entities_requiring_translation = []
        for entity in high_difficulty_entities:
            if entity['text'] not in existing_translations:
                entities_requiring_translation.append({
                    'text': entity['text'],
                    'type': entity['type'],
                    'difficulty': entity['difficulty']
                })
        
        # Get entity types present (from high-difficulty entities only)
        entity_types = {entity['type'] for entity in high_difficulty_entities}
        
        # Skip contextual examples - not needed
        examples = []
        
        # Calculate cache hit rate (based on high-difficulty entities only)
        cache_hit_rate = len(existing_translations) / len(high_difficulty_entities) if high_difficulty_entities else 0.0
        
        logger.info(
            "Translation context built successfully with cache",
            entities_total=len(entities),
            high_difficulty_entities=len(high_difficulty_entities),
            entities_cached=len(existing_translations),
            entities_requiring_translation=len(entities_requiring_translation),
            cache_hit_rate=cache_hit_rate,
            examples_count=len(examples),
            entity_types=list(entity_types),
            difficulty_threshold=difficulty_threshold
        )
        
        return TranslationContext(
            existing_translations=existing_translations,
            examples=examples,
            entity_types_present=entity_types,
            cache_hit_rate=cache_hit_rate,
            entities_total=len(entities),
            entities=entities,
            entities_requiring_translation=entities_requiring_translation
        )
    
    async def _get_contextual_examples_cached(
        self, 
        entity_types: set, 
        examples_per_type: int = 2,
        min_difficulty: int = 6
    ) -> List[Dict[str, str]]:
        """Get example translations for context using cached lookups with difficulty filtering"""
        examples = []
        
        # Get examples for each entity type present
        for entity_type in entity_types:
            try:
                type_examples = await self.get_translation_examples_cached(
                    entity_type, 
                    limit=examples_per_type,
                    min_difficulty=min_difficulty
                )
                examples.extend(type_examples)
            except Exception as e:
                logger.warning(
                    "Failed to get cached examples for entity type",
                    entity_type=entity_type,
                    error_type=type(e).__name__,
                    error_message=str(e)
                )
                continue
        
        # If we don't have enough examples, add some from common types
        if len(examples) < 5:
            common_types = ['BodyPart', 'ImagingFindings', 'Disease_Syndrome_Disorder']
            for entity_type in common_types:
                if entity_type not in entity_types:
                    try:
                        type_examples = await self.get_translation_examples_cached(
                            entity_type, 
                            limit=1,
                            min_difficulty=min_difficulty
                        )
                        examples.extend(type_examples)
                        if len(examples) >= 5:
                            break
                    except Exception as e:
                        logger.warning(
                            "Failed to get cached fallback examples for entity type",
                            entity_type=entity_type,
                            error_type=type(e).__name__,
                            error_message=str(e)
                        )
                        continue
        
        logger.debug(
            "Retrieved contextual examples from cache",
            examples_retrieved=len(examples),
            examples_returned=min(len(examples), 8),
            entity_types_processed=list(entity_types)
        )
        return examples[:8]  # Limit to 8 examples to keep prompt manageable
    
    async def _format_entities_for_ner_viewer(
        self, 
        findings: Dict[str, List[Dict[str, Any]]], 
        entities: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Format extracted entities in the format expected by the NER viewer.
        
        This matches the format produced by the NER service to ensure compatibility
        with the frontend NER viewer component.
        
        Args:
            findings: Report findings organized by body part
            entities: List of extracted entities from translation context
            
        Returns:
            Dictionary formatted for NER viewer with structure:
            {
                "body_part": [
                    {
                        "source_text": "finding description",
                        "entities": [{"text": "...", "type": "...", "confidence": ..., "difficulty": ...}],
                        "total_entities": count,
                        "entities_by_type": {"type": count},
                        "processing_time": seconds,
                        "model_used": "translation-extracted"
                    }
                ]
            }
        """
        try:
            # Group entities by the body part they came from
            entities_by_body_part = {}
            
            for body_part, finding_list in findings.items():
                body_part_entities = []
                
                for finding in finding_list:
                    finding_description = finding.get('description', '')
                    if not finding_description:
                        continue
                    
                    # Find entities that match this finding's text
                    matching_entities = [
                        {
                            "text": entity['text'],
                            "type": entity['type'],
                            "confidence": entity.get('confidence', 0.95),  # Default high confidence for translation-extracted
                            "difficulty": entity.get('difficulty', 6)
                        }
                        for entity in entities
                        if entity['text'].lower() in finding_description.lower()
                    ]
                    
                    if matching_entities:
                        # Count entities by type
                        entities_by_type = {}
                        for entity in matching_entities:
                            entity_type = entity['type']
                            entities_by_type[entity_type] = entities_by_type.get(entity_type, 0) + 1
                        
                        body_part_entities.append({
                            "source_text": finding_description,
                            "entities": matching_entities,
                            "total_entities": len(matching_entities),
                            "entities_by_type": entities_by_type,
                            "processing_time": 0.1,  # Minimal time since entities were extracted during translation
                            "model_used": "translation-context-extracted"
                        })
                
                if body_part_entities:
                    entities_by_body_part[body_part] = body_part_entities
            
            logger.info(
                "Successfully formatted entities for NER viewer",
                total_findings_processed=sum(len(finding_list) for finding_list in findings.values()),
                body_parts_with_entities=len(entities_by_body_part),
                total_entities_formatted=sum(
                    sum(result["total_entities"] for result in body_part_results)
                    for body_part_results in entities_by_body_part.values()
                )
            )
            
            return entities_by_body_part
            
        except Exception as e:
            logger.error(
                "Failed to format entities for NER viewer",
                exc_info=True,
                error_type=type(e).__name__,
                error_message=str(e),
                entities_count=len(entities),
                findings_count=sum(len(finding_list) for finding_list in findings.values())
            )
            return {}
    
