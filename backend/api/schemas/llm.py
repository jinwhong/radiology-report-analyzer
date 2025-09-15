from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class TranslatedFinding(BaseModel):
    original_description: str
    patient_friendly_description: str
    key_points: List[str]
    sub_region: Optional[str] = None
    severity_explanation: Optional[str] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    provider_used: Optional[str] = None


class TranslationRequest(BaseModel):
    """Request model for translation with optional difficulty threshold"""
    difficulty_threshold: Optional[int] = Field(
        None, 
        ge=1, 
        le=10, 
        description="Minimum difficulty level for entity translation (1-10 scale). If not specified, uses system default."
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "difficulty_threshold": 6
            }
        }


class TranslationResponse(BaseModel):
    success: bool
    translated_findings: Dict[str, List[TranslatedFinding]]
    provider_used: str
    from_cache: bool = False
    error_message: Optional[str] = None
    translation_metadata: Dict[str, Any] = Field(default_factory=dict)
    entity_translations: Dict[str, str] = Field(default_factory=dict)  # entity_text -> translation mapping
    difficulty_threshold_used: Optional[int] = Field(None, description="Difficulty threshold used for this translation")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "translated_findings": {
                    "brain": [{
                        "original_description": "No acute intracranial abnormality",
                        "patient_friendly_description": "Your brain scan looks normal",
                        "key_points": ["No signs of stroke", "No tumors found"],
                        "severity_explanation": None,
                        "confidence": 0.95,
                        "provider_used": "openai"
                    }]
                },
                "provider_used": "openai",
                "from_cache": False,
                "error_message": None,
                "entity_translations": {
                    "intracranial abnormality": "problem inside the skull",
                    "acute": "sudden or recent"
                },
                "difficulty_threshold_used": 6
            }
        }


class EnhancedImpression(BaseModel):
    original_text: str
    enhanced_text: str
    requires_follow_up: bool
    urgency_level: str = Field(..., pattern="^(low|medium|high|critical)$")
    follow_up_timeframe: Optional[str] = None
    follow_up_type: Optional[str] = None
    key_findings: List[str]
    recommendations: List[str]


class ImpressionAnalysisResponse(BaseModel):
    success: bool
    enhanced_impressions: List[EnhancedImpression]
    analysis_summary: Dict[str, Any]
    provider_used: str
    from_cache: bool = False
    error_message: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "enhanced_impressions": [{
                    "original_text": "Small pulmonary nodule",
                    "enhanced_text": "A small spot was found in your lung",
                    "requires_follow_up": True,
                    "urgency_level": "medium",
                    "follow_up_timeframe": "3-6 months",
                    "follow_up_type": "CT scan",
                    "key_findings": ["4mm nodule in right upper lobe"],
                    "recommendations": ["Follow-up CT in 3-6 months"]
                }],
                "analysis_summary": {
                    "total_impressions": 1,
                    "follow_up_required": 1,
                    "critical_findings": 0
                },
                "provider_used": "openai",
                "from_cache": False
            }
        }


class EnhancementResponse(BaseModel):
    success: bool
    report_id: str
    enhanced_report: Dict[str, Any]
    enhancement_summary: Dict[str, Any]
    llm_provider_used: str
    from_cache: bool = False
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "report_id": "123e4567-e89b-12d3-a456-426614174000",
                "enhanced_report": {},
                "enhancement_summary": {
                    "translation_added": True,
                    "impression_analysis_added": True,
                    "critical_findings": 0
                },
                "llm_provider_used": "openai",
                "from_cache": False
            }
        }


class LLMStatusResponse(BaseModel):
    configured: bool
    available_providers: List[str]
    service_status: Dict[str, bool]
    
    class Config:
        json_schema_extra = {
            "example": {
                "configured": True,
                "available_providers": ["openai", "anthropic"],
                "service_status": {
                    "openai": True,
                    "anthropic": False
                }
            }
        }


class TranslationPromptResponse(BaseModel):
    prompt_version: str
    single_prompt: str
    batch_prompt: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "prompt_version": "1.0",
                "single_prompt": "Translate this medical finding...",
                "batch_prompt": "Translate these medical findings..."
            }
        }


class TranslationStatusResponse(BaseModel):
    has_translation: bool
    translated_findings: Optional[Dict[str, List[TranslatedFinding]]] = None
    translation_timestamp: Optional[datetime] = None
    provider_used: Optional[str] = None
    
    class Config:
        json_encode = {
            datetime: lambda v: v.isoformat() if v else None
        }


class UpdateTranslationsRequest(BaseModel):
    """Request model for updating entity translations"""
    entity_translations: Dict[str, str] = Field(
        ..., 
        description="Dictionary mapping entity text to patient-friendly translation"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "entity_translations": {
                    "hepatic cyst": "fluid-filled sac in the liver",
                    "T2 hyperintense": "bright spot on T2 scan",
                    "periventricular white matter": "white matter tissue near brain fluid spaces"
                }
            }
        }


class UpdateTranslationsResponse(BaseModel):
    """Response model for translation updates"""
    success: bool
    entities_updated: int
    entities_created: int
    total_processed: int
    errors: List[str] = Field(default_factory=list)
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "entities_updated": 2,
                "entities_created": 1,
                "total_processed": 3,
                "errors": []
            }
        }