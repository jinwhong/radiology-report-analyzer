import pytest
from unittest.mock import MagicMock, patch, mock_open
from services.pdf_parser import PDFParser
from core.exceptions import ProcessingError


class TestPDFParser:
    
    def test_parser_initialization(self):
        """Test PDF parser initialization"""
        parser = PDFParser()
        # Parser should initialize without any judgment rules
    
    @patch('pdfplumber.open')
    def test_extract_pdf_text_success(self, mock_pdfplumber):
        """Test successful PDF text extraction"""
        # Setup mock
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Sample PDF text content"
        mock_pdfplumber.return_value.__enter__.return_value.pages = [mock_page]

        parser = PDFParser()
        result = parser._extract_pdf_text("test.pdf")

        assert result == "Sample PDF text content\n"
        mock_pdfplumber.assert_called_once_with("test.pdf")

    @patch('pdfplumber.open')
    def test_extract_pdf_text_strips_headers_and_footers(self, mock_pdfplumber):
        """Headers and footers should be removed from each page."""

        header_line = "25. 9. 17. 5:06 Report - SAMPLE / 12345, 7-, 2025, ABCD"
        footer_line = "https://example.com/reportview.jsp?case=123 1/3"

        mock_page1 = MagicMock()
        mock_page1.extract_text.return_value = "\n".join([
            header_line,
            "Main body line 1",
            footer_line,
        ])

        mock_page2 = MagicMock()
        mock_page2.extract_text.return_value = "\n".join([
            header_line,
            "Main body line 2",
            "Main body line 3",
            footer_line.replace("1/3", "2/3"),
        ])

        mock_pdfplumber.return_value.__enter__.return_value.pages = [mock_page1, mock_page2]

        parser = PDFParser()
        result = parser._extract_pdf_text("test.pdf")

        assert result == "Main body line 1\nMain body line 2\nMain body line 3\n"
    
    @patch('pdfplumber.open')
    def test_extract_pdf_text_empty(self, mock_pdfplumber):
        """Test PDF text extraction with empty content"""
        # Setup mock for empty content
        mock_page = mock_pdfplumber.return_value.__enter__.return_value.pages[0]
        mock_page.extract_text.return_value = ""
        mock_pdfplumber.return_value.__enter__.return_value.pages = [mock_page]
        
        parser = PDFParser()
        
        with pytest.raises(ProcessingError, match="No text content found in PDF"):
            parser._extract_pdf_text("test.pdf")
    
    def test_extract_patient_info(self):
        """Test patient information extraction"""
        parser = PDFParser()
        text = """
        Patient Name: John Doe
        DOB: 1990-01-01
        MRN: 12345
        """
        
        result = parser._extract_patient_info(text)
        
        assert result["name"] == "John Doe"
        assert result["dob"] == "1990-01-01" 
        assert result["mrn"] == "12345"
    
    def test_extract_exam_info(self):
        """Test exam information extraction"""
        parser = PDFParser()
        text = """
        Report Date: January 15, 2024
        Exam Type: MRI Brain with contrast
        Location: Test Hospital
        """
        
        result = parser._extract_exam_info(text)
        
        assert result["date"] == "January 15, 2024"
        assert result["type"] == "MRI Brain with contrast"  
        assert result["location"] == "Test Hospital"
    
    

    
    def test_calculate_summary(self):
        """Test summary calculation"""
        parser = PDFParser()
        report = {
            "findings": {
                "head": [
                    {"body_part": "head", "sub_region": "BRAIN", "description": "BRAIN: Normal brain parenchyma"},
                    {"body_part": "head", "sub_region": "VENTRICLES", "description": "VENTRICLES: Small lesion noted"}
                ]
            },
            "impressions": [
                {"text": "No acute findings"}
            ]
        }
        
        result = parser._calculate_summary(report)
        
        assert result["total_findings"] == 2
    
    @patch('services.pdf_parser.PDFParser._extract_pdf_text')
    def test_process_pdf_success(self, mock_extract):
        """Test successful PDF processing"""
        mock_extract.return_value = """
        Patient Name: John Doe
        DOB: 1990-01-01
        MRN: 12345
        Exam Date: 2024-01-15
        FINDINGS: Normal brain parenchyma.
        IMPRESSION: No acute findings.
        """
        
        parser = PDFParser()
        result = parser.process_pdf("test.pdf")
        
        assert "patient" in result
        assert "exam" in result
        assert "findings" in result
        assert "impressions" in result
        assert "summary" in result
        assert "_metadata" in result
        assert result["_metadata"]["source_file"] == "test.pdf"
    
    @patch('services.pdf_parser.PDFParser._extract_pdf_text')
    def test_process_pdf_failure(self, mock_extract):
        """Test PDF processing failure"""
        mock_extract.side_effect = Exception("PDF extraction failed")
        
        parser = PDFParser()
        
        with pytest.raises(ProcessingError, match="Failed to parse PDF"):
            parser.process_pdf("test.pdf")
