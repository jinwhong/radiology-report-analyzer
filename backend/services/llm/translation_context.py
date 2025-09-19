"""
Translation context building utilities for enhanced LLM translation.
Provides context and examples from the entity database to improve translation quality.
"""

import logging
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass

from database.service import DatabaseService
from services.ner.ner_service import NERService
from services.ner.schemas import EntityType, TextSegment
from core.logging_utils import ContextLogger

# Initialize structured logger with request context support
logger = ContextLogger(logging.getLogger(__name__))


@dataclass
class TranslationContext:
    """Context information for enhanced translation"""
    existing_translations: Dict[str, str]  # entity_text -> translation
    examples: List[Dict[str, str]]  # Example translations for context
    entity_types_present: Set[str]  # Types of entities found in text
    cache_hit_rate: float  # Percentage of entities with existing translations
    entities_total: int  # Total number of entities extracted from findings
    entities: List[Dict[str, str]] = None  # Original entities with text, type, and difficulty
    entities_requiring_translation: List[Dict[str, str]] = None  # High-difficulty entities without translations


class TranslationContextBuilder:
    """Builds enhanced context for LLM translation from database"""
    
    def __init__(self):
        self.ner_service = NERService()
        
    async def build_context(
        self, 
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> TranslationContext:
        """
        Build translation context from findings by extracting entities and looking up existing translations.
        
        Args:
            findings: Report findings organized by body part
            
        Returns:
            TranslationContext with existing translations and examples
        """
        logger.info(
            "Building translation context from findings",
            total_body_parts=len(findings),
            total_findings=sum(len(f) for f in findings.values())
        )
        
        # Extract all entities from the findings
        entities = await self._extract_entities_from_findings(findings)
        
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
        
        # Filter entities by difficulty >= 6 (only high-difficulty entities need translation)
        high_difficulty_entities = [e for e in entities if e.get('difficulty', 0) >= 6]
        
        # Get existing translations for high-difficulty entities
        existing_translations = await DatabaseService.get_translations_bulk(high_difficulty_entities, min_difficulty=6)
        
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
        
        # Get examples for context (mixed from different types)
        examples = await self._get_contextual_examples(entity_types)
        
        # Calculate cache hit rate (based on high-difficulty entities only)
        cache_hit_rate = len(existing_translations) / len(high_difficulty_entities) if high_difficulty_entities else 0.0
        
        logger.info(
            "Translation context built successfully",
            entities_total=len(entities),
            high_difficulty_entities=len(high_difficulty_entities),
            entities_cached=len(existing_translations),
            entities_requiring_translation=len(entities_requiring_translation),
            cache_hit_rate=cache_hit_rate,
            examples_count=len(examples),
            entity_types=list(entity_types)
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
    
    async def _extract_entities_from_findings(
        self,
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """Extract entities from all findings text using batch NER when possible"""
        entities = await self._extract_entities_batch_preferred(findings)
        if entities is None:
            entities = await self._extract_entities_from_findings_individual(findings)

        # Remove duplicates while preserving order (and keeping highest difficulty)
        unique_entities = []
        seen = {}
        for entity in entities:
            key = (entity['text'], entity['type'])
            if key not in seen:
                seen[key] = entity
                unique_entities.append(entity)
            else:
                if entity.get('difficulty', 0) > seen[key].get('difficulty', 0):
                    idx = unique_entities.index(seen[key])
                    unique_entities[idx] = entity
                    seen[key] = entity

        logger.debug(
            "Extracted unique entities from findings",
            unique_entities_count=len(unique_entities),
            total_entities_before_dedup=len(entities),
            entity_types_found=list({e['type'] for e in unique_entities})
        )
        return unique_entities

    async def _extract_entities_batch_preferred(
        self,
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> Optional[List[Dict[str, Any]]]:
        """Use batch NER extraction first; return None to trigger fallback on error"""
        segments: List[TextSegment] = []
        for body_part, finding_list in findings.items():
            for idx, finding in enumerate(finding_list):
                text = finding.get('description', '')
                if not text:
                    continue
                segment_id = f"{body_part}_{idx}"
                segments.append(TextSegment(
                    text=text,
                    segment_id=segment_id,
                    section_type="findings"
                ))

        if not segments:
            logger.debug("No finding descriptions available for entity extraction")
            return []

        try:
            logger.debug(
                "Extracting entities using batch NER",
                segment_count=len(segments)
            )
            batch_response = await self.ner_service.extract_entities_batch(
                segments=segments,
                include_confidence=False
            )
        except Exception as e:
            logger.warning(
                "Batch NER extraction failed, falling back to individual processing",
                error_type=type(e).__name__,
                error_message=str(e)
            )
            return None

        batch_results = batch_response.results if batch_response else []
        if not batch_results:
            logger.debug("Batch NER returned no results for findings")
            return []

        if len(batch_results) != len(segments):
            logger.warning(
                "Batch NER result count mismatch, falling back to individual extraction",
                result_count=len(batch_results),
                segment_count=len(segments)
            )
            return None

        invalid_models = {
            "batch_parse_error",
            "batch_extract_error",
            "batch_unexpected_error",
            "fallback_error"
        }
        if any(getattr(result, 'model_used', '') in invalid_models for result in batch_results):
            logger.warning("Batch NER reported parsing errors, falling back to individual extraction")
            return None

        entities: List[Dict[str, Any]] = []
        for result in batch_results:
            for entity in result.entities:
                entities.append({
                    'text': entity.text,
                    'type': entity.type,
                    'difficulty': entity.difficulty
                })

        logger.debug(
            "Batch NER extraction completed",
            segments_processed=len(segments),
            entities_found=len(entities)
        )
        return entities

    async def _extract_entities_from_findings_individual(
        self,
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """Fallback to individual NER extraction per finding"""
        entities: List[Dict[str, Any]] = []

        for body_part, finding_list in findings.items():
            for finding in finding_list:
                text = finding.get('description', '')
                if not text:
                    continue
                try:
                    ner_result = await self.ner_service.extract_entities(text, include_confidence=False)
                    for entity in ner_result.entities:
                        entities.append({
                            'text': entity.text,
                            'type': entity.type,
                            'difficulty': entity.difficulty
                        })
                except Exception as e:
                    logger.warning(
                        "Failed to extract entities from finding",
                        finding_text=text[:100] + "..." if len(text) > 100 else text,
                        body_part=body_part,
                        error_type=type(e).__name__,
                        error_message=str(e)
                    )
                    continue

        logger.debug(
            "Individual NER extraction completed",
            entities_found=len(entities)
        )
        return entities

    async def _get_contextual_examples(
        self, 
        entity_types: Set[str], 
        examples_per_type: int = 2
    ) -> List[Dict[str, str]]:
        """Get example translations for context, prioritizing entity types present in the text"""
        examples = []
        
        # Get examples for each entity type present
        for entity_type in entity_types:
            try:
                type_examples = await DatabaseService.get_translation_examples(
                    entity_type, 
                    limit=examples_per_type,
                    min_difficulty=6
                )
                examples.extend(type_examples)
            except Exception as e:
                logger.warning(
                    "Failed to get examples for entity type",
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
                        type_examples = await DatabaseService.get_translation_examples(
                            entity_type, 
                            limit=1,
                            min_difficulty=6
                        )
                        examples.extend(type_examples)
                        if len(examples) >= 5:
                            break
                    except Exception as e:
                        logger.warning(
                            "Failed to get fallback examples for entity type",
                            entity_type=entity_type,
                            error_type=type(e).__name__,
                            error_message=str(e)
                        )
                        continue
        
        logger.debug(
            "Retrieved contextual examples",
            examples_retrieved=len(examples),
            examples_returned=min(len(examples), 8),
            entity_types_processed=list(entity_types)
        )
        return examples[:8]  # Limit to 8 examples to keep prompt manageable
    
    def format_context_for_prompt(self, context: TranslationContext) -> str:
        """
        Format the translation context into a string suitable for LLM prompts.
        
        Args:
            context: TranslationContext to format
            
        Returns:
            Formatted context string for inclusion in prompts
        """
        if not context.existing_translations and not context.entities_requiring_translation:
            return ""
        
        prompt_parts = []
        
        # Add existing translations for this specific text
        if context.existing_translations:
            prompt_parts.append("EXISTING TRANSLATIONS TO USE:")
            for entity_text, translation in context.existing_translations.items():
                prompt_parts.append(f"• {entity_text} → {translation}")
            prompt_parts.append("")
        
        # Add entities requiring translation
        if context.entities_requiring_translation:
            prompt_parts.append("ENTITIES REQUIRING TRANSLATION (difficulty ≥ 6):")
            for entity in context.entities_requiring_translation:
                prompt_parts.append(f"• {entity['text']} ({entity['type']}, difficulty: {entity['difficulty']})")
            prompt_parts.append("")
        
        # Add instruction
        prompt_parts.append(
            "Instructions:\n"
            "1. Use the existing translations above when these exact medical terms appear in the text.\n"
            "2. Create new translations for the entities listed as requiring translation.\n"
            "3. Do NOT translate entities with difficulty < 6 (common/simple terms).\n"
            "4. Include all translated entities in the 'entity_translations' field of your response."
        )
        
        return "\n".join(prompt_parts)
    
    async def extract_translation_mappings(
        self, 
        original_findings: Dict[str, List[Dict[str, Any]]], 
        translated_findings: Dict[str, List[Any]]
    ) -> List[Dict[str, Any]]:
        """
        Extract entity-translation mappings from the LLM translation output.
        
        Args:
            original_findings: Original medical findings
            translated_findings: LLM translated findings
            
        Returns:
            List of translation mappings to save to database
        """
        logger.info(
            "Extracting translation mappings from LLM output",
            body_parts_count=len(translated_findings),
            body_parts=list(translated_findings.keys())
        )
        
        mappings = []
        
        # Extract entities from original text
        original_entities = await self._extract_entities_from_findings(original_findings)
        
        # For each translated finding, try to extract patient-friendly translations
        for body_part, translated_list in translated_findings.items():
            original_list = original_findings.get(body_part, [])
            
            for i, translated_item in enumerate(translated_list):
                if i < len(original_list):
                    original_text = original_list[i].get('description', '')
                    
                    # Get patient-friendly description
                    if hasattr(translated_item, 'patient_friendly_description'):
                        patient_friendly = translated_item.patient_friendly_description
                    elif isinstance(translated_item, dict):
                        patient_friendly = translated_item.get('patient_friendly_description', '')
                    else:
                        continue
                    
                    # Try to map entities from original to patient-friendly terms
                    try:
                        mappings.extend(
                            await self._extract_entity_mappings(original_text, patient_friendly)
                        )
                    except Exception as e:
                        logger.warning(
                            "Failed to extract mappings from finding",
                            body_part=body_part,
                            finding_index=i,
                            error_type=type(e).__name__,
                            error_message=str(e)
                        )
                        continue
        
        logger.info(
            "Translation mappings extraction completed",
            mappings_extracted=len(mappings),
            success=True
        )
        return mappings
    
    async def _extract_entity_mappings(
        self, 
        original_text: str, 
        patient_friendly_text: str
    ) -> List[Dict[str, Any]]:
        """
        Extract entity-translation mappings between original and patient-friendly text.
        
        Uses multiple extraction strategies to identify how medical terms are translated
        into patient-friendly language.
        """
        mappings = []
        
        try:
            # Extract entities from original text
            ner_result = await self.ner_service.extract_entities(original_text, include_confidence=False)
            
            for entity in ner_result.entities:
                extracted_mapping = await self._extract_single_entity_mapping(
                    entity, original_text, patient_friendly_text
                )
                if extracted_mapping:
                    mappings.append(extracted_mapping)
        
        except Exception as e:
            logger.warning(
                "Failed to extract entity mappings",
                original_text_length=len(original_text),
                patient_friendly_text_length=len(patient_friendly_text),
                error_type=type(e).__name__,
                error_message=str(e)
            )
        
        return mappings
    
    async def _extract_single_entity_mapping(
        self, 
        entity: Any, 
        original_text: str, 
        patient_friendly_text: str
    ) -> Optional[Dict[str, Any]]:
        """
        Extract translation mapping for a single entity using multiple strategies.
        
        Args:
            entity: Extracted entity object
            original_text: Original medical text
            patient_friendly_text: Translated patient-friendly text
            
        Returns:
            Mapping dictionary if extraction successful, None otherwise
        """
        import re
        from difflib import SequenceMatcher
        
        entity_text = entity.text.lower().strip()
        patient_lower = patient_friendly_text.lower()
        
        # Strategy 1: Standard parenthetical pattern "translation (medical_term)"
        pattern1 = rf'([^(]+?)\s*\(\s*{re.escape(entity_text)}\s*\)'
        match1 = re.search(pattern1, patient_lower)
        
        if match1:
            translation = match1.group(1).strip()
            if self._validate_translation(translation, entity_text):
                return {
                    'entity_text': entity.text,
                    'entity_type': entity.type,
                    'translation': translation,
                    'context_notes': 'Extracted from parenthetical pattern',
                    'difficulty': getattr(entity, 'difficulty', 5),
                    'confidence': 0.9
                }
        
        # Strategy 2: Reverse parenthetical pattern "(medical_term) translation"
        pattern2 = rf'\(\s*{re.escape(entity_text)}\s*\)\s*([^.]*?)(?:[.;,]|$)'
        match2 = re.search(pattern2, patient_lower)
        
        if match2:
            translation = match2.group(1).strip()
            if self._validate_translation(translation, entity_text):
                return {
                    'entity_text': entity.text,
                    'entity_type': entity.type,
                    'translation': translation,
                    'context_notes': 'Extracted from reverse parenthetical pattern',
                    'difficulty': getattr(entity, 'difficulty', 5),
                    'confidence': 0.8
                }
        
        # Strategy 3: Context-based extraction for common medical patterns
        if entity.type in ['ANATOMY', 'FINDING', 'CONDITION']:
            context_mapping = self._extract_from_context_patterns(
                entity_text, patient_lower, entity.type
            )
            if context_mapping:
                return {
                    'entity_text': entity.text,
                    'entity_type': entity.type,
                    'translation': context_mapping,
                    'context_notes': 'Extracted from context patterns',
                    'difficulty': getattr(entity, 'difficulty', 5),
                    'confidence': 0.7
                }
        
        return None
    
    def _validate_translation(self, translation: str, entity_text: str) -> bool:
        """
        Validate that extracted translation is reasonable.
        
        Args:
            translation: Extracted translation text
            entity_text: Original entity text
            
        Returns:
            True if translation appears valid, False otherwise
        """
        if not translation or len(translation) < 2:
            return False
        
        # Remove common noise words
        translation_clean = translation.strip().lower()
        noise_words = ['the', 'a', 'an', 'this', 'that', 'these', 'those', 'of', 'in', 'on', 'at']
        
        # Don't accept translations that are just noise words
        if translation_clean in noise_words:
            return False
        
        # Don't accept translations that are just the entity text
        if translation_clean == entity_text.lower():
            return False
        
        # Don't accept overly long translations (likely context, not translation)
        if len(translation.split()) > 8:
            return False
        
        # Don't accept translations with excessive punctuation or numbers
        if len([c for c in translation if c in '.,;:!?()[]{}']) > len(translation) // 4:
            return False
        
        return True
    
    def _extract_from_context_patterns(
        self, 
        entity_text: str, 
        patient_text: str, 
        entity_type: str
    ) -> Optional[str]:
        """
        Extract translations using context-specific patterns.
        
        Args:
            entity_text: Original medical entity text
            patient_text: Patient-friendly text
            entity_type: Type of medical entity
            
        Returns:
            Extracted translation or None
        """
        import re
        
        # Pattern for anatomy parts: "bone" -> "bone (vertebra)"
        if entity_type == 'ANATOMY':
            # Look for "part of the X" or "X bone/tissue/area"
            patterns = [
                rf'([a-zA-Z\s]+?)\s+\({re.escape(entity_text)}\)',
                rf'({entity_text}[a-zA-Z\s]*?)\s+(?:bone|tissue|area|region)',
                rf'(?:part of (?:the\s+)?)?([a-zA-Z\s]+?)\s+called\s+{re.escape(entity_text)}'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, patient_text, re.IGNORECASE)
                if match:
                    translation = match.group(1).strip()
                    if self._validate_translation(translation, entity_text):
                        return translation
        
        # Pattern for findings: "consolidation" -> "area where lung tissue has become more solid"
        elif entity_type == 'FINDING':
            # Look for descriptive explanations
            patterns = [
                rf'(?:area|region|spot|location)\s+where\s+([^(]*?)\s+\({re.escape(entity_text)}\)',
                rf'([^(]*?)\s+\({re.escape(entity_text)}\)\s+(?:seen|found|observed)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, patient_text, re.IGNORECASE)
                if match:
                    translation = match.group(1).strip()
                    if self._validate_translation(translation, entity_text):
                        return translation
        
        return None