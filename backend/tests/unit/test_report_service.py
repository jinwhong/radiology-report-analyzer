import pytest
import json
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch, mock_open

from services.report_service import ReportService
from services.pdf_parser import PDFParser
from core.exceptions import FileNotFoundError, ProcessingError


class TestReportService:
    
    def test_service_initialization(self, mock_pdf_parser):
        """Test report service initialization"""
        service = ReportService(mock_pdf_parser)
        assert service.pdf_parser == mock_pdf_parser
    
    async def test_process_pdf_success(self, mock_pdf_parser, temp_dirs, sample_report_data):
        """Test successful PDF processing"""
        # Setup
        service = ReportService(mock_pdf_parser)
        mock_pdf_parser.process_pdf.return_value = sample_report_data.copy()
        
        file_path = temp_dirs["upload_dir"] / "test.pdf"
        file_path.write_text("fake pdf content")
        
        # Execute
        result = await service.process_pdf(file_path, "test-id", "test.pdf")
        
        # Verify
        assert result["_metadata"]["report_id"] == "test-id"
        assert result["_metadata"]["original_filename"] == "test.pdf"
        assert result["_metadata"]["processing_version"] == "2.0"
        
        # Check file was saved
        json_path = temp_dirs["processed_dir"] / "test-id.json"
        assert json_path.exists()
        
        with open(json_path) as f:
            saved_data = json.load(f)
            assert saved_data["_metadata"]["report_id"] == "test-id"
    
    async def test_process_pdf_failure(self, mock_pdf_parser, temp_dirs):
        """Test PDF processing failure"""
        # Setup
        service = ReportService(mock_pdf_parser)
        mock_pdf_parser.process_pdf.side_effect = Exception("Processing failed")
        
        file_path = temp_dirs["upload_dir"] / "test.pdf"
        file_path.write_text("fake pdf content")
        
        # Execute & Verify
        with pytest.raises(ProcessingError, match="Failed to process PDF"):
            await service.process_pdf(file_path, "test-id", "test.pdf")
    
    async def test_get_report_success(self, mock_pdf_parser, temp_dirs, sample_report_data):
        """Test successful report retrieval"""
        # Setup
        service = ReportService(mock_pdf_parser)
        
        json_path = temp_dirs["processed_dir"] / "test-id.json"
        with open(json_path, "w") as f:
            json.dump(sample_report_data, f)
        
        # Execute
        result = await service.get_report("test-id")
        
        # Verify
        assert result is not None
        assert result["patient"]["name"] == "Test Patient"
        assert result["_metadata"]["report_id"] == "test-report-id"
    
    async def test_get_report_not_found(self, mock_pdf_parser, temp_dirs):
        """Test report retrieval when file doesn't exist"""
        service = ReportService(mock_pdf_parser)
        
        result = await service.get_report("nonexistent-id")
        
        assert result is None
    
    async def test_get_report_corrupted_file(self, mock_pdf_parser, temp_dirs):
        """Test report retrieval with corrupted JSON file"""
        # Setup
        service = ReportService(mock_pdf_parser)
        
        json_path = temp_dirs["processed_dir"] / "test-id.json"
        json_path.write_text("invalid json content")
        
        # Execute & Verify
        with pytest.raises(ProcessingError, match="Failed to read report"):
            await service.get_report("test-id")
    
    async def test_get_all_reports(self, mock_pdf_parser, temp_dirs, sample_report_data):
        """Test getting all reports"""
        # Setup
        service = ReportService(mock_pdf_parser)
        
        # Create multiple reports
        for i in range(3):
            report_data = sample_report_data.copy()
            report_data["_metadata"]["report_id"] = f"test-id-{i}"
            report_data["patient"]["name"] = f"Patient {i}"
            
            json_path = temp_dirs["processed_dir"] / f"test-id-{i}.json"
            with open(json_path, "w") as f:
                json.dump(report_data, f)
        
        # Execute
        result = await service.get_all_reports()
        
        # Verify
        assert len(result) == 3
        assert all(item.id.startswith("test-id-") for item in result)
        assert all(item.patient_name.startswith("Patient") for item in result)
        # Should be sorted by upload timestamp, newest first
        assert result[0].id == "test-id-2"  # Assuming same timestamp, sorted by filename
    
    async def test_delete_report_success(self, mock_pdf_parser, temp_dirs, sample_report_data):
        """Test successful report deletion"""
        # Setup
        service = ReportService(mock_pdf_parser)
        
        # Create report files
        json_path = temp_dirs["processed_dir"] / "test-id.json"
        pdf_path = temp_dirs["upload_dir"] / "test-id.pdf"
        
        with open(json_path, "w") as f:
            json.dump(sample_report_data, f)
        pdf_path.write_text("fake pdf content")
        
        # Execute
        await service.delete_report("test-id")
        
        # Verify
        assert not json_path.exists()
        assert not pdf_path.exists()
    
    async def test_delete_report_not_found(self, mock_pdf_parser, temp_dirs):
        """Test report deletion when report doesn't exist"""
        service = ReportService(mock_pdf_parser)
        
        with pytest.raises(FileNotFoundError, match="Report not found"):
            await service.delete_report("nonexistent-id")
    
    async def test_save_enhanced_report(self, mock_pdf_parser, temp_dirs, sample_report_data):
        """Test saving enhanced report data"""
        # Setup
        service = ReportService(mock_pdf_parser)
        
        json_path = temp_dirs["processed_dir"] / "test-id.json"
        with open(json_path, "w") as f:
            json.dump(sample_report_data, f)
        
        enhancements = {
            "translated_findings": {"brain": [{"translated": "data"}]},
            "_metadata": {"enhancement_timestamp": "2024-01-15T11:00:00"}
        }
        
        # Execute
        result = await service.save_enhanced_report("test-id", enhancements)
        
        # Verify
        assert "translated_findings" in result
        assert result["_metadata"]["enhancement_timestamp"] == "2024-01-15T11:00:00"
        
        # Check file was updated
        with open(json_path) as f:
            saved_data = json.load(f)
            assert "translated_findings" in saved_data
    
    async def test_get_enhanced_report_with_enhancements(self, mock_pdf_parser, temp_dirs, sample_report_data):
        """Test getting enhanced report when enhancements exist"""
        # Setup
        service = ReportService(mock_pdf_parser)
        
        enhanced_data = sample_report_data.copy()
        enhanced_data["translated_findings"] = {"brain": [{"translated": "data"}]}
        
        json_path = temp_dirs["processed_dir"] / "test-id.json"
        with open(json_path, "w") as f:
            json.dump(enhanced_data, f)
        
        # Execute
        result = await service.get_enhanced_report("test-id")
        
        # Verify
        assert result is not None
        assert "translated_findings" in result
    
    async def test_get_enhanced_report_no_enhancements(self, mock_pdf_parser, temp_dirs, sample_report_data):
        """Test getting enhanced report when no enhancements exist"""
        # Setup
        service = ReportService(mock_pdf_parser)
        
        json_path = temp_dirs["processed_dir"] / "test-id.json"
        with open(json_path, "w") as f:
            json.dump(sample_report_data, f)
        
        # Execute
        result = await service.get_enhanced_report("test-id")
        
        # Verify
        assert result is None