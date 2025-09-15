import pytest
import tempfile
import shutil
from pathlib import Path
from fastapi.testclient import TestClient
from unittest.mock import Mock

from app.main import app
from app.config import settings
from services.pdf_parser import PDFParser
from services.report_service import ReportService
from services.llm.service import LLMService


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


@pytest.fixture
def temp_dirs():
    """Create temporary directories for testing"""
    temp_dir = Path(tempfile.mkdtemp())
    upload_dir = temp_dir / "uploads"
    processed_dir = temp_dir / "processed"
    
    upload_dir.mkdir()
    processed_dir.mkdir()
    
    # Patch settings to use temp directories
    original_upload_dir = settings.upload_dir
    original_processed_dir = settings.processed_dir
    
    settings.upload_dir = upload_dir
    settings.processed_dir = processed_dir
    
    yield {
        "temp_dir": temp_dir,
        "upload_dir": upload_dir,
        "processed_dir": processed_dir
    }
    
    # Cleanup
    settings.upload_dir = original_upload_dir
    settings.processed_dir = original_processed_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def mock_pdf_parser():
    """Create mock PDF parser"""
    parser = Mock(spec=PDFParser)
    parser.process_pdf.return_value = {
        "patient": {"name": "Test Patient", "dob": "1990-01-01", "mrn": "12345"},
        "exam": {"date": "2024-01-15", "type": "MRI Brain", "location": "Test Hospital"},
        "clinical_info": {"reason": "Headache", "history": "No prior history"},
        "findings": {
            "head": [
                {"body_part": "head", "sub_region": "BRAIN", "description": "BRAIN: Normal brain parenchyma"}
            ]
        },
        "impressions": [
            {"text": "No acute findings"}
        ],
        "summary": {
            "total_findings": 1
        }
    }
    return parser


@pytest.fixture
def mock_llm_service():
    """Create mock LLM service"""
    service = Mock(spec=LLMService)
    service.is_configured.return_value = True
    service.get_available_providers.return_value = ["openai"]
    service.get_provider_status.return_value = {"openai": True}
    return service


@pytest.fixture
def sample_report_data():
    """Sample report data for testing"""
    return {
        "patient": {
            "name": "Test Patient",
            "dob": "1990-01-01",
            "mrn": "12345"
        },
        "exam": {
            "date": "2024-01-15",
            "type": "MRI Brain",
            "location": "Test Hospital"
        },
        "clinical_info": {
            "reason": "Headache",
            "history": "No prior history"
        },
        "findings": {
            "head": [
                {
                    "body_part": "head",
                    "sub_region": "BRAIN", 
                    "description": "BRAIN: Normal brain parenchyma"
                }
            ]
        },
        "impressions": [
            {
                "text": "No acute findings"
            }
        ],
        "summary": {
            "total_findings": 1
        },
        "_metadata": {
            "report_id": "test-report-id",
            "upload_timestamp": "2024-01-15T10:30:00",
            "original_filename": "test_report.pdf",
            "processing_version": "2.0"
        }
    }


@pytest.fixture
def sample_pdf_file():
    """Create a sample PDF file for testing"""
    # This would need a real PDF file for integration tests
    # For unit tests, we can mock the file operations
    return b"fake pdf content"