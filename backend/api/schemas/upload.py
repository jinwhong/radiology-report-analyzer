from typing import List, Optional

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    success: bool
    message: str
    report_id: str = Field(..., description="Unique identifier for the uploaded report")
    filename: str = Field(..., description="Original filename of the uploaded file")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "PDF processed successfully",
                "report_id": "123e4567-e89b-12d3-a456-426614174000",
                "filename": "radiology_report.pdf"
            }
        }


class ReprocessResponse(BaseModel):
    success: bool
    message: str
    report_id: str
    processing_time: float = Field(..., description="Processing time in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Report reprocessed successfully",
                "report_id": "123e4567-e89b-12d3-a456-426614174000",
                "processing_time": 2.5
            }
        }


class DeleteResponse(BaseModel):
    success: bool
    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Report deleted successfully"
            }
        }


class BatchUploadItem(BaseModel):
    filename: str = Field(..., description="Original filename that was uploaded")
    success: bool = Field(..., description="Whether the file was processed successfully")
    report_id: Optional[str] = Field(
        None, description="Report identifier when processing succeeded"
    )
    message: str = Field(..., description="Human-friendly status message")
    error: Optional[str] = Field(
        None, description="Detailed error when processing failed"
    )


class BatchUploadResponse(BaseModel):
    batch_id: str = Field(..., description="Identifier for this batch request")
    success: bool = Field(..., description="True when all files were processed successfully")
    message: str = Field(..., description="Summary message for the batch upload")
    total_files: int = Field(..., description="Total number of files received in the batch")
    success_count: int = Field(..., description="Number of files processed successfully")
    failure_count: int = Field(..., description="Number of files that failed processing")
    results: List[BatchUploadItem] = Field(
        ..., description="Per-file processing results"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "batch_id": "df9d6e9a-1234-4fe3-85df-abcdef123456",
                "success": True,
                "message": "Processed 2 of 2 files successfully",
                "total_files": 2,
                "success_count": 2,
                "failure_count": 0,
                "results": [
                    {
                        "filename": "report_a.pdf",
                        "success": True,
                        "report_id": "123e4567-e89b-12d3-a456-426614174000",
                        "message": "PDF processed successfully",
                        "error": None
                    },
                    {
                        "filename": "report_b.pdf",
                        "success": True,
                        "report_id": "223e4567-e89b-12d3-a456-426614174000",
                        "message": "PDF processed successfully",
                        "error": None
                    }
                ]
            }
        }
