from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from services.ner.schemas import EntityType, Entity, NERResult


class NERExtractionRequest(BaseModel):
    """Request for NER entity extraction from text"""
    text: str = Field(..., description="Text to extract entities from")

    include_confidence: bool = Field(default=True, description="Include confidence scores for entities")
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "The brain parenchyma appears normal with no evidence of hemorrhage.",
                "include_confidence": True
            }
        }


class NERExtractionResponse(BaseModel):
    """Response from NER entity extraction"""
    success: bool = Field(..., description="Whether extraction was successful")
    result: Optional[NERResult] = Field(None, description="Extraction results")
    error_message: Optional[str] = Field(None, description="Error message if extraction failed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "result": {
                    "source_text": "The brain parenchyma appears normal with no evidence of hemorrhage.",
                    "entities": [
                        {
                            "text": "brain parenchyma",
                            "type": "BodyPart",
                            "confidence": 0.95,
                            "difficulty": 5
                        },
                        {
                            "text": "hemorrhage",
                            "type": "ImagingFindings",
                            "confidence": 0.88,
                            "difficulty": 7
                        }
                    ],
                    "total_entities": 2,
                    "entities_by_type": {"BodyPart": 1, "ImagingFindings": 1},
                    "processing_time": 1.23,
                    "model_used": "openai/gpt-4"
                },
                "error_message": None
            }
        }


class ReportNERRequest(BaseModel):
    """Request for NER extraction from a report's findings"""
    include_confidence: bool = Field(default=True, description="Include confidence scores for entities")
    use_batch_processing: bool = Field(default=False, description="Use batch processing for better performance")
    
    class Config:
        json_schema_extra = {
            "example": {
                "include_confidence": True,
                "use_batch_processing": False
            }
        }


class ReportNERResponse(BaseModel):
    """Response from report NER extraction"""
    success: bool = Field(..., description="Whether extraction was successful")
    report_id: str = Field(..., description="ID of the processed report")
    extracted_entities: Dict[str, List[NERResult]] = Field(
        default={}, 
        description="Entities grouped by body part"
    )
    total_entities: int = Field(default=0, description="Total number of entities extracted")
    entities_by_type: Dict[EntityType, int] = Field(
        default={}, 
        description="Count of entities by type"
    )
    processing_time: float = Field(default=0.0, description="Total processing time in seconds")
    error_message: Optional[str] = Field(None, description="Error message if extraction failed")
    
    def __init__(self, **data):
        super().__init__(**data)
        if self.success and self.extracted_entities:
            self._calculate_totals()
    
    def _calculate_totals(self):
        """Calculate total entities and counts by type"""
        total = 0
        type_counts = {}
        
        for body_part_results in self.extracted_entities.values():
            for result in body_part_results:
                total += result.total_entities
                for entity_type, count in result.entities_by_type.items():
                    type_counts[entity_type] = type_counts.get(entity_type, 0) + count
        
        self.total_entities = total
        self.entities_by_type = type_counts
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "report_id": "123e4567-e89b-12d3-a456-426614174000",
                "extracted_entities": {
                    "brain": [
                        {
                            "source_text": "The brain parenchyma appears normal.",
                            "entities": [
                                {
                                    "text": "brain parenchyma",
                                    "type": "BodyPart",
                                    "confidence": 0.95,
                                    "difficulty": 5
                                }
                            ],
                            "total_entities": 1,
                            "entities_by_type": {"BodyPart": 1}
                        }
                    ]
                },
                "total_entities": 1,
                "entities_by_type": {"BodyPart": 1},
                "processing_time": 2.45,
                "error_message": None
            }
        }


class BatchNERRequest(BaseModel):
    """Request for batch NER processing of multiple text segments"""
    segments: List[Dict[str, Any]] = Field(..., description="List of text segments to process")
    include_confidence: bool = Field(default=True, description="Include confidence scores")
    
    class Config:
        json_schema_extra = {
            "example": {
                "segments": [
                    {
                        "text": "The brain parenchyma appears normal.",
                        "segment_id": "finding_1",
                        "section_type": "findings"
                    },
                    {
                        "text": "No evidence of acute infarction.",
                        "segment_id": "finding_2", 
                        "section_type": "findings"
                    }
                ],
                "include_confidence": True
            }
        }


class BatchNERResponse(BaseModel):
    """Response from batch NER processing"""
    success: bool = Field(..., description="Whether batch processing was successful")
    results: List[NERResult] = Field(default=[], description="Results for each segment")
    total_entities: int = Field(default=0, description="Total entities across all segments")
    entities_by_type: Dict[EntityType, int] = Field(
        default={}, 
        description="Global count by entity type"
    )
    processing_time: float = Field(default=0.0, description="Total processing time")
    error_message: Optional[str] = Field(None, description="Error message if processing failed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "results": [
                    {
                        "source_text": "The brain parenchyma appears normal.",
                        "entities": [
                            {
                                "text": "brain parenchyma",
                                "type": "BodyPart",
                                "confidence": 0.95,
                                "difficulty": 5
                            }
                        ],
                        "total_entities": 1,
                        "entities_by_type": {"BodyPart": 1}
                    }
                ],
                "total_entities": 1,
                "entities_by_type": {"BodyPart": 1},
                "processing_time": 1.85,
                "error_message": None
            }
        }


class NERStatusResponse(BaseModel):
    """Response for NER service status"""
    configured: bool = Field(..., description="Whether NER service is properly configured")
    llm_available: bool = Field(..., description="Whether LLM service is available")
    supported_entity_types: List[str] = Field(
        default=["ImagingTest", "ImagingFindings", "BodyPart", "Direction", 
                 "Disease_Syndrome_Disorder", "Procedure", "Measurements"],
        description="List of supported entity types"
    )
    service_info: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional service information"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "configured": True,
                "llm_available": True,
                "supported_entity_types": ["ImagingTest", "ImagingFindings", "BodyPart", "Direction", 
                                          "Disease_Syndrome_Disorder", "Procedure", "Measurements"],
                "service_info": {
                    "version": "1.0",
                    "model_used": "openai/gpt-4"
                }
            }
        }