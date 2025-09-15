import pytest
import json
from io import BytesIO
from fastapi.testclient import TestClient


class TestHealthEndpoints:
    
    def test_health_check(self, client):
        """Test basic health check endpoint"""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "Radiology Report Analyzer"
    
    def test_readiness_check(self, client):
        """Test readiness check endpoint"""
        response = client.get("/health/ready")
        
        assert response.status_code == 200
        data = response.json()
        assert "ready" in data
        assert "database" in data
        assert "storage" in data


class TestUploadEndpoints:
    
    def test_upload_invalid_file_type(self, client):
        """Test upload with invalid file type"""
        file_content = b"fake content"
        files = {"file": ("test.txt", BytesIO(file_content), "text/plain")}
        
        response = client.post("/upload", files=files)
        
        assert response.status_code == 400
        assert "Only PDF files are allowed" in response.json()["detail"]
    
    @pytest.mark.skip(reason="Requires mock setup for PDF processing")
    def test_upload_valid_pdf(self, client, sample_pdf_file):
        """Test upload with valid PDF file"""
        files = {"file": ("test.pdf", BytesIO(sample_pdf_file), "application/pdf")}
        
        response = client.post("/upload", files=files)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "report_id" in data
        assert data["filename"] == "test.pdf"


class TestReportEndpoints:
    
    def test_get_reports_empty(self, client, temp_dirs):
        """Test getting reports when none exist"""
        response = client.get("/reports")
        
        assert response.status_code == 200
        data = response.json()
        assert data == []
    
    def test_get_nonexistent_report(self, client):
        """Test getting a report that doesn't exist"""
        response = client.get("/reports/nonexistent-id")
        
        assert response.status_code == 404
        assert "Report not found" in response.json()["detail"]
    
    def test_get_nonexistent_pdf(self, client):
        """Test getting PDF for nonexistent report"""
        response = client.get("/reports/nonexistent-id/pdf")
        
        assert response.status_code == 404
        assert "PDF not found" in response.json()["detail"]
    
    @pytest.mark.skip(reason="Requires mock setup for report creation")
    def test_get_report_success(self, client, sample_report_data, temp_dirs):
        """Test successful report retrieval"""
        # Would need to setup a report first
        pass
    
    def test_delete_nonexistent_report(self, client):
        """Test deleting a report that doesn't exist"""
        response = client.delete("/upload/nonexistent-id")
        
        assert response.status_code == 404


class TestLLMEndpoints:
    
    def test_llm_status(self, client):
        """Test LLM status endpoint"""
        response = client.get("/llm/status")
        
        assert response.status_code == 200
        data = response.json()
        assert "configured" in data
        assert "available_providers" in data
        assert "service_status" in data
    
    def test_translate_nonexistent_report(self, client):
        """Test translation for nonexistent report"""
        response = client.post("/llm/translate/nonexistent-id")
        
        assert response.status_code == 404
        assert "Report not found" in response.json()["detail"]
    
    def test_analyze_nonexistent_report(self, client):
        """Test impression analysis for nonexistent report"""
        response = client.post("/llm/analyze/nonexistent-id")
        
        assert response.status_code == 404
        assert "Report not found" in response.json()["detail"]
    
    def test_enhance_nonexistent_report(self, client):
        """Test enhancement for nonexistent report"""
        response = client.post("/llm/enhance/nonexistent-id")
        
        assert response.status_code == 404
        assert "Report not found" in response.json()["detail"]
    
    def test_translation_prompt_nonexistent_report(self, client):
        """Test translation prompt for nonexistent report"""
        response = client.get("/llm/translation-prompt/nonexistent-id")
        
        assert response.status_code == 404
        assert "Report not found" in response.json()["detail"]
    
    def test_translation_status_nonexistent_report(self, client):
        """Test translation status for nonexistent report"""
        response = client.get("/llm/translation-status/nonexistent-id")
        
        assert response.status_code == 404
        assert "Report not found" in response.json()["detail"]


class TestErrorHandling:
    
    def test_404_endpoint(self, client):
        """Test 404 for nonexistent endpoint"""
        response = client.get("/nonexistent-endpoint")
        
        assert response.status_code == 404
    
    def test_method_not_allowed(self, client):
        """Test method not allowed"""
        response = client.put("/health")
        
        assert response.status_code == 405