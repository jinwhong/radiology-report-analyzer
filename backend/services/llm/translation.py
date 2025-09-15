import json
import logging
import time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from services.llm.service import llm_service
from services.llm.cost_calculator import calculate_cost, format_cost_summary, estimate_prompt_tokens
from services.llm.prompts import get_prompt
from api.schemas import TranslatedFinding


logger = logging.getLogger(__name__)


@dataclass
class TranslationResult:
    """Result of translation process"""
    success: bool
    translated_findings: Dict[str, List[TranslatedFinding]]
    provider_used: str
    error_message: Optional[str] = None
    entity_translations: Dict[str, str] = None  # Medical term -> Patient-friendly mapping


class TranslationService:
    """Service for translating medical findings to patient-friendly language"""
    
    def __init__(self, translation_mode: str = "grouped"):
        """
        Initialize translation service with specified mode.
        
        Args:
            translation_mode: Translation mode - "individual", "batch", or "grouped" (default)
                - individual: Translate findings one by one
                - batch: Translate all findings in a single request
                - grouped: Translate findings grouped by body part
        """
        self.translation_mode = translation_mode
        self.use_batch_translation = translation_mode == "batch"  # For backward compatibility
    
    def get_single_prompt(self) -> str:
        """Get the prompt for single finding translation"""
        return get_prompt("translation", "single")
    
    def get_batch_prompt(self) -> str:
        """Get the prompt for batch finding translation"""
        return get_prompt("translation", "batch")
    
    async def translate_findings(
        self, 
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> TranslationResult:
        """Translate medical findings to patient-friendly language"""
        
        start_time = time.time()
        
        # Count input findings for logging
        total_findings = sum(len(finding_list) for finding_list in findings.values())
        body_parts = list(findings.keys())
        
        logger.info(
            f"Starting translation: {total_findings} findings across {len(body_parts)} body parts "
            f"[{', '.join(body_parts)}] using '{self.translation_mode}' mode"
        )
        
        if not llm_service.is_configured():
            logger.warning("Translation failed: No LLM service configured")
            return TranslationResult(
                success=False,
                translated_findings={},
                provider_used="none",
                error_message="No LLM service configured",
                entity_translations={}
            )
        
        try:
            if self.translation_mode == "batch":
                result = await self._translate_batch(findings)
            elif self.translation_mode == "individual":
                result = await self._translate_individual(findings)
            elif self.translation_mode == "grouped":
                result = await self._translate_grouped(findings)
            else:
                raise ValueError(f"Unknown translation mode: {self.translation_mode}")
            
            duration = time.time() - start_time
            
            if result.success:
                translated_count = sum(len(findings) for findings in result.translated_findings.values())
                logger.info(
                    f"Translation completed successfully: {translated_count}/{total_findings} findings "
                    f"translated in {duration:.2f}s using {result.provider_used}"
                )
            else:
                logger.error(
                    f"Translation failed after {duration:.2f}s: {result.error_message}"
                )
            
            return result
                
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Translation failed after {duration:.2f}s: {e}", exc_info=True)
            return TranslationResult(
                success=False,
                translated_findings={},
                provider_used="error",
                error_message=str(e),
                entity_translations={}
            )
    
    async def _translate_batch(
        self, 
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> TranslationResult:
        """Translate all findings in a single batch request"""
        
        # Format input for batch processing
        batch_input = {}
        for body_part, finding_list in findings.items():
            batch_input[body_part] = [
                {"description": f["description"]} for f in finding_list
            ]
        
        prompt = self.get_batch_prompt() + "\n" + json.dumps(batch_input, indent=2)
        
        # Log prompt details
        estimated_tokens = estimate_prompt_tokens(prompt)
        logger.info(
            f"Batch translation prompt: 'batch_prompt' template, "
            f"~{estimated_tokens:,} estimated input tokens, "
            f"input: {json.dumps(batch_input, separators=(',', ':'))[0:200]}..."
        )
        
        # Use higher token limit for batch translation to avoid truncation
        # Estimate needed tokens: ~200-300 tokens per translated finding
        estimated_output_tokens = sum(len(finding_list) for finding_list in batch_input.values()) * 250
        min_tokens_needed = max(2000, estimated_output_tokens)  # At least 2000, more if needed
        
        logger.debug(f"Estimated output tokens needed: {estimated_output_tokens}, using: {min_tokens_needed}")
        
        # Temporarily override max_tokens for this request
        original_max_tokens = llm_service.get_provider().config.max_tokens
        llm_service.get_provider().config.max_tokens = min_tokens_needed
        
        try:
            response = await llm_service.generate(prompt)
        finally:
            # Restore original max_tokens
            llm_service.get_provider().config.max_tokens = original_max_tokens
        
        # Calculate and log cost information
        if response.tokens_used:
            cost_info = calculate_cost(
                provider=response.provider,
                model=response.model,
                total_tokens=response.tokens_used
            )
            cost_summary = format_cost_summary(cost_info)
            logger.info(f"Batch translation completed: {cost_summary}")
        else:
            logger.info(f"Batch translation completed using {response.provider}/{response.model}")
        
        # Parse response
        try:
            result_data = json.loads(response.content)
            
            # Handle case where LLM wraps response in a top-level key
            if isinstance(result_data, dict) and len(result_data) == 1:
                # If there's only one key and it's not a body part, it might be a wrapper
                top_key = list(result_data.keys())[0]
                if top_key not in findings and top_key in ['response', 'result', 'translations']:
                    logger.info(f"Unwrapping LLM response from '{top_key}' key")
                    wrapped_content = result_data[top_key]
                    
                    # If the wrapped content is a string, try to parse it as JSON
                    if isinstance(wrapped_content, str):
                        try:
                            result_data = json.loads(wrapped_content)
                            logger.info("Successfully parsed wrapped string response as JSON")
                        except json.JSONDecodeError as e:
                            logger.error(f"Wrapped response is not valid JSON: {e}")
                            raise ValueError(f"Invalid JSON in wrapped response: {str(e)}")
                    else:
                        result_data = wrapped_content
            
            logger.debug(f"Parsed JSON structure: {list(result_data.keys()) if isinstance(result_data, dict) else type(result_data)}")
            translated_findings = {}
            entity_translations = {}
            
            # Extract entity_translations if present in the response
            if "entity_translations" in result_data:
                entity_translations = result_data.pop("entity_translations")
                logger.debug(f"Extracted {len(entity_translations)} entity translations from LLM response")
            
            for body_part, translations in result_data.items():
                translated_list = []
                original_findings = findings[body_part]  # Get original findings for fallback
                
                for i, t in enumerate(translations):
                    # Handle case where t might be a string instead of dict
                    if isinstance(t, str):
                        logger.warning(f"Unexpected string response for {body_part}[{i}]: {t[:100]}...")
                        # Create a basic translation from the string
                        original_finding = original_findings[i] if i < len(original_findings) else {}
                        translated_list.append(TranslatedFinding(
                            original_description=original_finding.get("description", "Unknown"),
                            patient_friendly_description=t,
                            key_points=["Translation provided as text"],
                            sub_region=original_finding.get("sub_region"),
                            severity_explanation=None,
                            provider_used=response.provider
                        ))
                    else:
                        # Handle expected dict format
                        original_desc = t.get("original_description")
                        original_finding = original_findings[i] if i < len(original_findings) else {}
                        if not original_desc:
                            # Use original finding if LLM didn't include it
                            original_desc = original_finding.get("description", "Unknown")
                        
                        translated_list.append(TranslatedFinding(
                            original_description=original_desc,
                            patient_friendly_description=t.get("patient_friendly_description", "Translation not available"),
                            key_points=t.get("key_points", ["No key points provided"]),
                            sub_region=original_finding.get("sub_region"),
                            severity_explanation=t.get("severity_explanation"),
                            provider_used=response.provider
                        ))
                
                translated_findings[body_part] = translated_list
            
            logger.debug(f"Parsed {len(result_data)} body parts from batch translation response")
            
            return TranslationResult(
                success=True,
                translated_findings=translated_findings,
                provider_used=response.provider,
                entity_translations=entity_translations
            )
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON in batch translation response: {e}")
            logger.debug(f"Raw response content: {response.content[:1000]}...")
            return TranslationResult(
                success=False,
                translated_findings={},
                provider_used=response.provider,
                error_message=f"Failed to parse JSON response: {str(e)}",
                entity_translations={}
            )
        except KeyError as e:
            logger.error(f"Missing expected key in batch translation response: {e}")
            logger.debug(f"Available keys: {list(result_data.keys()) if 'result_data' in locals() else 'Unknown'}")
            logger.debug(f"Raw response content: {response.content[:1000]}...")
            return TranslationResult(
                success=False,
                translated_findings={},
                provider_used=response.provider,
                error_message=f"Missing expected key in response: {str(e)}",
                entity_translations={}
            )
        except Exception as e:
            logger.error(f"Unexpected error parsing batch translation response: {e}")
            logger.debug(f"Raw response content: {response.content[:1000]}...")
            return TranslationResult(
                success=False,
                translated_findings={},
                provider_used=response.provider,
                error_message=f"Unexpected parsing error: {str(e)}",
                entity_translations={}
            )
    
    async def _translate_individual(
        self, 
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> TranslationResult:
        """Translate findings one by one"""
        
        translated_findings = {}
        entity_translations = {}  # Collect entity translations from all individual responses
        provider_used = None
        total_cost = 0.0
        total_tokens = 0
        request_count = 0
        
        for body_part, finding_list in findings.items():
            translated_findings[body_part] = []
            
            logger.info(f"Starting individual translation for {body_part}: {len(finding_list)} findings")
            
            for i, finding in enumerate(finding_list, 1):
                prompt = self.get_single_prompt() + finding["description"]
                estimated_tokens = estimate_prompt_tokens(prompt)
                
                logger.debug(
                    f"Individual translation {i}/{len(finding_list)} ({body_part}): "
                    f"'single_prompt' template, ~{estimated_tokens:,} estimated tokens, "
                    f"input: '{finding['description'][:100]}...'"
                )
                
                # Use adequate token limit for individual translation 
                min_tokens_needed = max(800, len(finding["description"]) * 2)  # At least 800, scale with input
                original_max_tokens = llm_service.get_provider().config.max_tokens
                llm_service.get_provider().config.max_tokens = min_tokens_needed
                
                try:
                    response = await llm_service.generate(prompt)
                finally:
                    llm_service.get_provider().config.max_tokens = original_max_tokens
                provider_used = response.provider
                request_count += 1
                
                # Track usage
                if response.tokens_used:
                    cost_info = calculate_cost(
                        provider=response.provider,
                        model=response.model,
                        total_tokens=response.tokens_used
                    )
                    if cost_info.get("estimated_cost"):
                        total_cost += cost_info["estimated_cost"]
                    total_tokens += response.tokens_used
                
                try:
                    result_data = json.loads(response.content)
                    
                    # Extract entity translations if present
                    if "entity_translations" in result_data:
                        entity_translations.update(result_data["entity_translations"])
                    
                    translated_finding = TranslatedFinding(
                        original_description=finding["description"],
                        patient_friendly_description=result_data["patient_friendly_description"],
                        key_points=result_data["key_points"],
                        sub_region=finding.get("sub_region"),
                        severity_explanation=result_data.get("severity_explanation"),
                        provider_used=response.provider
                    )
                    
                    translated_findings[body_part].append(translated_finding)
                    
                except (json.JSONDecodeError, KeyError) as e:
                    logger.error(f"Failed to parse individual translation {i}/{len(finding_list)}: {e}")
                    logger.debug(f"Raw response content: {response.content[:200]}...")
                    # Create a fallback translation
                    translated_finding = TranslatedFinding(
                        original_description=finding["description"],
                        patient_friendly_description=f"Medical finding: {finding['description']}",
                        key_points=["Translation not available"],
                        sub_region=finding.get("sub_region"),
                        severity_explanation=None,
                        provider_used=response.provider
                    )
                    translated_findings[body_part].append(translated_finding)
        
        # Log final summary for individual translations
        if total_tokens > 0:
            logger.info(
                f"Individual translation completed: {request_count} requests, "
                f"{total_tokens:,} total tokens, ~${total_cost:.6f} estimated cost"
            )
        else:
            logger.info(f"Individual translation completed: {request_count} requests using {provider_used}")
        
        return TranslationResult(
            success=True,
            translated_findings=translated_findings,
            provider_used=provider_used or "unknown",
            entity_translations=entity_translations
        )
    
    async def _translate_grouped(
        self, 
        findings: Dict[str, List[Dict[str, Any]]]
    ) -> TranslationResult:
        """Translate findings grouped by body part, making separate requests for each group"""
        
        translated_findings = {}
        entity_translations = {}  # Collect entity translations from all group responses
        provider_used = None
        total_cost = 0.0
        total_tokens = 0
        request_count = 0
        errors = []
        
        logger.info(f"Starting grouped translation for {len(findings)} body parts")
        
        for body_part, finding_list in findings.items():
            if not finding_list:  # Skip empty groups
                translated_findings[body_part] = []
                continue
                
            logger.info(f"Processing group '{body_part}' with {len(finding_list)} findings")
            
            # Format input for this specific body part
            group_input = {body_part: [{"description": f["description"]} for f in finding_list]}
            
            prompt = self.get_batch_prompt() + "\n" + json.dumps(group_input, indent=2)
            
            # Log prompt details
            estimated_tokens = estimate_prompt_tokens(prompt)
            logger.info(
                f"Group '{body_part}' translation prompt: ~{estimated_tokens:,} estimated input tokens"
            )
            
            # Estimate needed tokens for this group
            estimated_output_tokens = len(finding_list) * 250
            min_tokens_needed = max(1000, estimated_output_tokens)  # At least 1000 for a group
            
            logger.debug(f"Estimated output tokens needed for '{body_part}': {estimated_output_tokens}, using: {min_tokens_needed}")
            
            # Temporarily override max_tokens for this request
            original_max_tokens = llm_service.get_provider().config.max_tokens
            llm_service.get_provider().config.max_tokens = min_tokens_needed
            
            try:
                response = await llm_service.generate(prompt)
                provider_used = response.provider
                request_count += 1
                
                # Calculate and log cost information for this group
                if response.tokens_used:
                    cost_info = calculate_cost(
                        provider=response.provider,
                        model=response.model,
                        total_tokens=response.tokens_used
                    )
                    if cost_info.get("estimated_cost"):
                        total_cost += cost_info["estimated_cost"]
                    total_tokens += response.tokens_used
                    
                    cost_summary = format_cost_summary(cost_info)
                    logger.info(f"Group '{body_part}' translation completed: {cost_summary}")
                
                # Parse response for this group
                try:
                    result_data = json.loads(response.content)
                    
                    # Handle case where LLM wraps response in a top-level key
                    if isinstance(result_data, dict) and len(result_data) == 1:
                        top_key = list(result_data.keys())[0]
                        if top_key not in [body_part] and top_key in ['response', 'result', 'translations']:
                            logger.info(f"Unwrapping LLM response from '{top_key}' key for group '{body_part}'")
                            wrapped_content = result_data[top_key]
                            
                            if isinstance(wrapped_content, str):
                                try:
                                    result_data = json.loads(wrapped_content)
                                    logger.info("Successfully parsed wrapped string response as JSON")
                                except json.JSONDecodeError as e:
                                    logger.error(f"Wrapped response is not valid JSON: {e}")
                                    raise ValueError(f"Invalid JSON in wrapped response: {str(e)}")
                            else:
                                result_data = wrapped_content
                    
                    # Extract entity translations if present
                    if "entity_translations" in result_data:
                        entity_translations.update(result_data["entity_translations"])
                        # Remove entity_translations from result_data so it doesn't interfere with body part extraction
                        result_data = {k: v for k, v in result_data.items() if k != "entity_translations"}
                    
                    # Extract translations for this body part
                    if body_part in result_data:
                        translations = result_data[body_part]
                    else:
                        # Try to find the translations in the first key if structure is different
                        if len(result_data) == 1:
                            translations = list(result_data.values())[0]
                        else:
                            raise KeyError(f"Expected key '{body_part}' not found in response")
                    
                    translated_list = []
                    original_findings = findings[body_part]
                    
                    for i, t in enumerate(translations):
                        # Handle case where t might be a string instead of dict
                        if isinstance(t, str):
                            logger.warning(f"Unexpected string response for {body_part}[{i}]: {t[:100]}...")
                            original_finding = original_findings[i] if i < len(original_findings) else {}
                            translated_list.append(TranslatedFinding(
                                original_description=original_finding.get("description", "Unknown"),
                                patient_friendly_description=t,
                                key_points=["Translation provided as text"],
                                sub_region=original_finding.get("sub_region"),
                                severity_explanation=None,
                                provider_used=response.provider
                            ))
                        else:
                            # Handle expected dict format
                            original_desc = t.get("original_description")
                            original_finding = original_findings[i] if i < len(original_findings) else {}
                            if not original_desc:
                                original_desc = original_finding.get("description", "Unknown")
                            
                            translated_list.append(TranslatedFinding(
                                original_description=original_desc,
                                patient_friendly_description=t.get("patient_friendly_description", "Translation not available"),
                                key_points=t.get("key_points", ["No key points provided"]),
                                sub_region=original_finding.get("sub_region"),
                                severity_explanation=t.get("severity_explanation"),
                                provider_used=response.provider
                            ))
                    
                    translated_findings[body_part] = translated_list
                    logger.debug(f"Successfully translated {len(translated_list)} findings for '{body_part}'")
                    
                except (json.JSONDecodeError, KeyError) as e:
                    logger.error(f"Failed to parse translation for group '{body_part}': {e}")
                    errors.append(f"Group '{body_part}': {str(e)}")
                    # Add empty translations for this group to maintain structure
                    translated_findings[body_part] = [
                        TranslatedFinding(
                            original_description=f["description"],
                            patient_friendly_description=f"Medical finding: {f['description']}",
                            key_points=["Translation not available due to parsing error"],
                            sub_region=f.get("sub_region"),
                            severity_explanation=None,
                            provider_used=response.provider if 'response' in locals() else "error"
                        ) for f in finding_list
                    ]
                    
            except Exception as e:
                logger.error(f"Failed to translate group '{body_part}': {e}")
                errors.append(f"Group '{body_part}': {str(e)}")
                # Add empty translations for this group
                translated_findings[body_part] = [
                    TranslatedFinding(
                        original_description=f["description"],
                        patient_friendly_description=f"Medical finding: {f['description']}",
                        key_points=["Translation not available due to error"],
                        sub_region=f.get("sub_region"),
                        severity_explanation=None,
                        provider_used="error"
                    ) for f in finding_list
                ]
                
            finally:
                # Restore original max_tokens
                llm_service.get_provider().config.max_tokens = original_max_tokens
        
        # Log final summary
        successful_groups = len(translated_findings) - len(errors)
        if total_tokens > 0:
            logger.info(
                f"Grouped translation completed: {successful_groups}/{len(findings)} groups successful, "
                f"{request_count} requests, {total_tokens:,} total tokens, ~${total_cost:.6f} estimated cost"
            )
        else:
            logger.info(
                f"Grouped translation completed: {successful_groups}/{len(findings)} groups successful, "
                f"{request_count} requests using {provider_used}"
            )
        
        if errors:
            logger.warning(f"Translation errors occurred: {'; '.join(errors)}")
        
        return TranslationResult(
            success=len(errors) == 0,
            translated_findings=translated_findings,
            provider_used=provider_used or "unknown",
            error_message="; ".join(errors) if errors else None,
            entity_translations=entity_translations
        )