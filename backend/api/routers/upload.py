import uuid
import shutil
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, File, UploadFile, Depends
from typing import Dict, Any

from app.config import settings
from api.schemas import UploadResponse, ReprocessResponse, DeleteResponse
from core.exceptions import InvalidFileFormatError, ProcessingError, FileNotFoundError
from services.report_service import ReportService
from app.dependencies import get_report_service

router = APIRouter(
    prefix="/upload",
    tags=["upload"]
)


@router.post("", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    report_service: ReportService = Depends(get_report_service)
) -> UploadResponse:
    """Upload and process a PDF file"""
    
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise InvalidFileFormatError("Only PDF files are allowed")
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    if file_size > settings.max_upload_size:
        raise InvalidFileFormatError(
            f"File size exceeds maximum allowed size of {settings.max_upload_size / 1024 / 1024}MB"
        )
    
    try:
        # Generate unique ID for this report
        report_id = str(uuid.uuid4())
        
        # Save uploaded file
        file_extension = Path(file.filename).suffix
        saved_filename = f"{report_id}{file_extension}"
        file_path = settings.upload_dir / saved_filename
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process the PDF
        report_data = await report_service.process_pdf(
            file_path=file_path,
            report_id=report_id,
            original_filename=file.filename
        )
        
        return UploadResponse(
            success=True,
            message="PDF processed successfully",
            report_id=report_id,
            filename=file.filename
        )
        
    except Exception as e:
        # Clean up on error
        if 'file_path' in locals() and file_path.exists():
            file_path.unlink()
        raise ProcessingError(f"Error processing PDF: {str(e)}")


@router.post("/{report_id}/reprocess", response_model=ReprocessResponse)
async def reprocess_report(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> ReprocessResponse:
    """Reprocess an existing PDF file"""
    
    import time
    start_time = time.time()
    
    try:
        # Check if PDF exists
        pdf_files = list(settings.upload_dir.glob(f"{report_id}.*"))
        if not pdf_files:
            raise FileNotFoundError(f"No PDF found for report ID: {report_id}")
        
        pdf_path = pdf_files[0]
        
        # Get original filename from existing report
        json_path = settings.processed_dir / f"{report_id}.json"
        original_filename = "unknown.pdf"
        
        if json_path.exists():
            import json
            with open(json_path, "r") as f:
                existing_data = json.load(f)
                original_filename = existing_data.get("_metadata", {}).get(
                    "original_filename", "unknown.pdf"
                )
        
        # Reprocess the PDF
        await report_service.process_pdf(
            file_path=pdf_path,
            report_id=report_id,
            original_filename=original_filename
        )
        
        processing_time = time.time() - start_time
        
        return ReprocessResponse(
            success=True,
            message="Report reprocessed successfully",
            report_id=report_id,
            processing_time=processing_time
        )
        
    except Exception as e:
        raise ProcessingError(f"Error reprocessing report: {str(e)}")


@router.delete("/{report_id}", response_model=DeleteResponse)
async def delete_report(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> DeleteResponse:
    """Delete a report and all associated files"""
    
    try:
        await report_service.delete_report(report_id)
        
        return DeleteResponse(
            success=True,
            message="Report deleted successfully"
        )
        
    except FileNotFoundError as e:
        raise e
    except Exception as e:
        raise ProcessingError(f"Error deleting report: {str(e)}")