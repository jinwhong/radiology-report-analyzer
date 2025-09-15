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