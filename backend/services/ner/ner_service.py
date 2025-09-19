import asyncio
import json
import logging
import time
from typing import Dict, List, Any, Optional

from services.llm.service import llm_service
# from services.llm.cost_calculator import calculate_cost, format_cost_summary, estimate_prompt_tokens
from services.ner.schemas import Entity, EntityType, NERResult, TextSegment, BatchNERResponse
from services.ner.prompts import create_ner_prompt, create_batch_ner_prompt
from app.config import settings
from database.service import DatabaseService

# Langfuse imports for span management
try:
    from langfuse import get_client
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False

logger = logging.getLogger(__name__)


class NERService:
    """Service for extracting Named Entities from radiology report text using LLM"""
    
    def __init__(self):
        """Initialize NER service"""
        # Initialize Langfuse client
        self.langfuse = None
        if LANGFUSE_AVAILABLE:
            try:
                self.langfuse = get_client()
            except Exception as e:
                logger.warning(f"Failed to initialize Langfuse client in NER service: {e}")
    
    async def extract_entities(
        self, 
        text: str,
        include_confidence: bool = True
    ) -> NERResult:
        """
        Extract medical entities from a single text segment.
        
        Args:
            text: Text to process for entity extraction
            include_confidence: Whether to include confidence scores
            
        Returns:
            NERResult with extracted entities
        """
        start_time = time.time()
        
        logger.info(f"Starting NER extraction for text segment ({len(text)} characters)")
        
        if not llm_service.is_configured():
            logger.warning("NER extraction failed: No LLM service configured")
            return NERResult(
                source_text=text,
                entities=[],
                total_entities=0,
                entities_by_type={},
                processing_time=0.0,
                model_used="none"
            )
        
        try:
            # Create prompt
            prompt = create_ner_prompt(text)
            
            # Generate response from LLM with span management
            if self.langfuse:
                with self.langfuse.start_as_current_span(name="ner-extraction") as ner_span:
                    ner_span.update_trace(
                        tags=["NER", "entity-extraction", "medical-entities"]
                    )
                    response = await llm_service.generate(prompt)
            else:
                response = await llm_service.generate(prompt)
            
            # Log the full raw response for debugging
            logger.debug(f"Raw LLM response for individual NER (length: {len(response.content)} chars)")
            logger.debug(f"Raw LLM response content: {response.content}")
            
            # Parse the JSON response
            entities = self._parse_llm_response(response.content, text, include_confidence)
            
            # Save entities to database if available
            if entities:
                try:
                    await DatabaseService.save_entities(entities)
                except Exception as db_error:
                    logger.warning(f"Failed to save entities to database: {db_error}")
                    # Continue even if database save fails
            
            duration = time.time() - start_time
            
            result = NERResult(
                source_text=text,
                entities=entities,
                total_entities=len(entities),
                entities_by_type=self._count_entities_by_type(entities),
                processing_time=duration,
                model_used=f"{response.provider}/{response.model}"
            )
            
            logger.info(
                f"NER extraction completed: {len(entities)} entities found "
                f"in {duration:.2f}s using {response.provider}/{response.model}"
            )
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"NER extraction failed after {duration:.2f}s: {e}")
            
            # Return empty result on error
            return NERResult(
                source_text=text,
                entities=[],
                total_entities=0,
                entities_by_type={},
                processing_time=duration,
                model_used="error"
            )
    
    async def extract_entities_batch(
        self,
        segments: List[TextSegment],
        include_confidence: bool = True,
        max_batch_size: Optional[int] = None
    ) -> BatchNERResponse:
        """
        Extract entities from multiple text segments using true batch processing.
        
        Args:
            segments: List of text segments to process
            include_confidence: Whether to include confidence scores
            max_batch_size: Maximum segments per batch (defaults to settings.ner_max_batch_size)
            
        Returns:
            BatchNERResponse with results for all segments
        """
        start_time = time.time()
        
        logger.info(f"Starting batch NER extraction for {len(segments)} segments")

        if max_batch_size is None:
            max_batch_size = settings.ner_max_batch_size
        
        if not llm_service.is_configured():
            logger.warning("Batch NER extraction failed: No LLM service configured")
            return BatchNERResponse(
                results=[],
                total_entities=0,
                entities_by_type={},
                processing_time=0.0
            )
        
        if not segments:
            logger.warning("No segments provided for batch processing")
            return BatchNERResponse(
                results=[],
                total_entities=0,
                entities_by_type={},
                processing_time=time.time() - start_time
            )
        
        try:
            # Calculate optimal batch size based on content and provider
            # This helps prevent truncation issues from the start
            provider_name = getattr(llm_service, 'current_provider', 'unknown')
            optimal_batch_size = self._calculate_optimal_batch_size(segments, provider_name)
            effective_batch_size = min(max_batch_size, optimal_batch_size)
            
            if effective_batch_size < max_batch_size:
                logger.info(f"Using optimal batch size {effective_batch_size} instead of requested {max_batch_size}")
            
            # Process segments in chunks
            all_results = []
            current_batch_size = effective_batch_size
            
            for i in range(0, len(segments), current_batch_size):
                chunk = segments[i:i + current_batch_size]
                try:
                    chunk_results = await self._process_batch_chunk(chunk, include_confidence)
                    all_results.extend(chunk_results)
                except ValueError as e:
                    if "truncated" in str(e).lower() and current_batch_size > 1:
                        # Extract response length from error message if available
                        import re
                        length_match = re.search(r'response length: (\d+)', str(e))
                        response_length = int(length_match.group(1)) if length_match else 0
                        
                        # Use intelligent batch size reduction
                        new_batch_size = self._get_recommended_batch_size(current_batch_size, response_length)
                        logger.warning(f"Truncation detected with batch size {current_batch_size}, reducing to {new_batch_size}")
                        current_batch_size = new_batch_size
                        
                        # Retry with smaller chunks
                        for j in range(i, min(i + len(chunk), len(segments)), current_batch_size):
                            small_chunk = segments[j:j + current_batch_size]
                            small_chunk_results = await self._process_batch_chunk(small_chunk, include_confidence)
                            all_results.extend(small_chunk_results)
                    else:
                        # Re-raise if we can't reduce batch size further
                        raise
            
            duration = time.time() - start_time
            
            batch_response = BatchNERResponse(
                results=all_results,
                processing_time=duration
            )
            
            logger.info(
                f"Batch NER extraction completed: {batch_response.total_entities} total entities "
                f"found across {len(segments)} segments in {duration:.2f}s"
            )
            
            return batch_response
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Batch NER extraction failed after {duration:.2f}s: {e}")
            
            return BatchNERResponse(
                results=[],
                total_entities=0,
                entities_by_type={},
                processing_time=duration
            )
    
    async def _process_batch_chunk(
        self,
        segments: List[TextSegment],
        include_confidence: bool = True
    ) -> List[NERResult]:
        """
        Process a chunk of segments using true batch processing.
        
        Args:
            segments: List of text segments to process (should be <= max_batch_size)
            include_confidence: Whether to include confidence scores
            
        Returns:
            List of NERResult objects for the processed segments
        """
        logger.debug(f"Processing batch chunk of {len(segments)} segments")
        
        try:
            # Ensure all segments have segment_id
            for i, segment in enumerate(segments):
                if not segment.segment_id:
                    segment.segment_id = f"segment_{i}"
            
            # Create batch prompt
            # Convert TextSegment objects to dict format expected by create_batch_ner_prompt
            segment_dicts = []
            for segment in segments:
                segment_dicts.append({
                    "text": segment.text,
                    "segment_id": segment.segment_id
                })
            
            batch_prompt = create_batch_ner_prompt(segment_dicts)
            
            # Generate response from LLM with span management
            if self.langfuse:
                with self.langfuse.start_as_current_span(name="ner-batch-extraction") as batch_ner_span:
                    batch_ner_span.update_trace(
                        tags=["NER", "batch-extraction", "medical-entities", f"batch-size-{len(segments)}"]
                    )
                    response = await llm_service.generate(batch_prompt)
            else:
                response = await llm_service.generate(batch_prompt)
            
            # Log the full raw response for debugging
            logger.info(f"Raw LLM response for batch NER (length: {len(response.content)} chars, provider: {response.provider}, model: {response.model})")
            logger.info(f"Raw LLM batch response content: {response.content}")
            
            # Check if response appears to be truncated
            if self._is_response_truncated(response.content):
                logger.warning(f"LLM response appears to be truncated (length: {len(response.content)} chars)")
                logger.warning(f"Current batch contains {len(segments)} segments")
                logger.warning("This will trigger fallback to individual processing or smaller batches")
                raise ValueError(f"Response truncated by LLM provider - response length: {len(response.content)} chars")
            
            # Parse the batch response
            results = self._parse_batch_llm_response(
                response.content, 
                segments, 
                include_confidence
            )
            
            # Check if batch parsing failed (indicated by error model names)
            batch_failed = any(
                result.model_used in ["batch_parse_error", "batch_extract_error", "batch_unexpected_error"]
                for result in results
            )
            
            if batch_failed:
                logger.warning("Batch parsing failed, falling back to individual processing")
                raise ValueError("Batch parsing failed, triggering fallback")
            
            # Update model information for all results
            model_name = f"{response.provider}/{response.model}"
            for result in results:
                result.model_used = model_name
            
            # Save all entities from batch to database
            all_entities = []
            for result in results:
                all_entities.extend(result.entities)
            
            if all_entities:
                try:
                    await DatabaseService.save_entities(all_entities)
                    logger.debug(f"Saved {len(all_entities)} entities from batch to database")
                except Exception as db_error:
                    logger.warning(f"Failed to save batch entities to database: {db_error}")
                    # Continue even if database save fails
            
            logger.debug(f"Batch chunk processing completed for {len(segments)} segments")
            return results
            
        except Exception as e:
            if "truncated" in str(e).lower():
                logger.warning(f"Batch processing failed due to truncation: {e}, falling back to individual processing")
                logger.info("This suggests the LLM provider has response length limits that are smaller than expected")
            else:
                logger.warning(f"Batch processing failed for chunk: {e}, falling back to individual processing")
            
        # Fallback to individual processing
        logger.info(f"Processing {len(segments)} segments individually as fallback")
        parallel_limit = max(1, settings.ner_max_batch_size)
        semaphore = asyncio.Semaphore(parallel_limit)

        async def _process_segment(index: int, segment: TextSegment) -> NERResult:
            try:
                logger.debug(f"Processing individual segment {index + 1}/{len(segments)}: {segment.segment_id}")
                async with semaphore:
                    return await self.extract_entities(
                        segment.text,
                        include_confidence=include_confidence
                    )
            except Exception as individual_error:
                logger.error(f"Individual processing also failed for segment {segment.segment_id}: {individual_error}")
                return NERResult(
                    source_text=segment.text,
                    entities=[],
                    total_entities=0,
                    entities_by_type={},
                    processing_time=0.0,
                    model_used="fallback_error"
                )

        results = await asyncio.gather(*[
            _process_segment(i, segment) for i, segment in enumerate(segments)
        ])

        return list(results)

    
    async def extract_from_report_findings(
        self,
        findings: Dict[str, List[Dict[str, Any]]],
        use_batch_processing: bool = False
    ) -> Dict[str, List[NERResult]]:
        """
        Extract entities from radiology report findings grouped by body part.
        
        Args:
            findings: Dictionary of findings grouped by body part
            use_batch_processing: Whether to use batch processing for efficiency
            
        Returns:
            Dictionary of NER results grouped by body part
        """
        logger.info(f"Starting NER extraction for report findings across {len(findings)} body parts (batch: {use_batch_processing})")
        
        if use_batch_processing:
            return await self._extract_from_report_findings_batch(findings)
        else:
            return await self._extract_from_report_findings_individual(findings)
    
    async def _extract_from_report_findings_individual(
        self,
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, List[NERResult]]:
        """Extract entities using individual processing (original method)."""
        results = {}
        
        for body_part, finding_list in findings.items():
            body_part_results = []
            
            for finding in finding_list:
                # Extract entities from the description
                if 'description' in finding and finding['description']:
                    result = await self.extract_entities(
                        finding['description']
                    )
                    body_part_results.append(result)
            
            if body_part_results:
                results[body_part] = body_part_results
        
        total_entities = sum(
            sum(result.total_entities for result in body_part_results)
            for body_part_results in results.values()
        )
        
        logger.info(f"Individual processing completed: {total_entities} total entities found")
        return results
    
    async def _extract_from_report_findings_batch(
        self,
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, List[NERResult]]:
        """Extract entities using batch processing for efficiency."""
        # Collect all finding descriptions into segments
        segments = []
        segment_mapping = []  # Track which segment belongs to which body_part and finding_index
        
        for body_part, finding_list in findings.items():
            for finding_idx, finding in enumerate(finding_list):
                if 'description' in finding and finding['description']:
                    segment_id = f"{body_part}_{finding_idx}"
                    segments.append(TextSegment(
                        text=finding['description'],
                        segment_id=segment_id,
                        section_type="findings"
                    ))
                    segment_mapping.append({
                        'body_part': body_part,
                        'finding_index': finding_idx,
                        'segment_id': segment_id
                    })
        
        if not segments:
            logger.info("No findings with descriptions found for batch processing")
            return {}
        
        # Process all segments in batch
        batch_response = await self.extract_entities_batch(segments)
        
        # Map results back to body parts
        results = {}
        
        # Initialize body parts structure
        for body_part in findings.keys():
            results[body_part] = []
        
        # Map batch results back to findings structure
        for i, result in enumerate(batch_response.results):
            if i < len(segment_mapping):
                mapping = segment_mapping[i]
                body_part = mapping['body_part']
                
                # Ensure the body_part list exists and has enough elements
                while len(results[body_part]) <= mapping['finding_index']:
                    results[body_part].append(None)
                
                results[body_part][mapping['finding_index']] = result
        
        # Clean up None values and empty lists
        cleaned_results = {}
        for body_part, body_part_results in results.items():
            # Filter out None values
            filtered_results = [r for r in body_part_results if r is not None]
            if filtered_results:
                cleaned_results[body_part] = filtered_results
        
        total_entities = sum(
            sum(result.total_entities for result in body_part_results)
            for body_part_results in cleaned_results.values()
        )
        
        logger.info(f"Batch processing completed: {total_entities} total entities found")
        return cleaned_results
    
    def _parse_llm_response(
        self, 
        response_content: str, 
        source_text: str,
        include_confidence: bool = True
    ) -> List[Entity]:
        """
        Parse LLM response and extract entities.
        
        Args:
            response_content: Raw response from LLM
            source_text: Original text that was processed
            include_confidence: Whether to include confidence scores
            
        Returns:
            List of Entity objects
        """
        try:
            # Log the raw response for debugging
            logger.debug(f"Parsing individual LLM response (length: {len(response_content)} chars)")
            logger.debug(f"Raw individual response content: {response_content}")
            
            # Try to extract JSON from the response
            # Sometimes LLMs wrap JSON in markdown code blocks
            content = response_content.strip()
            
            # Remove markdown code block wrapper if present
            if content.startswith('```json'):
                content = content[7:]
                logger.debug("Removed ```json wrapper from response")
            elif content.startswith('```'):
                content = content[3:]
                logger.debug("Removed ``` wrapper from response")
            
            if content.endswith('```'):
                content = content[:-3]
                logger.debug("Removed trailing ``` from response")
            
            # Find JSON object in the response
            start_idx = content.find('{')
            end_idx = content.rfind('}')
            
            if start_idx != -1 and end_idx != -1:
                json_str = content[start_idx:end_idx + 1]
                parsed_response = json.loads(json_str)
            else:
                # Fallback: try to parse the entire content as JSON
                parsed_response = json.loads(content)
            
            entities = []
            
            if 'entities' in parsed_response:
                for entity_data in parsed_response['entities']:
                    try:
                        # Get entity type (keep original casing from response)
                        entity_type_str = entity_data.get('type', '')
                        

                        
                        # Map the entity type to our enum
                        try:
                            entity_type = EntityType(entity_type_str)
                        except ValueError:
                            logger.warning(f"Unknown entity type: {entity_type_str}, skipping")
                            continue
                        
                        # Create entity object without position info
                        entity = Entity(
                            text=entity_data.get('text', ''),
                            type=entity_type,
                            confidence=entity_data.get('confidence', 0.0) if include_confidence else 1.0,
                            difficulty=entity_data.get('difficulty', 5)  # Default to medium difficulty
                        )
                        
                        # Basic validation - ensure we have text
                        if entity.text:
                            entities.append(entity)
                        else:
                            logger.warning(f"Skipping entity with empty text")
                    
                    except (ValueError, KeyError) as e:
                        logger.warning(f"Skipping invalid entity: {entity_data}, error: {e}")
                        continue
            
            logger.debug(f"Successfully parsed {len(entities)} entities from LLM response")
            return entities
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            logger.debug(f"Raw response content: {response_content}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error parsing LLM response: {e}")
            return []
    
    def _parse_batch_llm_response(
        self, 
        response_content: str, 
        segments: List[TextSegment],
        include_confidence: bool = True
    ) -> List[NERResult]:
        """
        Parse batch LLM response and convert to list of NERResult objects.
        
        Args:
            response_content: Raw batch response from LLM
            segments: Original text segments that were processed
            include_confidence: Whether to include confidence scores
            
        Returns:
            List of NERResult objects, one for each segment
        """
        try:
            # Log the raw response for debugging at start of parsing
            logger.info(f"Starting batch LLM response parsing (length: {len(response_content)} chars)")
            logger.info(f"Full raw batch response content: {response_content}")
            
            # Check for truncation at parsing level as well
            if self._is_response_truncated(response_content):
                logger.error("Response truncation detected during parsing - this should have been caught earlier")
                raise ValueError("Response appears to be truncated by LLM provider")
            
            # Create segment mapping for quick lookup
            segment_map = {}
            for i, segment in enumerate(segments):
                segment_id = segment.segment_id or f"segment_{i}"
                segment_map[segment_id] = {
                    'segment': segment,
                    'index': i
                }
            
            logger.debug(f"Created segment mapping for {len(segment_map)} segments: {list(segment_map.keys())}")
            
            # Parse JSON response with robust error handling
            content = response_content.strip()
            
            # Log raw response for debugging
            logger.debug(f"Raw batch response content (first 200 chars): {content[:200]}")
            
            # Remove markdown code block wrapper if present
            if content.startswith('```json'):
                content = content[7:]
                logger.debug("Removed ```json wrapper from batch response")
            elif content.startswith('```'):
                content = content[3:]
                logger.debug("Removed ``` wrapper from batch response")
            
            if content.endswith('```'):
                content = content[:-3]
                logger.debug("Removed trailing ``` from batch response")
            
            # Clean up the content
            content = content.strip()
            logger.debug(f"Cleaned content (first 200 chars): {content[:200]}")
            
            # Pre-process content to fix common JSON formatting issues
            logger.debug("Running malformed JSON preprocessing...")
            original_content = content
            content = self._preprocess_malformed_json(content)
            
            if content != original_content:
                logger.info("JSON preprocessing made changes to fix malformed content")
                logger.debug(f"Preprocessed content (first 200 chars): {content[:200]}")
            else:
                logger.debug("JSON preprocessing made no changes (content was already valid)")
            
            # Remove any leading/trailing non-JSON characters
            # Sometimes LLMs add explanatory text before/after JSON
            batch_response = None
            
            # Try multiple JSON extraction strategies
            json_extraction_strategies = [
                # Strategy 1: Handle OpenAI/provider wrapped responses
                lambda c: self._extract_from_wrapped_response(c),
                # Strategy 2: Find JSON array with brackets
                lambda c: self._extract_json_array(c),
                # Strategy 3: Find JSON object and convert to array
                lambda c: self._extract_json_object_as_array(c),
                # Strategy 4: Try parsing entire content as JSON
                lambda c: self._parse_entire_content_as_json(c),
                # Strategy 5: Extract JSON from mixed text
                lambda c: self._extract_json_from_mixed_text(c)
            ]
            
            for i, strategy in enumerate(json_extraction_strategies):
                try:
                    logger.debug(f"Trying JSON extraction strategy {i+1}")
                    batch_response = strategy(content)
                    if batch_response is not None:
                        logger.info(f"Successfully parsed JSON using strategy {i+1}")
                        logger.debug(f"Extracted data type: {type(batch_response)}, length: {len(batch_response) if isinstance(batch_response, list) else 'N/A'}")
                        break
                except Exception as e:
                    logger.debug(f"Strategy {i+1} failed: {e}")
                    continue
            
            if batch_response is None:
                raise ValueError("Could not extract valid JSON from response using any strategy")
            
            # Initialize results list with empty NERResults for all segments
            results = []
            for segment in segments:
                results.append(NERResult(
                    source_text=segment.text,
                    entities=[],
                    total_entities=0,
                    entities_by_type={},
                    processing_time=0.0,
                    model_used="batch"
                ))
            
            # Process each segment result from the batch response
            if isinstance(batch_response, list):
                for segment_data in batch_response:
                    try:
                        segment_id = segment_data.get('segment_id', '')
                        entities_data = segment_data.get('entities', [])
                        
                        # Find the corresponding segment
                        if segment_id in segment_map:
                            segment_info = segment_map[segment_id]
                            segment_index = segment_info['index']
                            segment_text = segment_info['segment'].text
                            
                            # Parse entities for this segment
                            entities = []
                            for entity_data in entities_data:
                                try:
                                    entity_type_str = entity_data.get('type', '')
                                    
                                    # Map the entity type to our enum
                                    try:
                                        entity_type = EntityType(entity_type_str)
                                    except ValueError:
                                        logger.warning(f"Unknown entity type: {entity_type_str}, skipping")
                                        continue
                                    
                                    # Create entity object
                                    entity = Entity(
                                        text=entity_data.get('text', ''),
                                        type=entity_type,
                                        confidence=entity_data.get('confidence', 0.0) if include_confidence else 1.0,
                                        difficulty=entity_data.get('difficulty', 5)
                                    )
                                    
                                    # Basic validation
                                    if entity.text:
                                        entities.append(entity)
                                    else:
                                        logger.warning(f"Skipping entity with empty text in segment {segment_id}")
                                
                                except (ValueError, KeyError) as e:
                                    logger.warning(f"Skipping invalid entity in segment {segment_id}: {entity_data}, error: {e}")
                                    continue
                            
                            # Update the result for this segment
                            results[segment_index] = NERResult(
                                source_text=segment_text,
                                entities=entities,
                                total_entities=len(entities),
                                entities_by_type=self._count_entities_by_type(entities),
                                processing_time=0.0,  # Will be set at batch level
                                model_used="batch"
                            )
                        else:
                            logger.warning(f"Segment ID {segment_id} not found in original segments")
                    
                    except (ValueError, KeyError) as e:
                        logger.warning(f"Skipping invalid segment data: {segment_data}, error: {e}")
                        continue
            
            logger.debug(f"Successfully parsed batch response for {len(results)} segments")
            return results
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse batch LLM response as JSON: {e}")
            logger.error(f"Raw batch response content (full): {response_content}")
            logger.warning("Batch JSON parsing failed, this will trigger fallback to individual processing")
            # Return empty results for all segments to trigger fallback
            return [
                NERResult(
                    source_text=segment.text,
                    entities=[],
                    total_entities=0,
                    entities_by_type={},
                    processing_time=0.0,
                    model_used="batch_parse_error"
                ) for segment in segments
            ]
        except ValueError as e:
            logger.error(f"Could not extract valid JSON from batch response: {e}")
            logger.error(f"Raw batch response content (full): {response_content}")
            logger.warning("Batch JSON extraction failed, this will trigger fallback to individual processing")
            # Return empty results for all segments to trigger fallback
            return [
                NERResult(
                    source_text=segment.text,
                    entities=[],
                    total_entities=0,
                    entities_by_type={},
                    processing_time=0.0,
                    model_used="batch_extract_error"
                ) for segment in segments
            ]
        except Exception as e:
            logger.error(f"Unexpected error parsing batch LLM response: {e}")
            logger.error(f"Raw batch response content (full): {response_content}")
            logger.warning("Unexpected batch processing error, this will trigger fallback to individual processing")
            # Return empty results for all segments to trigger fallback
            return [
                NERResult(
                    source_text=segment.text,
                    entities=[],
                    total_entities=0,
                    entities_by_type={},
                    processing_time=0.0,
                    model_used="batch_unexpected_error"
                ) for segment in segments
            ]
    
    def _preprocess_malformed_json(self, content: str) -> str:
        """
        Fix common JSON formatting issues from LLM responses.
        Specifically handles the OpenAI case where response contains unescaped JSON.
        """
        logger.debug(f"Preprocessing malformed JSON (length: {len(content)} chars)")
        
        try:
            # Quick test - try parsing as-is first
            json.loads(content)
            logger.debug("Content is already valid JSON, no preprocessing needed")
            return content  # Already valid JSON
        except json.JSONDecodeError as e:
            logger.debug(f"Content is not valid JSON: {e}, attempting to fix...")
            pass  # Continue with fixing attempts
        
        # Strategy 1: Handle the specific OpenAI case with malformed wrapped response
        # Look for pattern: {"response": "{actual_json_with_literal_newlines}"}
        if content.strip().startswith('{') and '"response"' in content:
            logger.debug("Detected potential wrapped response format, attempting to fix...")
            try:
                # Find the start of the response value
                response_start = content.find('"response"')
                if response_start != -1:
                    # Find the colon after "response"
                    colon_pos = content.find(':', response_start)
                    if colon_pos != -1:
                        # Find the opening quote of the value
                        quote_start = content.find('"', colon_pos)
                        if quote_start != -1:
                            # This is the tricky part - we need to find the matching closing quote
                            # But the content might have unescaped quotes and newlines
                            
                            # Simple approach: assume the response value goes to the end minus closing }
                            remaining = content[quote_start + 1:]
                            
                            # Find the last quote that's followed by } (allowing for whitespace)
                            import re
                            match = re.search(r'"(\s*})$', remaining)
                            if match:
                                # Extract the inner content (everything before the last quote)
                                inner_content = remaining[:match.start()]
                                
                                # Now try to extract valid JSON from this inner content
                                # The inner content should be JSON but might have formatting issues
                                cleaned_inner = self._extract_json_from_malformed_content(inner_content)
                                
                                if cleaned_inner:
                                    logger.debug(f"Successfully extracted inner JSON content (length: {len(cleaned_inner)} chars)")
                                    
                                    # Reconstruct the response with the cleaned inner content
                                    before_response = content[:quote_start + 1]
                                    after_response = '"' + match.group(1)
                                    
                                    # Properly escape the cleaned inner content for JSON string
                                    escaped_inner = json.dumps(cleaned_inner)
                                    # Remove the outer quotes since we're putting it inside a string
                                    escaped_inner = escaped_inner[1:-1]
                                    
                                    fixed_content = before_response + escaped_inner + after_response
                                    
                                    logger.info("Successfully fixed malformed wrapped response")
                                    logger.debug(f"Fixed content (first 200 chars): {fixed_content[:200]}")
                                    return fixed_content
                                else:
                                    logger.debug("Could not extract valid JSON from inner content")
            except Exception as e:
                logger.debug(f"Failed to fix wrapped response: {e}")
        
        # If we can't fix it, return original
        logger.debug("No JSON fixes applied, returning original content")
        return content
    
    def _extract_json_from_malformed_content(self, content: str) -> str:
        """Extract valid JSON from content that might have formatting issues."""
        # Try to find JSON array or object patterns
        import re
        
        # Look for array pattern
        array_match = re.search(r'\[.*\]', content, re.DOTALL)
        if array_match:
            try:
                # Try to parse as JSON
                json.loads(array_match.group())
                return array_match.group()
            except json.JSONDecodeError:
                pass
        
        # Look for object pattern
        obj_match = re.search(r'\{.*\}', content, re.DOTALL)
        if obj_match:
            try:
                # Try to parse as JSON
                json.loads(obj_match.group())
                return obj_match.group()
            except json.JSONDecodeError:
                pass
        
        return None
    
    def _extract_from_wrapped_response(self, content: str) -> list:
        """Extract JSON from provider-wrapped responses like OpenAI's {'response': '...'} format."""
        logger.debug("Trying wrapped response extraction strategy")
        try:
            # First try to parse as a JSON object
            parsed = json.loads(content)
            logger.debug(f"Successfully parsed outer JSON structure: {type(parsed)}")
            
            # Check if it's a wrapped response with common wrapper keys
            wrapper_keys = ['response', 'content', 'result', 'data', 'output']
            
            for key in wrapper_keys:
                if isinstance(parsed, dict) and key in parsed:
                    logger.debug(f"Found wrapper key '{key}' in response")
                    wrapped_content = parsed[key]
                    
                    # If the wrapped content is a string, try to parse it as JSON
                    if isinstance(wrapped_content, str):
                        logger.debug(f"Wrapped content is string (length: {len(wrapped_content)})")
                        try:
                            inner_parsed = json.loads(wrapped_content)
                            logger.debug(f"Successfully parsed inner JSON: {type(inner_parsed)}")
                            if isinstance(inner_parsed, list):
                                logger.debug(f"Returning list with {len(inner_parsed)} items")
                                return inner_parsed
                            elif isinstance(inner_parsed, dict) and 'segment_id' in inner_parsed:
                                logger.debug("Returning single object wrapped in list")
                                return [inner_parsed]
                        except json.JSONDecodeError as e:
                            logger.debug(f"Inner content is not valid JSON: {e}")
                            # If the wrapped content isn't JSON, try other strategies on it
                            continue
                    
                    # If the wrapped content is already parsed
                    elif isinstance(wrapped_content, list):
                        return wrapped_content
                    elif isinstance(wrapped_content, dict) and 'segment_id' in wrapped_content:
                        return [wrapped_content]
            
            return None
            
        except json.JSONDecodeError:
            return None
    
    def _extract_json_array(self, content: str) -> list:
        """Extract JSON array from content using bracket matching."""
        start_idx = content.find('[')
        if start_idx == -1:
            return None
            
        end_idx = content.rfind(']')
        if end_idx == -1 or end_idx <= start_idx:
            return None
            
        json_str = content[start_idx:end_idx + 1]
        return json.loads(json_str)
    
    def _extract_json_object_as_array(self, content: str) -> list:
        """Extract JSON object and wrap it in an array if needed."""
        start_idx = content.find('{')
        if start_idx == -1:
            return None
            
        # Find matching closing brace
        brace_count = 0
        end_idx = -1
        for i in range(start_idx, len(content)):
            if content[i] == '{':
                brace_count += 1
            elif content[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    end_idx = i
                    break
        
        if end_idx == -1:
            return None
            
        json_str = content[start_idx:end_idx + 1]
        obj = json.loads(json_str)
        
        # If it's a single object that looks like it should be in an array, wrap it
        if isinstance(obj, dict) and 'segment_id' in obj:
            return [obj]
        return None
    
    def _parse_entire_content_as_json(self, content: str) -> list:
        """Try parsing the entire content as JSON."""
        parsed = json.loads(content)
        if isinstance(parsed, list):
            return parsed
        elif isinstance(parsed, dict) and 'segment_id' in parsed:
            return [parsed]
        return None
    
    def _extract_json_from_mixed_text(self, content: str) -> list:
        """Extract JSON from mixed text with more aggressive cleaning."""
        import re
        
        # Look for array patterns in the text
        array_patterns = [
            r'\[[\s\S]*?\]',  # Greedy array match
            r'\[[\s\S]*?\](?=\s*(?:$|\n|```|Here|The))',  # Array followed by end markers
        ]
        
        for pattern in array_patterns:
            matches = re.findall(pattern, content, re.MULTILINE | re.DOTALL)
            for match in matches:
                try:
                    parsed = json.loads(match.strip())
                    if isinstance(parsed, list) and len(parsed) > 0:
                        return parsed
                except json.JSONDecodeError:
                    continue
        
        # Look for object patterns and wrap in array
        object_patterns = [
            r'\{[\s\S]*?"segment_id"[\s\S]*?\}',
        ]
        
        for pattern in object_patterns:
            matches = re.findall(pattern, content, re.MULTILINE | re.DOTALL)
            for match in matches:
                try:
                    parsed = json.loads(match.strip())
                    if isinstance(parsed, dict) and 'segment_id' in parsed:
                        return [parsed]
                except json.JSONDecodeError:
                    continue
        
        return None
    
    def _is_response_truncated(self, response_content: str) -> bool:
        """
        Detect if the LLM response appears to be truncated.
        
        Args:
            response_content: Raw response from LLM
            
        Returns:
            True if response appears truncated, False otherwise
        """
        if not response_content.strip():
            logger.debug("Empty response detected as truncated")
            return True
        
        content = response_content.strip()
        
        # Check for common truncation patterns
        truncation_indicators = [
            # JSON key without value (like "confidence":)
            r'"\w+":\s*$',
            # Incomplete string value (ends with quote but no closing)
            r':\s*"[^"]*$',
            # Incomplete number/boolean
            r':\s*(tru|fals|[0-9.]+)$',
            # Ends mid-word
            r'\w+$',
            # Unfinished array or object
            r'[,\[\{]\s*$'
        ]
        
        import re
        for pattern in truncation_indicators:
            if re.search(pattern, content):
                logger.debug(f"Truncation detected: pattern '{pattern}' matched")
                return True
        
        # Check for unmatched brackets/braces
        try:
            # Count opening vs closing brackets/braces
            open_braces = content.count('{')
            close_braces = content.count('}')
            open_brackets = content.count('[')
            close_brackets = content.count(']')
            
            if open_braces != close_braces or open_brackets != close_brackets:
                logger.debug(f"Unmatched braces/brackets detected: {{:{open_braces}/{close_braces}, [:{open_brackets}/{close_brackets}")
                return True
                
        except Exception as e:
            logger.debug(f"Error checking bracket balance: {e}")
        
        # Try basic JSON validation
        try:
            # First try to parse the entire response
            json.loads(content)
            
            # If it's wrapped, try to extract and validate inner content
            try:
                parsed = json.loads(content)
                if isinstance(parsed, dict) and 'response' in parsed:
                    inner_content = parsed['response']
                    if isinstance(inner_content, str):
                        # Try to parse the inner JSON
                        json.loads(inner_content)
            except json.JSONDecodeError:
                logger.debug("Inner JSON content is malformed, likely truncated")
                return True
                
        except json.JSONDecodeError as e:
            # Check if the error suggests truncation
            error_msg = str(e).lower()
            truncation_errors = [
                'unterminated string',
                'expecting',
                'end of json input',
                'truncated',
                'incomplete'
            ]
            
            if any(err in error_msg for err in truncation_errors):
                logger.debug(f"JSON decode error suggests truncation: {e}")
                return True
        
        logger.debug("No truncation indicators found")
        return False
    
    def _get_recommended_batch_size(self, current_size: int, content_length: int) -> int:
        """
        Get a recommended batch size based on content length and previous truncation.
        
        Args:
            current_size: Current batch size that caused truncation
            content_length: Length of the truncated response
            
        Returns:
            Recommended smaller batch size
        """
        # If we got close to a reasonable response size, reduce by smaller factor
        if content_length > 3000:  # Reasonably long before truncation
            recommended = max(1, int(current_size * 0.7))
        elif content_length > 1500:  # Medium length
            recommended = max(1, int(current_size * 0.5)) 
        else:  # Short response suggests major issues
            recommended = max(1, int(current_size * 0.3))
        
        logger.info(f"Recommending batch size reduction: {current_size} -> {recommended} (based on {content_length} char response)")
        return recommended
    
    def _calculate_optimal_batch_size(self, segments: List[TextSegment], provider: str = "unknown") -> int:
        """
        Calculate optimal batch size based on content length and provider characteristics.
        
        Args:
            segments: List of text segments to process
            provider: LLM provider name
            
        Returns:
            Recommended batch size
        """
        # Calculate average segment length
        total_chars = sum(len(segment.text) for segment in segments)
        avg_segment_length = total_chars / len(segments) if segments else 0
        
        # Provider-specific limits (conservative estimates)
        provider_limits = {
            "openai": {"max_response_tokens": 3000, "context_window": 8000},
            "anthropic": {"max_response_tokens": 4000, "context_window": 32000},
            "default": {"max_response_tokens": 2500, "context_window": 6000}
        }
        
        limits = provider_limits.get(provider.lower(), provider_limits["default"])
        
        # Estimate tokens per segment (rough approximation: 1 token ~= 4 characters)
        # Each segment generates ~50-200 tokens in response (entities + metadata)
        estimated_response_tokens_per_segment = 150
        
        # Calculate safe batch size
        max_segments_by_response = limits["max_response_tokens"] // estimated_response_tokens_per_segment
        
        # Factor in prompt size (batch prompt grows with more segments)
        # Estimate ~100 tokens per segment in prompt
        estimated_prompt_tokens_per_segment = 100
        available_context = limits["context_window"] - 1000  # Reserve for system prompt
        max_segments_by_context = available_context // (estimated_prompt_tokens_per_segment + estimated_response_tokens_per_segment)
        
        # Take the more conservative limit
        recommended_size = min(max_segments_by_response, max_segments_by_context, 8)  # Cap at 8
        
        logger.info(f"Calculated optimal batch size: {recommended_size} (provider: {provider}, avg_segment_length: {avg_segment_length:.0f})")
        logger.debug(f"Limits - Response: {max_segments_by_response}, Context: {max_segments_by_context}")
        
        return max(1, recommended_size)
    
    def _count_entities_by_type(self, entities: List[Entity]) -> Dict[EntityType, int]:
        """Count entities grouped by type"""
        counts = {}
        for entity in entities:
            counts[entity.type] = counts.get(entity.type, 0) + 1
        return counts


# Global service instance
ner_service = NERService()


