import re
from pathlib import Path
from typing import Any, Dict, List, Optional
import pdfplumber

from core.exceptions import ProcessingError


class PDFParser:
    """Service for parsing radiology report PDFs"""
    
    HEADER_LOOKAHEAD_LINES = 3
    FOOTER_PAGE_PATTERN = re.compile(r"\b\d+\s*/\s*\d+\b")
    FOOTER_URL_PATTERN = re.compile(r"https?://", re.IGNORECASE)

    def __init__(self):
        pass
    
    def process_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """Process a PDF file and extract structured data"""
        
        try:
            # Extract text from PDF
            text = self._extract_pdf_text(pdf_path)
            
            # Parse the text into structured data
            report = self._parse_report(text)
            
            # Add source file info
            report["_metadata"] = {
                "source_file": Path(pdf_path).name
            }
            
            return report
            
        except Exception as e:
            raise ProcessingError(f"Failed to parse PDF: {str(e)}")
    
    def _extract_pdf_text(self, pdf_path: str) -> str:
        """Extract text from PDF using pdfplumber"""
        
        text = ""
        try:
            cleaned_pages: List[str] = []
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        cleaned = self._clean_page_text(page_text)
                        if cleaned:
                            cleaned_pages.append(cleaned)
            text = "\n".join(cleaned_pages)
            if text:
                text += "\n"
        except Exception as e:
            raise ProcessingError(f"Failed to extract text from PDF: {str(e)}")
        
        if not text.strip():
            raise ProcessingError("No text content found in PDF")
        
        return text

    def _clean_page_text(self, page_text: str) -> str:
        """Remove repeated headers/footers and trim redundant whitespace."""

        cleaned_lines: List[str] = []
        lines = page_text.splitlines()

        for idx, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue

            if self._looks_like_header(stripped, idx):
                continue

            if self._looks_like_footer(stripped):
                continue

            cleaned_lines.append(stripped)

        return "\n".join(cleaned_lines)

    def _looks_like_header(self, line: str, index: int) -> bool:
        """Detect per-page headers that duplicate the report title."""

        if index >= self.HEADER_LOOKAHEAD_LINES:
            return False

        lower_line = line.lower()

        if "report -" in lower_line and "/" in line:
            return True

        return False

    def _looks_like_footer(self, line: str) -> bool:
        """Detect footer lines such as viewer URLs and page markers."""

        lower_line = line.lower()

        if "reportview.jsp" in lower_line:
            return True

        if self.FOOTER_URL_PATTERN.search(lower_line) and self.FOOTER_PAGE_PATTERN.search(line):
            return True

        return False
    
    def _parse_report(self, text: str) -> Dict[str, Any]:
        """Parse radiology report text into structured JSON"""
        
        report = {
            "patient": self._extract_patient_info(text),
            "exam": self._extract_exam_info(text),
            "clinical_info": self._extract_clinical_info(text),
            "findings": self._extract_findings(text),
            "impressions": self._extract_impressions(text),
            "summary": {}
        }
        
        # Calculate summary statistics
        report["summary"] = self._calculate_summary(report)
        
        return report
    
    def _extract_patient_info(self, text: str) -> Dict[str, Optional[str]]:
        """Extract patient information"""
        
        patient_info = {
            "name": None,
            "dob": None,
            "gender": None,
            "mrn": None
        }
        
        # Extract patient name - handle formats like "Name: JENNIFER BRINKLEY ID: 9042930"
        name_patterns = [
            r"Name:\s*([A-Z\s]+?)(?:\s+ID:|\s+Order#|$)",
            r"Patient Name:?\s*([^\n]+)",
            r"PATIENT:?\s*([^\n]+)"
        ]
        for pattern in name_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                patient_info["name"] = match.group(1).strip()
                break
        
        # Extract DOB - handle various formats
        dob_patterns = [
            r"DoB:\s*([A-Za-z]+\s+\d+,\s+\d+)",
            r"DOB:?\s*([A-Za-z]+\s+\d+,\s+\d+)",
            r"DOB:?\s*([\d/\-]+)",
            r"Date of Birth:?\s*([\d/\-\w\s,]+)",
            r"Birth Date:?\s*([\d/\-\w\s,]+)"
        ]
        for pattern in dob_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                patient_info["dob"] = match.group(1).strip()
                break
        
        # Extract Gender - handle various formats
        gender_patterns = [
            r"Sex:\s*(Male|Female|M|F)",
            r"Gender:\s*(Male|Female|M|F)",
        ]
        for pattern in gender_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                patient_info["gender"] = match.group(1).strip()
                break
        
        # Extract MRN/ID - handle various formats
        mrn_patterns = [
            r"ID:\s*(\d+)",
            r"MRN:?\s*([\d\w]+)",
            r"Medical Record Number:?\s*([\d\w]+)",
            r"Patient ID:?\s*([\d\w]+)"
        ]
        for pattern in mrn_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                patient_info["mrn"] = match.group(1).strip()
                break
        
        return patient_info
    
    def _extract_exam_info(self, text: str) -> Dict[str, Optional[str]]:
        """Extract exam information"""
        
        exam_info = {
            "date": None,
            "type": None,
            "location": None
        }
        
        # Extract exam date - handle various formats
        date_patterns = [
            r"Completed:\s*([A-Za-z]+\s+\d+,\s+\d+)",
            r"Report Date:\s*([A-Za-z]+\s+\d+,\s+\d+)",
            r"Exam Date:?\s*([\d/\-A-Za-z\s,]+)",
            r"Date of Exam:?\s*([\d/\-A-Za-z\s,]+)",
            r"Study Date:?\s*([\d/\-A-Za-z\s,]+)"
        ]
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                exam_info["date"] = match.group(1).strip()
                break
        
        # Extract exam type from TECHNIQUE section
        technique_match = re.search(
            r"TECHNIQUE:\s*([^\n]+(?:\n(?!COMPARISON|HEAD|FINDINGS)[^\n]+)*)",
            text,
            re.IGNORECASE
        )
        if technique_match:
            exam_info["type"] = technique_match.group(1).strip()
        else:
            # Fallback patterns
            type_patterns = [
                r"Exam Type:?\s*([^\n]+)",
                r"Procedure:?\s*([^\n]+)",
                r"Study:?\s*([^\n]+)",
                r"EXAMINATION:?\s*([^\n]+)"
            ]
            for pattern in type_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    exam_info["type"] = match.group(1).strip()
                    break
        
        # Extract location/facility
        location_patterns = [
            r"Referred by:\s*([^\n]+)",
            r"Location:?\s*([^\n]+)",
            r"Facility:?\s*([^\n]+)",
            r"Department:?\s*([^\n]+)"
        ]
        for pattern in location_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                exam_info["location"] = match.group(1).strip()
                break
        
        return exam_info
    
    def _extract_clinical_info(self, text: str) -> Dict[str, Optional[str]]:
        """Extract clinical information"""
        
        clinical_info = {
            "reason": None,
            "history": None
        }
        
        # Extract reason/history - handle HISTORY section
        history_match = re.search(
            r"HISTORY:\s*([^\n]+(?:\n(?!TECHNIQUE|COMPARISON|FINDINGS)[^\n]+)*)",
            text,
            re.IGNORECASE
        )
        if history_match:
            history_text = history_match.group(1).strip()
            clinical_info["history"] = history_text
            clinical_info["reason"] = history_text  # Often same in radiology reports
        
        # Additional patterns for clinical indication
        if not clinical_info["reason"]:
            reason_patterns = [
                r"Clinical Indication:?\s*([^\n]+)",
                r"Reason for Exam:?\s*([^\n]+)",
                r"Indication:?\s*([^\n]+)",
                r"Description:\s*([^\n]+)"
            ]
            for pattern in reason_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    clinical_info["reason"] = match.group(1).strip()
                    break
        
        return clinical_info
    
    def _extract_findings(self, text: str) -> Dict[str, List[Dict[str, Any]]]:
        """Extract findings organized by body part"""
        
        findings = {}
        
        # Extract structured findings sections
        finding_sections = {
            "head": r"HEAD FINDINGS:(.*?)(?=SOFT TISSUE|ABDOMEN|PELVIS|IMPRESSION|$)",
            "neck": r"SOFT TISSUE NECK FINDINGS:(.*?)(?=ABDOMEN|PELVIS|IMPRESSION|$)",
            "abdomen": r"ABDOMEN FINDINGS:?(.*?)(?=PELVIS|IMPRESSION|$)",
            "pelvis": r"PELVIS FINDINGS:?(.*?)(?=IMPRESSION|$)"
        }
        
        for section_name, pattern in finding_sections.items():
            section_match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if section_match:
                section_text = section_match.group(1).strip()
                section_findings = self._parse_findings_section(section_text, section_name)
                if section_findings:
                    findings[section_name] = section_findings
        
        # Fallback: look for general FINDINGS section if structured sections not found
        if not findings:
            findings_match = re.search(
                r"FINDINGS?:?\s*\n(.*?)(?=IMPRESSION|CONCLUSION|$)",
                text,
                re.IGNORECASE | re.DOTALL
            )
            
            if findings_match:
                findings_text = findings_match.group(1)
                findings["general"] = self._extract_general_findings(findings_text)
        
        return findings
    
    def _parse_findings_section(self, section_text: str, section_name: str) -> List[Dict[str, Any]]:
        """Parse a findings section into individual findings"""
        
        findings = []
        
        # Split by organ/structure labels (ALL CAPS followed by colon)
        structure_pattern = r"([A-Z\s/]+):\s*([^\n]+(?:\n(?![A-Z\s/]+:)[^\n]+)*)"
        matches = re.findall(structure_pattern, section_text)
        
        for structure, description in matches:
            structure = structure.strip()
            description = description.strip()
            
            if description and len(description) > 5:  # Filter out very short descriptions
                finding = {
                    "body_part": section_name,
                    "sub_region": structure,
                    "description": f"{structure}: {description}"
                }
                findings.append(finding)
        
        return findings
    

    
    def _extract_general_findings(self, text: str) -> List[Dict[str, Any]]:
        """Extract general findings when no specific body parts are identified"""
        
        findings = []
        
        # Split by sentences
        sentences = re.split(r'[.!?]+', text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(sentence) > 10:  # Filter out very short sentences
                finding = {
                    "body_part": "general",
                    "description": sentence
                }
                findings.append(finding)
        
        return findings
    
    
    def _extract_impressions(self, text: str) -> List[Dict[str, Any]]:
        """Extract impressions/conclusions"""
        
        impressions = []
        
        # Find impressions section - stop at signature or end
        impression_match = re.search(
            r"IMPRESSION:?\s*\n(.*?)(?=Electronically signed|https://|$)",
            text,
            re.IGNORECASE | re.DOTALL
        )
        
        if impression_match:
            impression_text = impression_match.group(1).strip()
            
            # Split by numbered items (1. 2. etc.)
            items = re.split(r'\n\s*(\d+)\.\s*', impression_text)
            
            # Process numbered items
            for i in range(1, len(items), 2):  # Skip first empty item, then take every other
                if i + 1 < len(items):
                    item_text = items[i + 1].strip()
                    if item_text:
                        # Clean up extra whitespace and line breaks
                        item_text = re.sub(r'\s+', ' ', item_text)
                        
                        impression = {
                            "text": item_text
                        }
                        impressions.append(impression)
            
            # If no numbered items found, try splitting by line breaks
            if not impressions:
                lines = impression_text.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and len(line) > 10:  # Filter out very short lines
                        impression = {
                            "text": line
                        }
                        impressions.append(impression)
        
        return impressions
    

    
    def _calculate_summary(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate summary statistics"""
        
        total_findings = 0
        
        # Count findings
        for body_part, findings_list in report["findings"].items():
            total_findings += len(findings_list)
        
        return {
            "total_findings": total_findings
        }
    
