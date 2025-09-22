import uuid
import asyncio
from pathlib import Path
from typing import List

import aiofiles
from fastapi import APIRouter, File, UploadFile, Depends, HTTPException

from app.config import settings
from api.schemas import (
    UploadResponse,
    ReprocessResponse,
    DeleteResponse,
    BatchUploadResponse,
    BatchUploadItem
)
from core.exceptions import (
    InvalidFileFormatError,
    ProcessingError,
    FileNotFoundError
)
from services.report_service import ReportService
from app.dependencies import get_report_service

router = APIRouter(
    prefix="/upload",
    tags=["upload"]
)

UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1MB


async def _process_upload_file(
    file: UploadFile,
    report_service: ReportService
) -> UploadResponse:
    """Shared implementation for processing a single uploaded PDF."""

    if not file.filename:
        raise InvalidFileFormatError("Filename is required")

    original_filename = file.filename
    file_extension = Path(original_filename).suffix.lower()
    allowed_extensions = {ext.lower() for ext in settings.allowed_extensions}
    if file_extension not in allowed_extensions:
        raise InvalidFileFormatError(
            f"Only the following extensions are allowed: {', '.join(settings.allowed_extensions)}"
        )

    report_id = str(uuid.uuid4())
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
            original_filename=original_filename
        )

        return UploadResponse(
            success=True,
            message="PDF processed successfully",
            report_id=report_id,
            filename=original_filename
        )

    except InvalidFileFormatError:
        if file_path.exists():
            await asyncio.to_thread(file_path.unlink)
        raise
    except Exception as exc:
        if file_path.exists():
            await asyncio.to_thread(file_path.unlink)
        raise ProcessingError(f"Error processing PDF: {str(exc)}")


@router.post("", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    report_service: ReportService = Depends(get_report_service)
) -> UploadResponse:
    """Upload and process a PDF file"""

    return await _process_upload_file(file, report_service)


@router.post("/batch", response_model=BatchUploadResponse)
async def upload_pdf_batch(
    files: List[UploadFile] = File(...),
    report_service: ReportService = Depends(get_report_service)
) -> BatchUploadResponse:
    """Upload and process multiple PDF files in a single batch."""

    if not files:
        raise InvalidFileFormatError("At least one PDF file must be provided")

    if len(files) > settings.upload_batch_max_files:
        raise InvalidFileFormatError(
            f"Cannot upload more than {settings.upload_batch_max_files} files in a single batch"
        )

    batch_id = str(uuid.uuid4())
    concurrency_limit = max(1, settings.upload_batch_concurrency)
    semaphore = asyncio.Semaphore(concurrency_limit)

    async def _process(file: UploadFile) -> BatchUploadItem:
        upload_name = file.filename or "unknown.pdf"
        async with semaphore:
            try:
                response = await _process_upload_file(file, report_service)
                return BatchUploadItem(
                    filename=response.filename,
                    success=True,
                    report_id=response.report_id,
                    message=response.message,
                    error=None
                )
            except HTTPException as exc:
                return BatchUploadItem(
                    filename=upload_name,
                    success=False,
                    report_id=None,
                    message="Upload failed",
                    error=str(exc.detail if hasattr(exc, "detail") else exc)
                )
            except Exception as exc:
                return BatchUploadItem(
                    filename=upload_name,
                    success=False,
                    report_id=None,
                    message="Upload failed",
                    error=str(exc)
                )

    results = await asyncio.gather(*(_process(upload_file) for upload_file in files))

    success_count = sum(1 for item in results if item.success)
    failure_count = len(results) - success_count
    batch_success = failure_count == 0
    summary_message = (
        f"Processed {success_count} of {len(results)} files successfully"
        if results else "No files were processed"
    )

    return BatchUploadResponse(
        batch_id=batch_id,
        success=batch_success,
        message=summary_message,
        total_files=len(results),
        success_count=success_count,
        failure_count=failure_count,
        results=results
    )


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

