from typing import Optional
from pydantic import BaseModel, Field


class PDFExportRequest(BaseModel):
    """Request model for PDF export with optional customization options"""
    include_original_findings: bool = Field(
        default=False,
        description="Whether to include original medical findings alongside translations"
    )
    include_technical_details: bool = Field(
        default=False,
        description="Whether to include technical medical details"
    )
    anonymize_patient_info: bool = Field(
        default=False,
        description="Whether to anonymize patient and hospital information"
    )
    language: Optional[str] = Field(
        default="en",
        description="Language for the PDF content (currently supports 'en')"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "include_original_findings": False,
                "include_technical_details": False,
                "anonymize_patient_info": False,
                "language": "en"
            }
        }


class PDFExportResponse(BaseModel):
    """Response model for PDF export"""
    success: bool = Field(..., description="Whether PDF generation was successful")
    filename: str = Field(..., description="Generated PDF filename")
    size_bytes: int = Field(..., description="PDF file size in bytes")
    report_id: str = Field(..., description="ID of the source report")
    generation_timestamp: str = Field(..., description="When the PDF was generated")
    has_translations: bool = Field(..., description="Whether translations were included")
    has_enhanced_impressions: bool = Field(..., description="Whether enhanced impressions were included")
    error_message: Optional[str] = Field(None, description="Error message if generation failed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "filename": "patient_report_john_doe_2024_01_15.pdf",
                "size_bytes": 245760,
                "report_id": "123e4567-e89b-12d3-a456-426614174000",
                "generation_timestamp": "2024-01-15T14:30:00Z",
                "has_translations": True,
                "has_enhanced_impressions": True,
                "error_message": None
            }
        }