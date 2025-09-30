import json
import asyncio
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import asdict

from app.config import settings
from api.schemas import ReportListItem, ReportMetadataResponse
from core.exceptions import FileNotFoundError, ProcessingError
from core.logging_utils import ContextLogger
from services.pdf_parser import PDFParser

# Initialize logger with request context support
logger = ContextLogger(logging.getLogger(__name__))


class ReportService:
    """Service for managing radiology reports"""
    
    def __init__(self, pdf_parser: PDFParser):
        self.pdf_parser = pdf_parser
        self.upload_dir = settings.upload_dir
        self.processed_dir = settings.processed_dir

    @staticmethod
    def _write_report_backup(path: Path, report_data: Dict[str, Any]) -> None:
        """Persist processed report JSON to disk from a worker thread."""
        path.write_text(json.dumps(report_data, indent=2), encoding='utf-8')

    @staticmethod
    def _read_report_backup(path: Path) -> Dict[str, Any]:
        """Load a processed report JSON file from disk in a worker thread."""
        with open(path, 'r', encoding='utf-8') as handle:
            return json.load(handle)

    
    async def process_pdf(
        self, 
        file_path: Path, 
        report_id: str, 
        original_filename: str
    ) -> Dict[str, Any]:
        """Process a PDF file and save the report data"""
        
        try:
            report_data = await asyncio.to_thread(self.pdf_parser.process_pdf, str(file_path))

            if "_metadata" not in report_data:
                report_data["_metadata"] = {}

            report_data["_metadata"].update({
                "upload_timestamp": datetime.now().isoformat(),
                "report_id": report_id,
                "original_filename": original_filename,
                "processing_version": "2.0"
            })

            from database.service import DatabaseService
            await DatabaseService.save_report(report_data)

            json_path = self.processed_dir / f"{report_id}.json"
            await asyncio.to_thread(self._write_report_backup, json_path, report_data)

            return report_data

        except Exception as e:
            raise ProcessingError(f"Failed to process PDF: {str(e)}")
    

    async def get_report_metadata(self, report_id: str) -> Optional[ReportMetadataResponse]:
        """Get report metadata by ID"""
        report = await self.get_report(report_id)
        if not report:
            return None

        metadata = dict(report.get("_metadata", {}))
        patient = report.get("patient", {})
        exam = report.get("exam", {})
        summary = report.get("summary", {})

        metadata.setdefault("report_id", report_id)

        upload_timestamp_str = metadata.get("upload_timestamp")
        upload_timestamp = datetime.now()
        if upload_timestamp_str:
            try:
                upload_timestamp = datetime.fromisoformat(upload_timestamp_str)
            except ValueError:
                for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
                    try:
                        upload_timestamp = datetime.strptime(upload_timestamp_str, fmt)
                        break
                    except ValueError:
                        continue

        has_translation = "translated_findings" in report
        has_analysis = "enhanced_impressions" in report
        has_entities = "extracted_entities" in report

        filename = metadata.get("original_filename") or metadata.get("source_file") or "Unknown"

        return ReportMetadataResponse(
            id=str(metadata.get("report_id", report_id)),
            filename=filename,
            patient_name=patient.get("name"),
            patient_dob=patient.get("dob"),
            patient_gender=patient.get("gender"),
            exam_date=exam.get("date"),
            upload_timestamp=upload_timestamp,
            total_findings=summary.get("total_findings", 0),
            has_translation=has_translation,
            has_analysis=has_analysis,
            has_entities=has_entities,
            metadata=metadata
        )

    async def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        """Get a report by ID"""
        
        # Try database first if configured
        from database.service import DatabaseService, is_database_configured
        
        if is_database_configured():
            logger.info(f"Database configured, fetching report {report_id} from database")
            try:
                report_data = await DatabaseService.get_report_by_id(report_id)
            except Exception as exc:  # Defensive: surface unexpected errors
                logger.error(
                    "Database lookup failed for report",
                    report_id=report_id,
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                    exc_info=True
                )
                raise ProcessingError(f"Failed to retrieve report {report_id} from database")

            if report_data is None:
                logger.warning(
                    "Report not found in database",
                    report_id=report_id
                )
                raise FileNotFoundError(f"Report not found: {report_id}")

            logger.info(f"Report {report_id} found in database: True")
            return report_data

        # Fallback to file system when database is not configured
        json_path = self.processed_dir / f"{report_id}.json"

        if not json_path.exists():
            return None
        
        try:
            return await asyncio.to_thread(self._read_report_backup, json_path)
        except Exception as e:
            raise ProcessingError(f"Failed to read report: {str(e)}")
    
    async def get_all_reports(self) -> List[ReportListItem]:
        """Get list of all processed reports"""
        
        # Try database first if configured
        from database.service import DatabaseService, is_database_configured
        
        if is_database_configured():
            logger.info("Database is configured, fetching reports from database")
            db_reports = await DatabaseService.list_reports()
            logger.info(f"Found {len(db_reports)} reports in database")
            
            # Convert database format to ReportListItem (even if empty list)
            reports = []
            for db_report in db_reports:
                report_item = ReportListItem(
                    id=db_report["id"],
                    filename=db_report["filename"],
                    patient_name=db_report.get("patient_name"),
                    patient_dob=db_report.get("patient_dob"),
                    patient_gender=db_report.get("patient_gender"),
                    exam_date=db_report.get("exam_date"),
                    upload_timestamp=datetime.fromisoformat(db_report["upload_timestamp"]),
                    total_findings=0,  # This would need to be computed from raw_data if needed
                    has_translation=db_report["has_translation"],
                    has_analysis=db_report["has_analysis"],
                    has_entities=db_report["has_entities"]
                )
                reports.append(report_item)
            
            # Always return database results when database is configured (even if empty)
            logger.info(f"Returning {len(reports)} reports from database")
            return reports
        
        # Fallback to file system
        logger.info("Database not configured, falling back to file system")
        reports = []
        
        for json_file in self.processed_dir.glob("*.json"):
            try:
                data = await asyncio.to_thread(self._read_report_backup, json_file)
                
                metadata = data.get("_metadata", {})
                patient = data.get("patient", {})
                exam = data.get("exam", {})
                summary = data.get("summary", {})
                
                # Check for enhancements
                has_translation = "translated_findings" in data
                has_analysis = "enhanced_impressions" in data
                has_entities = "extracted_entities" in data
                
                report_item = ReportListItem(
                    id=json_file.stem,
                    filename=metadata.get(
                        "original_filename", metadata.get("source_file", "Unknown")
                    ),
                    patient_name=patient.get("name"),
                    patient_dob=patient.get("dob"),
                    patient_gender=patient.get("sex") or patient.get("gender"),
                    exam_date=exam.get("date"),
                    upload_timestamp=datetime.fromisoformat(
                        metadata.get("upload_timestamp", datetime.now().isoformat())
                    ),
                    total_findings=summary.get("total_findings", 0),
                    has_translation=has_translation,
                    has_analysis=has_analysis,
                    has_entities=has_entities
                )
                
                reports.append(report_item)
                
            except Exception as e:
                # Log error but continue processing other reports
                print(f"Error loading report {json_file}: {e}")
                continue
        
        # Sort by upload timestamp, newest first
        reports.sort(key=lambda x: x.upload_timestamp, reverse=True)
        
        return reports
    
    async def delete_report(self, report_id: str) -> None:
        """Delete a report and all associated files and database records"""
        
        # Check if report exists (either in file system or database)
        json_path = self.processed_dir / f"{report_id}.json"
        file_exists = json_path.exists()
        
        # Check database if configured
        db_exists = False
        db_configured = False
        try:
            from database.service import DatabaseService, is_database_configured
            db_configured = is_database_configured()
            logger.info(f"Database configured: {db_configured}", report_id=report_id)
            
            if db_configured:
                db_report = await DatabaseService.get_report_by_id(report_id)
                db_exists = db_report is not None
                logger.info(f"Report exists in database: {db_exists}", report_id=report_id)
        except Exception as e:
            logger.warning(f"Could not check database for report {report_id}: {str(e)}")
        
        # Report must exist in at least one location
        if not file_exists and not db_exists:
            raise FileNotFoundError(f"Report not found: {report_id}")
        
        logger.info(
            f"Deleting report: {report_id}",
            report_id=report_id,
            file_exists=file_exists,
            db_exists=db_exists,
            db_configured=db_configured,
            json_path=str(json_path)
        )
        
        # Delete from database first (if configured and exists)
        if db_exists:
            try:
                from database.service import DatabaseService
                deletion_success = await DatabaseService.delete_report_cascade(report_id)
                if deletion_success:
                    logger.info(f"Successfully deleted report from database: {report_id}", report_id=report_id)
                else:
                    logger.warning(f"Failed to delete report from database: {report_id}", report_id=report_id)
            except Exception as e:
                logger.error(
                    f"Error deleting report from database: {report_id}",
                    report_id=report_id,
                    error_type=type(e).__name__,
                    error_message=str(e),
                    exc_info=True
                )
                # Continue with file deletion even if database deletion fails
        
        # Delete files (if they exist)
        files_deleted = 0
        
        # Delete JSON file
        if file_exists:
            try:
                logger.info(f"Attempting to delete JSON file: {json_path}", report_id=report_id)
                await asyncio.to_thread(json_path.unlink)
                files_deleted += 1
                logger.info(f"Successfully deleted JSON file: {json_path}", report_id=report_id)
            except Exception as e:
                logger.error(f"Failed to delete JSON file {json_path}: {str(e)}", report_id=report_id)
        else:
            logger.info(f"JSON file does not exist: {json_path}", report_id=report_id)
        
        # Delete PDF files
        pdf_files = list(self.upload_dir.glob(f"{report_id}.*"))
        logger.info(f"Found {len(pdf_files)} PDF files to delete: {[str(f) for f in pdf_files]}", report_id=report_id)
        
        for pdf_file in pdf_files:
            try:
                logger.info(f"Attempting to delete PDF file: {pdf_file}", report_id=report_id)
                await asyncio.to_thread(pdf_file.unlink)
                files_deleted += 1
                logger.info(f"Successfully deleted PDF file: {pdf_file}", report_id=report_id)
            except Exception as e:
                logger.error(f"Failed to delete PDF file {pdf_file}: {str(e)}", report_id=report_id)
        
        logger.info(
            f"Report deletion completed: {report_id}",
            report_id=report_id,
            files_deleted=files_deleted,
            database_deleted=db_exists
        )
    
    async def save_enhanced_report(
        self, 
        report_id: str, 
        enhancements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Save enhancements to an existing report"""
        
        # Get existing report
        report = await self.get_report(report_id)
        if not report:
            raise FileNotFoundError(f"Report not found: {report_id}")
        
        # Check if this includes translation data and save to database
        from database.service import DatabaseService
        translation_keys = ["translated_findings", "enhanced_impressions"]
        if any(key in enhancements for key in translation_keys):
            translation_data = {k: v for k, v in enhancements.items() if k in translation_keys}
            await DatabaseService.update_report_translation(report_id, translation_data)
        
        # Merge enhancements
        for key, value in enhancements.items():
            if key == "_metadata" and "_metadata" in report:
                # Merge metadata
                report["_metadata"].update(value)
            else:
                report[key] = value
        
        # Save updated report to file system as backup
        json_path = self.processed_dir / f"{report_id}.json"
        await asyncio.to_thread(self._write_report_backup, json_path, report)

        return report
    
    async def get_enhanced_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        """Get enhanced report if available, otherwise return None"""
        
        report = await self.get_report(report_id)
        
        if report and ("translated_findings" in report or "enhanced_impressions" in report):
            return report
        
        return None
    
    async def save_extracted_entities(
        self,
        report_id: str,
        extracted_entities: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Save extracted entities to an existing report"""
        
        # Save to database first
        from database.service import DatabaseService
        await DatabaseService.update_report_ner(report_id, extracted_entities)
        
        # Also save to file system for backup
        enhancements = {
            "extracted_entities": extracted_entities,
            "_metadata": {
                "entities_extracted_at": datetime.now().isoformat()
            }
        }
        
        return await self.save_enhanced_report(report_id, enhancements)
