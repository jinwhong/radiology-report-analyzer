from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class EntityType(str, Enum):
    """Medical entity types for radiology reports"""
    IMAGING_TEST = "ImagingTest"
    IMAGING_FINDINGS = "ImagingFindings"
    BODY_PART = "BodyPart"
    DIRECTION = "Direction"
    DISEASE_SYNDROME_DISORDER = "Disease_Syndrome_Disorder"
    PROCEDURE = "Procedure"
    MEASUREMENTS = "Measurements"


class Entity(BaseModel):
    """Extracted medical entity"""
    text: str = Field(..., description="The extracted entity text")
    type: EntityType = Field(..., description="The type of entity")
    confidence: float = Field(..., description="Confidence score (0-1)")
    difficulty: int = Field(..., description="Difficulty score for patient-friendly translation (1-10)", ge=1, le=10)
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "brain parenchyma",
                "type": "BodyPart",
                "confidence": 0.95,
                "difficulty": 5
            }
        }


class NERResult(BaseModel):
    """Result of NER processing on a text segment"""
    source_text: str = Field(..., description="Original text that was processed")
    entities: List[Entity] = Field(default=[], description="List of extracted entities")
    total_entities: int = Field(default=0, description="Total number of entities found")
    entities_by_type: Dict[EntityType, int] = Field(default={}, description="Count of entities by type")
    processing_time: Optional[float] = Field(None, description="Processing time in seconds")
    model_used: Optional[str] = Field(None, description="LLM model used for extraction")
    
    def __init__(self, **data):
        super().__init__(**data)
        if not self.total_entities:
            self.total_entities = len(self.entities)
        if not self.entities_by_type:
            self.entities_by_type = self._count_entities_by_type()
    
    def _count_entities_by_type(self) -> Dict[EntityType, int]:
        """Count entities grouped by type"""
        counts = {}
        for entity in self.entities:
            counts[entity.type] = counts.get(entity.type, 0) + 1
        return counts
    
    class Config:
        json_schema_extra = {
            "example": {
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
                        "confidence": 0.92,
                        "difficulty": 7
                    }
                ],
                "total_entities": 2,
                "entities_by_type": {"BodyPart": 1, "ImagingFindings": 1}
            }
        }


class TextSegment(BaseModel):
    """Text segment for NER processing"""
    text: str = Field(..., description="Text to process")
    segment_id: Optional[str] = Field(None, description="Identifier for this text segment")
    section_type: Optional[str] = Field(None, description="Type of report section (findings, impressions)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "The brain parenchyma appears normal with no evidence of hemorrhage.",
                "segment_id": "finding_1",
                "section_type": "findings"
            }
        }


class BatchNERRequest(BaseModel):
    """Request for batch NER processing"""
    segments: List[TextSegment] = Field(..., description="List of text segments to process")
    include_confidence: bool = Field(default=True, description="Whether to include confidence scores")
    include_context: bool = Field(default=False, description="Whether to include surrounding context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "segments": [
                    {
                        "text": "The brain parenchyma appears normal.",
                        "segment_id": "finding_1",
                        "section_type": "findings"
                    }
                ],
                "include_confidence": True,
                "include_context": False
            }
        }


class BatchNERResponse(BaseModel):
    """Response from batch NER processing"""
    results: List[NERResult] = Field(..., description="NER results for each text segment")
    total_entities: int = Field(default=0, description="Total entities across all segments")
    entities_by_type: Dict[EntityType, int] = Field(default={}, description="Global count by entity type")
    processing_time: Optional[float] = Field(None, description="Total processing time in seconds")
    
    def __init__(self, **data):
        super().__init__(**data)
        if not self.total_entities or not self.entities_by_type:
            self._calculate_totals()
    
    def _calculate_totals(self):
        """Calculate total entities and counts by type across all results"""
        total = 0
        type_counts = {}
        
        for result in self.results:
            total += result.total_entities
            for entity_type, count in result.entities_by_type.items():
                type_counts[entity_type] = type_counts.get(entity_type, 0) + count
        
        self.total_entities = total
        self.entities_by_type = type_counts