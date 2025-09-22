from typing import Dict, Any
from datetime import datetime
import logging
from fastapi import APIRouter, Depends, HTTPException

from app.config import settings
from core.logging_utils import ContextLogger
from api.schemas import (
    TranslationRequest,
    TranslationResponse,
    ImpressionAnalysisResponse,
    EnhancementResponse,
    LLMStatusResponse,
    TranslationPromptResponse,
    TranslationStatusResponse,
    UpdateTranslationsRequest,
    UpdateTranslationsResponse
)
from core.exceptions import FileNotFoundError, LLMServiceError
from services.report_service import ReportService
from services.llm.enhanced_translation import DatabaseEnhancedTranslationService
from services.llm.impression import ImpressionService
from services.llm.service import llm_service
from app.dependencies import (
    get_report_service,
    get_translation_service,
    get_impression_service,
    get_translation_queue_service
)
from services.llm.translation_queue import TranslationQueue

# Langfuse imports for tracing (SDK v3)
try:
    from langfuse import get_client
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False

# Initialize logger with request context support
logger = ContextLogger(logging.getLogger(__name__))

# Get global Langfuse client
langfuse = None
if LANGFUSE_AVAILABLE:
    try:
        langfuse = get_client()
    except Exception as e:
        logger.warning(f"Failed to initialize Langfuse client: {e}")
        LANGFUSE_AVAILABLE = False

router = APIRouter(
    prefix="/llm",
    tags=["llm"]
)


@router.get("/status", response_model=LLMStatusResponse)
async def get_llm_status() -> LLMStatusResponse:
    """Check LLM service status and configuration"""
    logger.info("LLM status check requested")
    
    # Use LLMService methods to get status
    configured = llm_service.is_configured()
    available_providers = llm_service.get_available_providers()
    service_status = llm_service.get_provider_status()
    
    logger.info(
        "LLM status check completed",
        configured=configured,
        available_providers=available_providers,
        total_providers=len(available_providers)
    )
    
    return LLMStatusResponse(
        configured=configured,
        available_providers=available_providers,
        service_status=service_status
    )


@router.post("/translate/{report_id}", response_model=TranslationResponse)
async def translate_report(
    report_id: str,
    request: TranslationRequest = TranslationRequest(),
    report_service: ReportService = Depends(get_report_service),
    translation_service: DatabaseEnhancedTranslationService = Depends(get_translation_service),
    translation_queue: TranslationQueue = Depends(get_translation_queue_service)
) -> TranslationResponse:
    """Translate medical findings to patient-friendly language"""
    difficulty_threshold = request.difficulty_threshold or settings.entity_difficulty_threshold
    
    # Create unified span for the entire translate operation
    if LANGFUSE_AVAILABLE and langfuse:
        with langfuse.start_as_current_span(name="translate-report") as span:
            span.update_trace(
                user_id=f"report_{report_id}",
                tags=["translate-api", "llm-operation"],
                input={
                    "report_id": report_id,
                    "difficulty_threshold": difficulty_threshold,
                    "custom_threshold": request.difficulty_threshold is not None,
                    "endpoint": "/translate"
                }
            )
            async def job() -> TranslationResponse:
                return await _translate_report_impl(
                    report_id,
                    difficulty_threshold,
                    request,
                    report_service,
                    translation_service
                )

            return await translation_queue.enqueue(
                job,
                description=f"translate-report:{report_id}"
            )
    else:
        # Fallback when Langfuse is not available
        async def job() -> TranslationResponse:
            return await _translate_report_impl(
                report_id,
                difficulty_threshold,
                request,
                report_service,
                translation_service
            )

        return await translation_queue.enqueue(
            job,
            description=f"translate-report:{report_id}"
        )


async def _translate_report_impl(
    report_id: str,
    difficulty_threshold: int,
    request: TranslationRequest,
    report_service: ReportService,
    translation_service: DatabaseEnhancedTranslationService
) -> TranslationResponse:
    """Implementation of translate report functionality"""
    logger.info(
        f"Translation request received for report: {report_id}", 
        report_id=report_id,
        difficulty_threshold=difficulty_threshold,
        custom_threshold=request.difficulty_threshold is not None
    )
    
    # Get report
    report = await report_service.get_report(report_id)
    if not report:
        logger.warning(f"Translation request failed - report not found: {report_id}", report_id=report_id)
        raise FileNotFoundError(f"Report not found: {report_id}")
    
    logger.debug(f"Report loaded for translation: {report_id}", report_id=report_id, has_findings=bool(report.get("findings")))
    
    # Check if already has translation
    if "translated_findings" in report:
        # Log entity translation usage metrics for cached translations
        entity_translations = report.get("entity_translations", {})
        entities_total = len(entity_translations)
        
        logger.info(
            f"Returning cached translation for report: {report_id}",
            report_id=report_id,
            provider_used=report.get("_metadata", {}).get("llm_provider", "unknown"),
            entity_translations_count=entities_total
        )
        
        # Add business intelligence logging for cached translations
        if entities_total > 0:
            logger.info(
                "Cached translation entity metrics",
                entities_total=entities_total,
                entities_reused_from_cache=entities_total,
                entities_newly_translated_by_llm=0,
                entity_reuse_rate=100.0,
                new_translation_rate=0.0,
                cache_efficiency_summary=f"All {entities_total} entities served from cache (100% cache hit)"
            )
        return TranslationResponse(
            success=True,
            translated_findings=report["translated_findings"],
            provider_used=report.get("_metadata", {}).get("llm_provider", "unknown"),
            from_cache=True,
            translation_metadata={
                "cached": True,
                "timestamp": report.get("_metadata", {}).get("translation_timestamp")
            },
            entity_translations=report.get("entity_translations", {}),
            difficulty_threshold_used=report.get("_metadata", {}).get("difficulty_threshold", difficulty_threshold)
        )
    
    try:
        logger.info(f"Starting LLM translation for report: {report_id}", report_id=report_id)
        
        # Perform translation with custom difficulty threshold (will create child spans)
        if LANGFUSE_AVAILABLE and langfuse:
            with langfuse.start_as_current_span(name="translation-process") as translation_span:
                translation_span.update_trace(
                    tags=["translation", "patient-friendly", "llm-processing"]
                )
                result = await translation_service.translate_findings(report["findings"], difficulty_threshold)
        else:
            result = await translation_service.translate_findings(report["findings"], difficulty_threshold)
        
        logger.info(
            f"LLM translation completed for report: {report_id}",
            report_id=report_id,
            provider_used=result.provider_used,
            success=result.success if hasattr(result, 'success') else True,
            entity_translations_count=len(getattr(result, 'entity_translations', {}))
        )
        
        # Convert Pydantic models to dictionaries for serialization
        translated_findings_dict = {}
        for region, findings in result.translated_findings.items():
            translated_findings_dict[region] = [
                finding.model_dump() if hasattr(finding, 'model_dump') else finding.dict()
                for finding in findings
            ]
        
        # Save enhanced report with entity translations and extracted entities
        entity_translations = getattr(result, 'entity_translations', {})
        extracted_entities = getattr(result, 'extracted_entities', {})
        
        # Save extracted entities to the report if available (for NER viewer compatibility)
        if extracted_entities:
            logger.info(
                f"Saving extracted entities from translation context to report: {report_id}",
                report_id=report_id,
                entities_body_parts=len(extracted_entities),
                total_entity_results=sum(len(results) for results in extracted_entities.values())
            )
            await report_service.save_extracted_entities(report_id, extracted_entities)
        
        await report_service.save_enhanced_report(
            report_id=report_id,
            enhancements={
                "translated_findings": translated_findings_dict,
                "entity_translations": entity_translations,
                "_metadata": {
                    "translation_timestamp": datetime.now().isoformat(),
                    "llm_provider": result.provider_used,
                    "difficulty_threshold": difficulty_threshold
                }
            }
        )
        
        # Note: Database updates are handled internally by the translation service
        # to avoid duplicate NER extraction. The service already saves translations
        # using the pre-extracted entities from the context building phase.
        
        response = TranslationResponse(
            success=True,
            translated_findings=result.translated_findings,
            provider_used=result.provider_used,
            from_cache=False,
            translation_metadata={
                "cached": False,
                "timestamp": datetime.now().isoformat()
            },
            entity_translations=getattr(result, 'entity_translations', {}),
            difficulty_threshold_used=difficulty_threshold
        )
        
        logger.info(
            f"Translation response prepared for report: {report_id}",
            report_id=report_id,
            response_entity_count=len(response.entity_translations),
            response_success=response.success
        )
        
        return response
        
    except Exception as e:
        logger.error(
            f"Translation process failed for report: {report_id}",
            exc_info=True,
            report_id=report_id,
            error_type=type(e).__name__,
            error_message=str(e)
        )
        raise LLMServiceError(f"Translation failed: {str(e)}")


@router.post("/analyze/{report_id}", response_model=ImpressionAnalysisResponse)
async def analyze_impressions(
    report_id: str,
    report_service: ReportService = Depends(get_report_service),
    impression_service: ImpressionService = Depends(get_impression_service)
) -> ImpressionAnalysisResponse:
    """Analyze impressions for follow-up requirements"""
    
    # Create unified span for the entire analyze operation
    if LANGFUSE_AVAILABLE and langfuse:
        with langfuse.start_as_current_span(name="analyze-impressions") as span:
            span.update_trace(
                user_id=f"report_{report_id}", 
                tags=["analyze-api", "impression-analysis", "llm-operation"],
                input={
                    "report_id": report_id,
                    "endpoint": "/analyze"
                }
            )
            return await _analyze_impressions_impl(report_id, report_service, impression_service)
    else:
        return await _analyze_impressions_impl(report_id, report_service, impression_service)


async def _analyze_impressions_impl(
    report_id: str,
    report_service: ReportService,
    impression_service: ImpressionService
) -> ImpressionAnalysisResponse:
    """Implementation of analyze impressions functionality"""
    
    logger.info(f"Impression analysis request received for report: {report_id}", report_id=report_id)
    
    # Get report
    report = await report_service.get_report(report_id)
    if not report:
        logger.warning(f"Impression analysis request failed - report not found: {report_id}", report_id=report_id)
        raise FileNotFoundError(f"Report not found: {report_id}")
    
    # Log report details
    impressions_count = len(report.get("impressions", []))
    logger.info(
        f"Report loaded for impression analysis: {impressions_count} impressions",
        report_id=report_id,
        impressions_count=impressions_count,
        has_existing_analysis="enhanced_impressions" in report
    )
    
    # Check if already has analysis
    if "enhanced_impressions" in report:
        logger.info(
            f"Returning cached impression analysis for report: {report_id}",
            report_id=report_id,
            provider_used=report.get("_metadata", {}).get("llm_provider", "unknown"),
            cached_impressions_count=len(report.get("enhanced_impressions", []))
        )
        return ImpressionAnalysisResponse(
            success=True,
            enhanced_impressions=report["enhanced_impressions"],
            analysis_summary=report.get("impression_analysis_summary", {}),
            provider_used=report.get("_metadata", {}).get("llm_provider", "unknown"),
            from_cache=True
        )
    
    try:
        logger.info(f"Starting LLM impression analysis for report: {report_id}", report_id=report_id)
        
        # Perform analysis with span management
        if LANGFUSE_AVAILABLE and langfuse:
            with langfuse.start_as_current_span(name="impression-analysis") as analysis_span:
                analysis_span.update_trace(
                    tags=["impression-analysis", "follow-up-detection", "llm-processing"]
                )
                result = await impression_service.analyze_impressions(report["impressions"])
        else:
            result = await impression_service.analyze_impressions(report["impressions"])
        
        # Log analysis results
        if result.success:
            enhanced_impressions = result.enhanced_impressions
            follow_up_required = sum(1 for imp in enhanced_impressions if getattr(imp, 'requires_follow_up', False))
            critical_findings = sum(1 for imp in enhanced_impressions if getattr(imp, 'urgency_level', '') == 'critical')
            
            logger.info(
                f"LLM impression analysis completed successfully for report: {report_id}",
                report_id=report_id,
                provider_used=result.provider_used,
                total_impressions=len(enhanced_impressions),
                follow_up_required=follow_up_required,
                critical_findings=critical_findings
            )
        else:
            logger.error(
                f"LLM impression analysis failed for report: {report_id}",
                report_id=report_id,
                error_message=getattr(result, 'error_message', 'Unknown error')
            )
        
        # Convert Pydantic models to dictionaries for serialization
        enhanced_impressions_dict = [
            impression.model_dump() if hasattr(impression, 'model_dump') else impression.dict()
            for impression in result.enhanced_impressions
        ]
        
        # Save enhanced report
        await report_service.save_enhanced_report(
            report_id=report_id,
            enhancements={
                "enhanced_impressions": enhanced_impressions_dict,
                "impression_analysis_summary": result.analysis_summary,
                "_metadata": {
                    "analysis_timestamp": datetime.now().isoformat(),
                    "llm_provider": result.provider_used
                }
            }
        )
        
        response = ImpressionAnalysisResponse(
            success=True,
            enhanced_impressions=result.enhanced_impressions,
            analysis_summary=result.analysis_summary,
            provider_used=result.provider_used,
            from_cache=False
        )
        
        logger.info(
            f"Impression analysis response prepared for report: {report_id}",
            report_id=report_id,
            response_impressions_count=len(response.enhanced_impressions),
            response_success=response.success
        )
        
        return response
        
    except Exception as e:
        logger.error(
            f"Impression analysis process failed for report: {report_id}",
            exc_info=True,
            report_id=report_id,
            error_type=type(e).__name__,
            error_message=str(e)
        )
        raise LLMServiceError(f"Analysis failed: {str(e)}")


@router.post("/enhance/{report_id}", response_model=EnhancementResponse)
async def enhance_report(
    report_id: str,
    request: TranslationRequest = TranslationRequest(),
    report_service: ReportService = Depends(get_report_service),
    translation_service: DatabaseEnhancedTranslationService = Depends(get_translation_service),
    impression_service: ImpressionService = Depends(get_impression_service)
) -> EnhancementResponse:
    """Apply both translation and impression analysis to a report"""
    difficulty_threshold = request.difficulty_threshold or settings.entity_difficulty_threshold
    
    # Create unified span for the entire enhance operation
    if LANGFUSE_AVAILABLE and langfuse:
        with langfuse.start_as_current_span(name="enhance-report") as span:
            span.update_trace(
                user_id=f"report_{report_id}",
                tags=["enhance-api", "full-enhancement", "llm-operation"],
                input={
                    "report_id": report_id,
                    "difficulty_threshold": difficulty_threshold,
                    "custom_threshold": request.difficulty_threshold is not None,
                    "endpoint": "/enhance"
                }
            )
            return await _enhance_report_impl(
                report_id, difficulty_threshold, request, report_service, translation_service, impression_service
            )
    else:
        return await _enhance_report_impl(
            report_id, difficulty_threshold, request, report_service, translation_service, impression_service
        )


async def _enhance_report_impl(
    report_id: str,
    difficulty_threshold: int,
    request: TranslationRequest,
    report_service: ReportService,
    translation_service: DatabaseEnhancedTranslationService,
    impression_service: ImpressionService
) -> EnhancementResponse:
    """Implementation of enhance report functionality"""
    
    logger.info(
        f"Full enhancement request received for report: {report_id}", 
        report_id=report_id,
        difficulty_threshold=difficulty_threshold,
        custom_threshold=request.difficulty_threshold is not None
    )
    
    # Get report
    report = await report_service.get_report(report_id)
    if not report:
        logger.warning(f"Enhancement request failed - report not found: {report_id}", report_id=report_id)
        raise FileNotFoundError(f"Report not found: {report_id}")
    
    # Log current enhancement status
    has_translation = "translated_findings" in report
    has_impression_analysis = "enhanced_impressions" in report
    logger.info(
        f"Report enhancement status: translation={has_translation}, impression_analysis={has_impression_analysis}",
        report_id=report_id,
        has_translation=has_translation,
        has_impression_analysis=has_impression_analysis
    )
    
    # Check if already fully enhanced
    if "translated_findings" in report and "enhanced_impressions" in report:
        critical_findings = len([
            imp for imp in report.get("enhanced_impressions", [])
            if imp.get("urgency_level") == "critical"
        ])
        provider = report.get("_metadata", {}).get("llm_provider", "unknown")
        
        logger.info(
            f"Returning fully cached enhancement for report: {report_id}",
            report_id=report_id,
            provider_used=provider,
            critical_findings=critical_findings
        )
        
        return EnhancementResponse(
            success=True,
            report_id=report_id,
            enhanced_report=report,
            enhancement_summary={
                "translation_added": True,
                "impression_analysis_added": True,
                "critical_findings": critical_findings
            },
            llm_provider_used=provider,
            from_cache=True
        )
    
    try:
        enhancements = {}
        provider_used = None
        enhancement_tasks = []
        
        # Add translation if missing
        if "translated_findings" not in report:
            enhancement_tasks.append("translation")
            logger.info(f"Starting translation enhancement for report: {report_id}", report_id=report_id)
            
            # Translation with span management
            if LANGFUSE_AVAILABLE and langfuse:
                with langfuse.start_as_current_span(name="enhance-translation") as trans_span:
                    trans_span.update_trace(
                        tags=["translation", "enhancement", "patient-friendly"]
                    )
                    translation_result = await translation_service.translate_findings(report["findings"], difficulty_threshold)
            else:
                translation_result = await translation_service.translate_findings(report["findings"], difficulty_threshold)
            
            if translation_result.success:
                # Convert Pydantic models to dictionaries for serialization
                translated_findings_dict = {}
                for region, findings in translation_result.translated_findings.items():
                    translated_findings_dict[region] = [
                        finding.model_dump() if hasattr(finding, 'model_dump') else finding.dict()
                        for finding in findings
                    ]
                enhancements["translated_findings"] = translated_findings_dict
                enhancements["entity_translations"] = getattr(translation_result, 'entity_translations', {})
                provider_used = translation_result.provider_used
                
                logger.info(
                    f"Translation enhancement completed for report: {report_id}",
                    report_id=report_id,
                    provider_used=provider_used,
                    entity_translations_count=len(enhancements.get("entity_translations", {}))
                )
            else:
                logger.error(
                    f"Translation enhancement failed for report: {report_id}",
                    report_id=report_id,
                    error_message=translation_result.error_message
                )
        
        # Add impression analysis if missing
        if "enhanced_impressions" not in report:
            enhancement_tasks.append("impression_analysis")
            logger.info(f"Starting impression analysis enhancement for report: {report_id}", report_id=report_id)
            
            # Impression analysis with span management
            if LANGFUSE_AVAILABLE and langfuse:
                with langfuse.start_as_current_span(name="enhance-impression") as impression_span:
                    impression_span.update_trace(
                        tags=["impression-analysis", "enhancement", "follow-up-detection"]
                    )
                    impression_result = await impression_service.analyze_impressions(report["impressions"])
            else:
                impression_result = await impression_service.analyze_impressions(report["impressions"])
            
            if impression_result.success:
                # Convert Pydantic models to dictionaries for serialization
                enhanced_impressions_dict = [
                    impression.model_dump() if hasattr(impression, 'model_dump') else impression.dict()
                    for impression in impression_result.enhanced_impressions
                ]
                enhancements["enhanced_impressions"] = enhanced_impressions_dict
                enhancements["impression_analysis_summary"] = impression_result.analysis_summary
                provider_used = provider_used or impression_result.provider_used
                
                critical_count = len([
                    imp for imp in impression_result.enhanced_impressions 
                    if getattr(imp, 'urgency_level', '') == 'critical'
                ])
                
                logger.info(
                    f"Impression analysis enhancement completed for report: {report_id}",
                    report_id=report_id,
                    provider_used=impression_result.provider_used,
                    total_impressions=len(enhanced_impressions_dict),
                    critical_findings=critical_count
                )
            else:
                logger.error(
                    f"Impression analysis enhancement failed for report: {report_id}",
                    report_id=report_id,
                    error_message=getattr(impression_result, 'error_message', 'Unknown error')
                )
        
        if enhancements:
            enhancements["_metadata"] = {
                "enhancement_timestamp": datetime.now().isoformat(),
                "llm_provider": provider_used
            }
            
            logger.info(
                f"Saving enhancements for report: {report_id}",
                report_id=report_id,
                enhancement_tasks=enhancement_tasks,
                provider_used=provider_used
            )
            
            # Save enhancements
            enhanced_report = await report_service.save_enhanced_report(
                report_id=report_id,
                enhancements=enhancements
            )
            
            # Note: Database updates are handled internally by the translation service
            # to avoid duplicate NER extraction. The service already saves translations
            # using the pre-extracted entities from the context building phase.
            
            logger.info(
                f"Enhancements saved successfully for report: {report_id}",
                report_id=report_id,
                tasks_completed=enhancement_tasks
            )
        else:
            enhanced_report = report
            logger.info(
                f"No enhancements needed for report: {report_id}",
                report_id=report_id
            )
        
        return EnhancementResponse(
            success=True,
            report_id=report_id,
            enhanced_report=enhanced_report,
            enhancement_summary={
                "translation_added": "translated_findings" in enhancements,
                "impression_analysis_added": "enhanced_impressions" in enhancements,
                "critical_findings": len([
                    imp for imp in enhanced_report.get("enhanced_impressions", [])
                    if imp.get("urgency_level") == "critical"
                ])
            },
            llm_provider_used=provider_used or "none",
            from_cache=len(enhancements) == 0
        )
        
    except Exception as e:
        raise LLMServiceError(f"Enhancement failed: {str(e)}")


@router.get("/translation-prompt/{report_id}", response_model=TranslationPromptResponse)
async def get_translation_prompt(
    report_id: str,
    report_service: ReportService = Depends(get_report_service),
    translation_service: DatabaseEnhancedTranslationService = Depends(get_translation_service)
) -> TranslationPromptResponse:
    """Get the prompt used for translation (debugging endpoint)"""
    logger.info(f"Translation prompt request for report: {report_id}", report_id=report_id)
    
    # Verify report exists
    report = await report_service.get_report(report_id)
    if not report:
        logger.warning(f"Translation prompt request failed - report not found: {report_id}", report_id=report_id)
        raise FileNotFoundError(f"Report not found: {report_id}")
    
    logger.debug(f"Retrieved translation prompts for report: {report_id}", report_id=report_id)
    
    return TranslationPromptResponse(
        prompt_version="1.0",
        single_prompt=translation_service.get_single_prompt(),
        batch_prompt=translation_service.get_batch_prompt()
    )


@router.get("/translation-status/{report_id}", response_model=TranslationStatusResponse)
async def get_translation_status(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> TranslationStatusResponse:
    """Check if a report has been translated"""
    logger.info(f"Translation status check for report: {report_id}", report_id=report_id)
    
    report = await report_service.get_report(report_id)
    if not report:
        logger.warning(f"Translation status check failed - report not found: {report_id}", report_id=report_id)
        raise FileNotFoundError(f"Report not found: {report_id}")
    
    has_translation = "translated_findings" in report
    provider_used = report.get("_metadata", {}).get("llm_provider") if has_translation else None
    translation_timestamp = report.get("_metadata", {}).get("translation_timestamp") if has_translation else None
    
    logger.info(
        f"Translation status retrieved for report: {report_id}",
        report_id=report_id,
        has_translation=has_translation,
        provider_used=provider_used,
        translation_timestamp=translation_timestamp
    )
    
    return TranslationStatusResponse(
        has_translation=has_translation,
        translated_findings=report.get("translated_findings") if has_translation else None,
        translation_timestamp=translation_timestamp,
        provider_used=provider_used
    )


@router.post("/update-translations", response_model=UpdateTranslationsResponse)
async def update_translations(
    request: UpdateTranslationsRequest
) -> UpdateTranslationsResponse:
    """Update entity translations in the database"""
    entity_count = len(request.entity_translations)
    logger.info(
        f"Translation update request received for {entity_count} entities",
        entity_count=entity_count,
        entities=list(request.entity_translations.keys())[:10]  # Log first 10 entities
    )
    
    try:
        from database.service import DatabaseService
        
        # Update translations in database
        logger.info("Starting database translation updates", entity_count=entity_count)
        result = await DatabaseService.update_entity_translations(request.entity_translations)
        
        logger.info(
            "Translation updates completed",
            entities_updated=result["entities_updated"],
            entities_created=result["entities_created"],
            total_processed=result["total_processed"],
            errors_count=len(result["errors"]),
            success=result["success"]
        )
        
        if result["errors"]:
            logger.warning(
                "Some translation updates failed",
                errors=result["errors"],
                error_count=len(result["errors"])
            )
        
        return UpdateTranslationsResponse(
            success=result["success"],
            entities_updated=result["entities_updated"],
            entities_created=result["entities_created"],
            total_processed=result["total_processed"],
            errors=result["errors"]
        )
        
    except Exception as e:
        logger.error(
            "Translation update process failed",
            exc_info=True,
            entity_count=entity_count,
            error_type=type(e).__name__,
            error_message=str(e)
        )
        raise HTTPException(status_code=500, detail=f"Failed to update translations: {str(e)}")
