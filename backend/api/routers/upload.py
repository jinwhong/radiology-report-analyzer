import uuid
import asyncio
from pathlib import Path

import aiofiles
from fastapi import APIRouter, File, UploadFile, Depends

from app.config import settings
from api.schemas import UploadResponse, ReprocessResponse, DeleteResponse
from core.exceptions import InvalidFileFormatError, ProcessingError, FileNotFoundError
from services.report_service import ReportService
from app.dependencies import get_report_service

router = APIRouter(
    prefix="/upload",
    tags=["upload"]
)

UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1MB


@router.post("", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    report_service: ReportService = Depends(get_report_service)
) -> UploadResponse:
    """Upload and process a PDF file"""

    if not file.filename.lower().endswith(".pdf"):
        raise InvalidFileFormatError("Only PDF files are allowed")

    report_id = str(uuid.uuid4())
    file_extension = Path(file.filename).suffix
    saved_filename = f"{report_id}{file_extension}"
    file_path = settings.upload_dir / saved_filename

    total_bytes = 0
    try:
        async with aiofiles.open(file_path, "wb") as buffer:
            while True:
                chunk = await file.read(UPLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                projected_size = total_bytes + len(chunk)
                if projected_size > settings.max_upload_size:
                    raise InvalidFileFormatError(
                        f"File size exceeds maximum allowed size of {settings.max_upload_size / 1024 / 1024}MB"
                    )
                await buffer.write(chunk)
                total_bytes = projected_size
    except InvalidFileFormatError:
        if file_path.exists():
            await asyncio.to_thread(file_path.unlink)
        raise
    except Exception as exc:
        if file_path.exists():
            await asyncio.to_thread(file_path.unlink)
        raise ProcessingError(f"Error saving PDF: {str(exc)}")
    finally:
        await file.close()

    try:
        await report_service.process_pdf(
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

    except InvalidFileFormatError:
        if file_path.exists():
            await asyncio.to_thread(file_path.unlink)
        raise
    except Exception as exc:
        if file_path.exists():
            await asyncio.to_thread(file_path.unlink)
        raise ProcessingError(f"Error processing PDF: {str(exc)}")


@router.post("/{report_id}/reprocess", response_model=ReprocessResponse)
async def reprocess_report(
    report_id: str,
    report_service: ReportService = Depends(get_report_service)
) -> ReprocessResponse:
    """Reprocess an existing PDF file"""

    import time
    start_time = time.time()

    try:
        pdf_files = list(settings.upload_dir.glob(f"{report_id}.*"))
        if not pdf_files:
            raise FileNotFoundError(f"No PDF found for report ID: {report_id}")

        pdf_path = pdf_files[0]

        json_path = settings.processed_dir / f"{report_id}.json"
        original_filename = "unknown.pdf"

        if json_path.exists():
            existing_data = await asyncio.to_thread(
                ReportService._read_report_backup, json_path
            )
            original_filename = existing_data.get("_metadata", {}).get(
                "original_filename", "unknown.pdf"
            )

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

