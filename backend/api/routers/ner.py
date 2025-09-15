from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException

from api.schemas.ner import (
    NERExtractionRequest,
    NERExtractionResponse,
    ReportNERRequest,
    ReportNERResponse,
    BatchNERRequest,
    BatchNERResponse,
    NERStatusResponse
)
from core.exceptions import FileNotFoundError, LLMServiceError
from services.ner.ner_service import ner_service
from services.ner.schemas import TextSegment
from services.report_service import ReportService
from services.llm.service import llm_service
from app.dependencies import get_report_service

# Langfuse imports for tracing
try:
    from langfuse.decorators import observe, langfuse_context
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False

def trace_ner_operation(operation_name: str, **kwargs):
    """Conditional decorator for Langfuse tracing of NER operations"""
    def decorator(func):
        if LANGFUSE_AVAILABLE:
            return observe(
                name=operation_name,
                as_type="span",
                **kwargs
            )(func)
        else:
            return func
    return decorator

router = APIRouter(
    prefix="/ner",
    tags=["ner"]
)


@router.get("/status", response_model=NERStatusResponse)
async def get_ner_status() -> NERStatusResponse:
    """Check NER service status and configuration"""
    
    llm_available = llm_service.is_configured()
    
    return NERStatusResponse(
        configured=True,  # NER service is always configured if LLM is available
        llm_available=llm_available,
        supported_entity_types=["ImagingTest", "ImagingFindings", "BodyPart", "Direction", 
                                "Disease_Syndrome_Disorder", "Procedure", "Measurements"],
        service_info={
            "version": "1.0",
            "description": "LLM-based Named Entity Recognition for radiology reports"
        }
    )


@router.post("/extract", response_model=NERExtractionResponse)
async def extract_entities(request: NERExtractionRequest) -> NERExtractionResponse:
    """Extract medical entities from text using NER"""
    
    try:
        result = await ner_service.extract_entities(
            text=request.text,
            include_confidence=request.include_confidence
        )
        
        return NERExtractionResponse(
            success=True,
            result=result,
            error_message=None
        )
        
    except LLMServiceError as e:
        raise HTTPException(status_code=503, detail=f"LLM service error: {str(e)}")
    except Exception as e:
        return NERExtractionResponse(
            success=False,
            result=None,
            error_message=str(e)
        )


@router.post("/extract-batch", response_model=BatchNERResponse)
async def extract_entities_batch(request: BatchNERRequest) -> BatchNERResponse:
    """Extract entities from multiple text segments in batch"""
    
    try:
        # Convert request data to TextSegment objects
        segments = []
        for segment_data in request.segments:
            segment = TextSegment(
                text=segment_data.get('text', ''),
                segment_id=segment_data.get('segment_id'),
                section_type=segment_data.get('section_type')
            )
            segments.append(segment)
        
        batch_result = await ner_service.extract_entities_batch(
            segments=segments,
            include_confidence=request.include_confidence
        )
        
        return BatchNERResponse(
            success=True,
            results=batch_result.results,
            total_entities=batch_result.total_entities,
            entities_by_type=batch_result.entities_by_type,
            processing_time=batch_result.processing_time,
            error_message=None
        )
        
    except LLMServiceError as e:
        raise HTTPException(status_code=503, detail=f"LLM service error: {str(e)}")
    except Exception as e:
        return BatchNERResponse(
            success=False,
            results=[],
            total_entities=0,
            entities_by_type={},
            processing_time=0.0,
            error_message=str(e)
        )


@router.post("/reports/{report_id}/extract", response_model=ReportNERResponse)
@trace_ner_operation(
    "report_ner_extraction",
    metadata={"operation": "ner_extraction", "endpoint": "/reports/{report_id}/extract"}
)
async def extract_entities_from_report(
    report_id: str,
    request: ReportNERRequest,
    report_service: ReportService = Depends(get_report_service)
) -> ReportNERResponse:
    """Extract entities from a specific report's findings"""
    
    # Update Langfuse observation with dynamic metadata if available
    if LANGFUSE_AVAILABLE:
        try:
            langfuse_context.update_current_observation(
                metadata={
                    "operation": "ner_extraction",
                    "report_id": report_id,
                    "use_batch_processing": request.use_batch_processing,
                    "endpoint": "/reports/{report_id}/extract"
                },
                tags=["ner_extraction", f"report:{report_id}", "llm-operation"]
            )
        except Exception as e:
            # Silently continue if tracing fails
            pass
    
    try:
        # Get the report
        report = await report_service.get_report(report_id)
        if not report:
            raise FileNotFoundError(f"Report not found: {report_id}")
        
        # Extract entities from the report findings
        findings = report.get('findings', {})
        if not findings:
            return ReportNERResponse(
                success=True,
                report_id=report_id,
                extracted_entities={},
                total_entities=0,
                entities_by_type={},
                processing_time=0.0,
                error_message="No findings found in report"
            )
        
        extracted_entities = await ner_service.extract_from_report_findings(
            findings, 
            use_batch_processing=request.use_batch_processing
        )
        
        # Calculate totals
        total_entities = 0
        entities_by_type = {}
        total_processing_time = 0.0
        
        for body_part_results in extracted_entities.values():
            for result in body_part_results:
                total_entities += result.total_entities
                total_processing_time += result.processing_time or 0.0
                for entity_type, count in result.entities_by_type.items():
                    entities_by_type[entity_type] = entities_by_type.get(entity_type, 0) + count
        
        # Save extracted entities to report and link them in database
        if extracted_entities:
            # Convert NERResult objects to dictionaries for JSON serialization
            serializable_entities = {}
            all_entity_ids = []
            
            for body_part, results in extracted_entities.items():
                serializable_entities[body_part] = [result.dict() for result in results]
                
                # Extract entity IDs for database linking
                for result in results:
                    if hasattr(result, 'entities') and result.entities:
                        for entity in result.entities:
                            # Save entities to database and collect IDs
                            from database.service import DatabaseService
                            saved_entities = await DatabaseService.save_entities([entity])
                            for saved_entity in saved_entities:
                                all_entity_ids.append(str(saved_entity.id))
            
            # Save entities to report
            await report_service.save_extracted_entities(report_id, serializable_entities)
            
            # Link entities to report in database
            if all_entity_ids:
                from database.service import DatabaseService
                await DatabaseService.link_entities_to_report(report_id, all_entity_ids)
        
        return ReportNERResponse(
            success=True,
            report_id=report_id,
            extracted_entities=extracted_entities,
            total_entities=total_entities,
            entities_by_type=entities_by_type,
            processing_time=total_processing_time,
            error_message=None
        )
        
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except LLMServiceError as e:
        raise HTTPException(status_code=503, detail=f"LLM service error: {str(e)}")
    except Exception as e:
        return ReportNERResponse(
            success=False,
            report_id=report_id,
            extracted_entities={},
            total_entities=0,
            entities_by_type={},
            processing_time=0.0,
            error_message=str(e)
        )


@router.get("/reports/{report_id}/entities")
async def get_report_entities(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> Dict[str, Any]:
    """Get previously extracted entities for a report"""
    
    try:
        # Get the report
        report = await report_service.get_report(report_id)
        if not report:
            raise FileNotFoundError(f"Report not found: {report_id}")
        
        # Check if entities have been extracted from JSON file
        extracted_entities = report.get('extracted_entities', {})
        
        if not extracted_entities:
            # Fallback: Check if entities exist in database from translation process
            try:
                from database.service import DatabaseService
                db_report = await DatabaseService.get_report_by_id(report_id)
                if db_report and db_report.ner_results:
                    # Parse NER results from database
                    import json
                    extracted_entities = json.loads(db_report.ner_results)
                    
                    if extracted_entities:
                        # Update the JSON file with the database entities for consistency
                        await report_service.save_extracted_entities(report_id, extracted_entities)
                        
                        return {
                            "report_id": report_id,
                            "extracted_entities": extracted_entities,
                            "extraction_metadata": {
                                **report.get('_metadata', {}),
                                "source": "database_fallback",
                                "synced_to_file": True
                            }
                        }
            except Exception as e:
                # Log the fallback attempt but don't fail the request
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(
                    f"Failed to retrieve entities from database fallback for report {report_id}: {str(e)}"
                )
        
        if not extracted_entities:
            raise HTTPException(
                status_code=404, 
                detail="No entities found for this report. Run extraction first."
            )
        
        return {
            "report_id": report_id,
            "extracted_entities": extracted_entities,
            "extraction_metadata": report.get('_metadata', {})
        }
        
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))