import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response

from app.config import settings
from api.schemas import ReportListItem, RadiologyReport, ReportMetadataResponse
from api.schemas.pdf import PDFExportRequest, PDFExportResponse
from core.exceptions import FileNotFoundError
from services.report_service import ReportService
from services.pdf_generator import generate_patient_friendly_pdf
from app.dependencies import get_report_service

router = APIRouter(
    prefix="/reports",
    tags=["reports"]
)


@router.get("", response_model=List[ReportListItem])
async def get_reports(
    report_service: ReportService = Depends(get_report_service)
) -> List[ReportListItem]:
    """Get list of all processed reports"""
    return await report_service.get_all_reports()


@router.get("/{report_id}/metadata", response_model=ReportMetadataResponse)
async def get_report_metadata(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> ReportMetadataResponse:
    """Get metadata for a specific report"""
    metadata = await report_service.get_report_metadata(report_id)
    if not metadata:
        raise FileNotFoundError(f"Report not found: {report_id}")
    return metadata


@router.get("/{report_id}")
async def get_report(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> Dict[str, Any]:
    """Get a specific report by ID"""
    
    report = await report_service.get_report(report_id)
    if not report:
        raise FileNotFoundError(f"Report not found: {report_id}")
    
    return report


@router.get("/{report_id}/pdf")
async def get_report_pdf(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> FileResponse:
    """Get the original PDF file for a report"""
    
    # Find PDF file
    pdf_files = list(settings.upload_dir.glob(f"{report_id}.*"))
    
    if not pdf_files:
        raise FileNotFoundError(f"PDF not found for report: {report_id}")
    
    pdf_path = pdf_files[0]
    
    # Get original filename
    original_filename = "report.pdf"
    json_path = settings.processed_dir / f"{report_id}.json"
    
    if json_path.exists():
        with open(json_path, "r") as f:
            data = json.load(f)
            original_filename = data.get("_metadata", {}).get(
                "original_filename", "report.pdf"
            )
    
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=original_filename,
        headers={
            "Content-Disposition": f'inline; filename="{original_filename}"'
        }
    )


@router.get("/{report_id}/enhanced")
async def get_enhanced_report(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> Dict[str, Any]:
    """Get enhanced report data if available"""
    
    enhanced_report = await report_service.get_enhanced_report(report_id)
    
    if not enhanced_report:
        # Try to get regular report
        report = await report_service.get_report(report_id)
        if not report:
            raise FileNotFoundError(f"Report not found: {report_id}")
        
        # Return regular report with enhancement status
        return {
            "success": True,
            "enhanced_report": report,
            "enhancement_summary": {
                "has_translation": False,
                "has_analysis": False,
                "message": "No enhancement available. Use /enhance endpoint to add LLM enhancements."
            }
        }
    
    return {
        "success": True,
        "enhanced_report": enhanced_report,
        "enhancement_summary": {
            "has_translation": "translated_findings" in enhanced_report,
            "has_analysis": "enhanced_impressions" in enhanced_report,
            "message": "Enhanced report with LLM analysis"
        }
    }


@router.post("/{report_id}/export-pdf", response_model=PDFExportResponse)
async def export_patient_friendly_pdf(
    report_id: str,
    request: PDFExportRequest = PDFExportRequest(),
    report_service: ReportService = Depends(get_report_service)
) -> Response:
    """Export patient-friendly PDF report"""
    
    try:
        # Get enhanced report data
        enhanced_report = await report_service.get_enhanced_report(report_id)
        
        if not enhanced_report:
            # Try to get regular report
            report = await report_service.get_report(report_id)
            if not report:
                raise FileNotFoundError(f"Report not found: {report_id}")
            enhanced_report = report
        
        # Generate PDF with options
        pdf_bytes = await generate_patient_friendly_pdf(
            enhanced_report,
            anonymize=request.anonymize_patient_info,
            include_original=request.include_original_findings
        )
        
        # Generate filename
        if request.anonymize_patient_info:
            # Use generic filename for anonymized reports
            exam_date = enhanced_report.get('exam', {}).get('date', 'unknown_date')
            clean_date = exam_date.replace('-', '_').replace(':', '_').replace(' ', '_')
            filename = f"anonymized_report_{clean_date}.pdf"
        else:
            patient_name = enhanced_report.get('patient', {}).get('name', 'unknown')
            exam_date = enhanced_report.get('exam', {}).get('date', 'unknown_date')
            
            # Clean filename components
            clean_name = ''.join(c for c in patient_name.lower().replace(' ', '_') if c.isalnum() or c == '_')
            clean_date = exam_date.replace('-', '_').replace(':', '_').replace(' ', '_')
            
            filename = f"patient_report_{clean_name}_{clean_date}.pdf"
        
        # Create response headers
        headers = {
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": "application/pdf"
        }
        
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers=headers
        )
        
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF: {str(e)}")


@router.get("/{report_id}/export-pdf/info", response_model=PDFExportResponse)
async def get_pdf_export_info(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> PDFExportResponse:
    """Get information about PDF export availability"""
    
    try:
        enhanced_report = await report_service.get_enhanced_report(report_id)
        
        if not enhanced_report:
            report = await report_service.get_report(report_id)
            if not report:
                raise FileNotFoundError(f"Report not found: {report_id}")
            enhanced_report = report
        
        # Generate filename for preview
        patient_name = enhanced_report.get('patient', {}).get('name', 'unknown')
        exam_date = enhanced_report.get('exam', {}).get('date', 'unknown_date')
        
        clean_name = ''.join(c for c in patient_name.lower().replace(' ', '_') if c.isalnum() or c == '_')
        clean_date = exam_date.replace('-', '_').replace(':', '_').replace(' ', '_')
        
        filename = f"patient_report_{clean_name}_{clean_date}.pdf"
        
        return PDFExportResponse(
            success=True,
            filename=filename,
            size_bytes=0,  # Size not calculated until generation
            report_id=report_id,
            generation_timestamp=datetime.now().isoformat(),
            has_translations="translated_findings" in enhanced_report,
            has_enhanced_impressions="enhanced_impressions" in enhanced_report
        )
        
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get PDF info: {str(e)}")


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> Dict[str, Any]:
    """Delete a report and all associated files"""
    
    try:
        await report_service.delete_report(report_id)
        return {
            "success": True,
            "message": f"Report {report_id} deleted successfully"
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete report: {str(e)}")


@router.get("/{report_id}/entities")
async def get_report_entities(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> Dict[str, Any]:
    """Get all entities linked to a specific report"""
    
    try:
        from database.service import DatabaseService
        entities = await DatabaseService.get_report_entities(report_id)
        
        # Convert Entity objects to dictionaries
        entity_list = []
        for entity in entities:
            entity_list.append({
                "id": str(entity.id),
                "text": entity.text,
                "type": entity.type,
                "base_difficulty": entity.base_difficulty,
                "occurrence_count": entity.occurrence_count,
                "created_at": entity.created_at.isoformat(),
                "updated_at": entity.updated_at.isoformat() if entity.updated_at else None
            })
        
        return {
            "success": True,
            "report_id": report_id,
            "entities": entity_list,
            "total_entities": len(entity_list)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get report entities: {str(e)}")