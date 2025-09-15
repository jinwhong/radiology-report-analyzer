import pytest
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, List, Any

from services.llm.translation_context import (
    TranslationContextBuilder,
    TranslationContext
)
from services.ner.schemas import ExtractedEntity, NERResult


@pytest.fixture
def mock_ner_service():
    """Create mock NER service"""
    ner_service = Mock()
    
    # Mock entity extraction
    mock_entities = [
        ExtractedEntity(text="brain parenchyma", type="ANATOMY", start=0, end=15),
        ExtractedEntity(text="hyperintense", type="FINDING", start=20, end=32),
        ExtractedEntity(text="T2 sequence", type="MEASUREMENT", start=40, end=51),
        ExtractedEntity(text="lesion", type="CONDITION", start=55, end=61)
    ]
    
    ner_result = NERResult(entities=mock_entities, processing_time=0.1)
    ner_service.extract_entities = AsyncMock(return_value=ner_result)
    
    return ner_service


@pytest.fixture
def mock_database_service():
    """Create mock database service"""
    with patch('services.llm.translation_context.DatabaseService') as mock_db:
        # Mock bulk translations lookup
        mock_db.get_translations_bulk = AsyncMock(return_value={
            "brain parenchyma": "brain tissue",
            "hyperintense": "bright on scan",
            "lesion": "abnormal area"
        })
        
        # Mock translation examples
        mock_db.get_translation_examples = AsyncMock(return_value=[
            {
                "entity_text": "ventricle", 
                "entity_type": "ANATOMY", 
                "translation": "brain fluid space"
            },
            {
                "entity_text": "ischemia", 
                "entity_type": "FINDING", 
                "translation": "reduced blood supply"
            },
            {
                "entity_text": "stenosis", 
                "entity_type": "CONDITION", 
                "translation": "narrowing"
            }
        ])
        
        yield mock_db


@pytest.fixture
def sample_findings():
    """Sample findings for testing"""
    return {
        "brain": [
            {"description": "Normal brain parenchyma on T1 and T2 sequences"},
            {"description": "Small hyperintense lesion in white matter"}
        ],
        "spine": [
            {"description": "Mild degenerative changes at L4-L5"}
        ]
    }


@pytest.fixture
def sample_entities():
    """Sample entities for testing"""
    return [
        {"text": "brain parenchyma", "type": "ANATOMY"},
        {"text": "hyperintense", "type": "FINDING"},
        {"text": "T2 sequence", "type": "MEASUREMENT"},
        {"text": "lesion", "type": "CONDITION"}
    ]


class TestTranslationContext:
    """Test cases for TranslationContext dataclass"""
    
    def test_translation_context_creation(self):
        """Test TranslationContext creation"""
        context = TranslationContext(
            existing_translations={"term1": "translation1"},
            examples=[{"entity_text": "example", "translation": "example_trans"}],
            entity_types_present={"ANATOMY", "FINDING"},
            cache_hit_rate=0.75
        )
        
        assert context.existing_translations == {"term1": "translation1"}
        assert len(context.examples) == 1
        assert context.entity_types_present == {"ANATOMY", "FINDING"}
        assert context.cache_hit_rate == 0.75


class TestTranslationContextBuilder:
    """Test cases for TranslationContextBuilder"""
    
    def test_context_builder_initialization(self, mock_ner_service):
        """Test context builder initialization"""
        with patch('services.llm.translation_context.NERService', return_value=mock_ner_service):
            builder = TranslationContextBuilder()
            assert builder.ner_service is not None
    
    @patch('services.llm.translation_context.NERService')
    async def test_build_context_success(self, mock_ner_class, mock_ner_service, mock_database_service, sample_findings):
        """Test successful context building"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        # Mock entity extraction from findings
        with patch.object(builder, '_extract_entities_from_findings') as mock_extract:
            mock_extract.return_value = [
                {"text": "brain parenchyma", "type": "ANATOMY"},
                {"text": "hyperintense", "type": "FINDING"},
                {"text": "lesion", "type": "CONDITION"}
            ]
            
            context = await builder.build_context(sample_findings)
            
            assert isinstance(context, TranslationContext)
            assert "brain parenchyma" in context.existing_translations
            assert "hyperintense" in context.existing_translations
            assert "lesion" in context.existing_translations
            assert context.entity_types_present == {"ANATOMY", "FINDING", "CONDITION"}
            assert context.cache_hit_rate == 1.0  # All entities found in mock
            assert len(context.examples) > 0
    
    @patch('services.llm.translation_context.NERService')
    async def test_build_context_no_entities(self, mock_ner_class, mock_ner_service, mock_database_service, sample_findings):
        """Test context building with no entities extracted"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        # Mock no entities extracted
        with patch.object(builder, '_extract_entities_from_findings') as mock_extract:
            mock_extract.return_value = []
            
            context = await builder.build_context(sample_findings)
            
            assert isinstance(context, TranslationContext)
            assert context.existing_translations == {}
            assert context.examples == []
            assert context.entity_types_present == set()
            assert context.cache_hit_rate == 0.0
    
    @patch('services.llm.translation_context.NERService')
    async def test_extract_entities_from_findings(self, mock_ner_class, mock_ner_service, sample_findings):
        """Test entity extraction from findings"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        entities = await builder._extract_entities_from_findings(sample_findings)
        
        # Should extract unique entities
        assert len(entities) == 4  # Unique entities from mock
        assert {"text": "brain parenchyma", "type": "ANATOMY"} in entities
        assert {"text": "hyperintense", "type": "FINDING"} in entities
        assert {"text": "T2 sequence", "type": "MEASUREMENT"} in entities
        assert {"text": "lesion", "type": "CONDITION"} in entities
    
    @patch('services.llm.translation_context.NERService')
    async def test_extract_entities_with_duplicates(self, mock_ner_class, mock_ner_service):
        """Test entity extraction removes duplicates"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        findings_with_duplicates = {
            "brain": [
                {"description": "Brain parenchyma shows hyperintense signal"},
                {"description": "Brain parenchyma appears normal"}  # Duplicate entity
            ]
        }
        
        entities = await builder._extract_entities_from_findings(findings_with_duplicates)
        
        # Should have unique entities only
        brain_parenchyma_count = sum(1 for e in entities if e["text"] == "brain parenchyma")
        assert brain_parenchyma_count == 1
    
    @patch('services.llm.translation_context.NERService')
    async def test_extract_entities_failure_handling(self, mock_ner_class, mock_ner_service, sample_findings):
        """Test handling of NER service failures"""
        mock_ner_class.return_value = mock_ner_service
        mock_ner_service.extract_entities.side_effect = Exception("NER failed")
        
        builder = TranslationContextBuilder()
        
        entities = await builder._extract_entities_from_findings(sample_findings)
        
        # Should return empty list on failure
        assert entities == []
    
    @patch('services.llm.translation_context.NERService')
    async def test_get_contextual_examples(self, mock_ner_class, mock_ner_service, mock_database_service):
        """Test getting contextual examples"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        entity_types = {"ANATOMY", "FINDING"}
        examples = await builder._get_contextual_examples(entity_types)
        
        assert len(examples) > 0
        # Should have called get_translation_examples for each type
        assert mock_database_service.get_translation_examples.call_count >= 2
    
    @patch('services.llm.translation_context.NERService')
    async def test_get_contextual_examples_with_fallback(self, mock_ner_class, mock_ner_service, mock_database_service):
        """Test getting examples with fallback to common types"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        # Mock limited examples for specific types
        def mock_get_examples(entity_type, limit):
            if entity_type in ["RARE_TYPE"]:
                return []
            return [{"entity_text": f"example_{entity_type}", "translation": f"trans_{entity_type}"}]
        
        mock_database_service.get_translation_examples.side_effect = mock_get_examples
        
        entity_types = {"RARE_TYPE"}  # Type with no examples
        examples = await builder._get_contextual_examples(entity_types)
        
        # Should fall back to common types
        assert len(examples) > 0
    
    def test_format_context_for_prompt_with_translations_and_examples(self):
        """Test formatting context with both translations and examples"""
        builder = TranslationContextBuilder()
        
        context = TranslationContext(
            existing_translations={
                "brain parenchyma": "brain tissue",
                "hyperintense": "bright on scan"
            },
            examples=[
                {"entity_text": "ventricle", "entity_type": "ANATOMY", "translation": "brain fluid space"},
                {"entity_text": "ischemia", "entity_type": "FINDING", "translation": "reduced blood supply"}
            ],
            entity_types_present={"ANATOMY", "FINDING"},
            cache_hit_rate=0.5
        )
        
        formatted = builder.format_context_for_prompt(context)
        
        assert "EXISTING TRANSLATIONS FOR TERMS IN THIS TEXT:" in formatted
        assert "brain parenchyma → brain tissue" in formatted
        assert "hyperintense → bright on scan" in formatted
        assert "EXAMPLE TRANSLATIONS FOR CONSISTENCY:" in formatted
        assert "ventricle → brain fluid space (ANATOMY)" in formatted
        assert "ischemia → reduced blood supply (FINDING)" in formatted
    
    def test_format_context_for_prompt_empty(self):
        """Test formatting empty context"""
        builder = TranslationContextBuilder()
        
        context = TranslationContext(
            existing_translations={},
            examples=[],
            entity_types_present=set(),
            cache_hit_rate=0.0
        )
        
        formatted = builder.format_context_for_prompt(context)
        
        assert formatted == ""
    
    def test_format_context_for_prompt_only_translations(self):
        """Test formatting context with only existing translations"""
        builder = TranslationContextBuilder()
        
        context = TranslationContext(
            existing_translations={"term1": "translation1"},
            examples=[],
            entity_types_present={"ANATOMY"},
            cache_hit_rate=1.0
        )
        
        formatted = builder.format_context_for_prompt(context)
        
        assert "EXISTING TRANSLATIONS FOR TERMS IN THIS TEXT:" in formatted
        assert "term1 → translation1" in formatted
        assert "EXAMPLE TRANSLATIONS FOR CONSISTENCY:" not in formatted
    
    def test_format_context_for_prompt_only_examples(self):
        """Test formatting context with only examples"""
        builder = TranslationContextBuilder()
        
        context = TranslationContext(
            existing_translations={},
            examples=[{"entity_text": "example", "entity_type": "ANATOMY", "translation": "example_trans"}],
            entity_types_present={"ANATOMY"},
            cache_hit_rate=0.0
        )
        
        formatted = builder.format_context_for_prompt(context)
        
        assert "EXISTING TRANSLATIONS FOR TERMS IN THIS TEXT:" not in formatted
        assert "EXAMPLE TRANSLATIONS FOR CONSISTENCY:" in formatted
        assert "example → example_trans (ANATOMY)" in formatted
    
    @patch('services.llm.translation_context.NERService')
    async def test_extract_translation_mappings(self, mock_ner_class, mock_ner_service):
        """Test extracting translation mappings from LLM output"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        original_findings = {
            "brain": [{"description": "hyperintense lesion in brain parenchyma"}]
        }
        
        # Mock translated findings with patient-friendly descriptions
        translated_findings = {
            "brain": [
                {
                    "patient_friendly_description": "bright spot (hyperintense) area of abnormal tissue (lesion) in brain tissue (brain parenchyma)"
                }
            ]
        }
        
        with patch.object(builder, '_extract_entity_mappings') as mock_extract:
            mock_extract.return_value = [
                {"entity_text": "hyperintense", "translation": "bright spot", "confidence": 0.9},
                {"entity_text": "lesion", "translation": "area of abnormal tissue", "confidence": 0.8}
            ]
            
            mappings = await builder.extract_translation_mappings(original_findings, translated_findings)
            
            assert len(mappings) == 2
            assert mappings[0]["entity_text"] == "hyperintense"
            assert mappings[0]["translation"] == "bright spot"
    
    @patch('services.llm.translation_context.NERService')
    async def test_extract_single_entity_mapping_standard_pattern(self, mock_ner_class, mock_ner_service):
        """Test extracting single entity mapping with standard parenthetical pattern"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        # Mock entity object
        entity = Mock()
        entity.text = "hyperintense"
        entity.type = "FINDING"
        entity.difficulty = 7
        
        original_text = "hyperintense lesion"
        patient_text = "bright spot (hyperintense) abnormal area"
        
        mapping = await builder._extract_single_entity_mapping(entity, original_text, patient_text)
        
        assert mapping is not None
        assert mapping["entity_text"] == "hyperintense"
        assert mapping["entity_type"] == "FINDING"
        assert mapping["translation"] == "bright spot"
        assert mapping["confidence"] == 0.9
    
    @patch('services.llm.translation_context.NERService')
    async def test_extract_single_entity_mapping_reverse_pattern(self, mock_ner_class, mock_ner_service):
        """Test extracting single entity mapping with reverse parenthetical pattern"""
        mock_ner_class.return_value = mock_ner_service
        builder = TranslationContextBuilder()
        
        # Mock entity object
        entity = Mock()
        entity.text = "stenosis"
        entity.type = "CONDITION"
        entity.difficulty = 6
        
        original_text = "mild stenosis"
        patient_text = "mild (stenosis) narrowing of the vessel"
        
        mapping = await builder._extract_single_entity_mapping(entity, original_text, patient_text)
        
        assert mapping is not None
        assert mapping["entity_text"] == "stenosis"
        assert mapping["translation"] == "narrowing of the vessel"
        assert mapping["confidence"] == 0.8
    
    def test_validate_translation_valid(self):
        """Test translation validation with valid translations"""
        builder = TranslationContextBuilder()
        
        assert builder._validate_translation("brain tissue", "parenchyma") is True
        assert builder._validate_translation("bright spot", "hyperintense") is True
        assert builder._validate_translation("narrowing", "stenosis") is True
    
    def test_validate_translation_invalid(self):
        """Test translation validation with invalid translations"""
        builder = TranslationContextBuilder()
        
        # Too short
        assert builder._validate_translation("a", "term") is False
        
        # Empty
        assert builder._validate_translation("", "term") is False
        
        # Just noise words
        assert builder._validate_translation("the", "term") is False
        
        # Same as entity
        assert builder._validate_translation("hyperintense", "hyperintense") is False
        
        # Too long (likely context)
        assert builder._validate_translation("this is a very long description that is probably context", "term") is False
        
        # Too much punctuation
        assert builder._validate_translation("!!!???...,,,", "term") is False
    
    def test_extract_from_context_patterns_anatomy(self):
        """Test context pattern extraction for anatomy entities"""
        builder = TranslationContextBuilder()
        
        # Test anatomy pattern
        patient_text = "part of the spine called vertebra shows changes"
        result = builder._extract_from_context_patterns("vertebra", patient_text, "ANATOMY")
        
        assert result == "part of the spine"
    
    def test_extract_from_context_patterns_finding(self):
        """Test context pattern extraction for finding entities"""
        builder = TranslationContextBuilder()
        
        # Test finding pattern
        patient_text = "area where lung tissue has become solid (consolidation) seen"
        result = builder._extract_from_context_patterns("consolidation", patient_text, "FINDING")
        
        assert result == "area where lung tissue has become solid"
    
    def test_extract_from_context_patterns_no_match(self):
        """Test context pattern extraction with no match"""
        builder = TranslationContextBuilder()
        
        patient_text = "normal brain tissue"
        result = builder._extract_from_context_patterns("lesion", patient_text, "CONDITION")
        
        assert result is None


if __name__ == "__main__":
    pytest.main([__file__])