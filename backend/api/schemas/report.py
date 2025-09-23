from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, validator


class PatientInfo(BaseModel):
    name: Optional[str] = None
    dob: Optional[str] = None
    mrn: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "dob": "1970-01-01",
                "mrn": "123456"
            }
        }


class ExamInfo(BaseModel):
    date: Optional[str] = None
    type: Optional[str] = None
    location: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "date": "2024-01-15",
                "type": "MRI Brain",
                "location": "Main Hospital"
            }
        }


class ClinicalInfo(BaseModel):
    reason: Optional[str] = None
    history: Optional[str] = None


class Finding(BaseModel):
    body_part: str
    sub_region: Optional[str] = None
    description: str


class ImpressionItem(BaseModel):
    text: str


class Summary(BaseModel):
    total_findings: int = Field(default=0, ge=0)


class Metadata(BaseModel):
    report_id: str = Field(..., description="Unique identifier for the report")
    upload_timestamp: datetime
    original_filename: str
    source_file: Optional[str] = None
    processing_version: str = "1.0"
    
    class Config:
        json_encode = {
            datetime: lambda v: v.isoformat()
        }


class RadiologyReport(BaseModel):
    patient: PatientInfo
    exam: ExamInfo
    clinical_info: ClinicalInfo
    findings: Dict[str, List[Finding]]
    impressions: List[ImpressionItem]
    summary: Summary
    metadata: Metadata
    extracted_entities: Optional[Dict[str, List[Any]]] = Field(None, description="Extracted medical entities grouped by body part")
    
    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "patient": {"name": "John Doe", "dob": "1970-01-01", "mrn": "123456"},
                "exam": {"date": "2024-01-15", "type": "MRI Brain", "location": "Main Hospital"},
                "clinical_info": {"reason": "Headaches", "history": "Previous normal CT"},
                "findings": {
                    "head": [{"body_part": "head", "sub_region": "BRAIN", "description": "BRAIN: Normal brain parenchyma"}]
                },
                "impressions": [{"text": "No acute findings"}],
                "summary": {"total_findings": 1},
                "metadata": {
                    "report_id": "123e4567-e89b-12d3-a456-426614174000",
                    "upload_timestamp": "2024-01-15T10:30:00",
                    "original_filename": "report.pdf"
                }
            }
        }


class ReportListItem(BaseModel):
    id: str
    filename: str
    patient_name: Optional[str] = None
    patient_dob: Optional[str] = None
    patient_gender: Optional[str] = None
    exam_date: Optional[str] = None
    upload_timestamp: datetime
    total_findings: int = 0
    has_translation: bool = False
    has_analysis: bool = False
    has_entities: bool = False
    
    class Config:
        json_encode = {
            datetime: lambda v: v.isoformat()
        }

class ReportMetadataResponse(ReportListItem):
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_encode = {
            datetime: lambda v: v.isoformat()
        }
