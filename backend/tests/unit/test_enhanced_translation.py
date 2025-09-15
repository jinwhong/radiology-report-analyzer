import pytest
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, List, Any

from services.llm.enhanced_translation import (
    DatabaseEnhancedTranslationService,
    TranslationCache,
    CacheEntry,
    EnhancedTranslationResult
)
from services.llm.translation_context import TranslationContext
from services.llm.translation import TranslationResult
from services.ner.schemas import Entity, NERResult


class TestTranslationCache:
    """Test cases for TranslationCache class"""
    
    def test_cache_initialization(self):
        """Test cache initialization with default parameters"""
        cache = TranslationCache()
        assert cache.max_size == 1000
        assert cache.ttl_seconds == 3600
        assert len(cache._cache) == 0
        assert len(cache._access_order) == 0
    
    def test_cache_initialization_custom(self):
        """Test cache initialization with custom parameters"""
        cache = TranslationCache(max_size=500, ttl_seconds=1800)
        assert cache.max_size == 500
        assert cache.ttl_seconds == 1800
    
    def test_cache_set_and_get(self):
        """Test basic set and get operations"""
        cache = TranslationCache()
        
        # Set value
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Get non-existent key
        assert cache.get("non_existent") is None
    
    def test_cache_lru_eviction(self):
        """Test LRU eviction when cache exceeds max size"""
        cache = TranslationCache(max_size=2)
        
        # Fill cache
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        assert len(cache._cache) == 2
        
        # Add third item - should evict oldest
        cache.set("key3", "value3")
        assert len(cache._cache) == 2
        assert cache.get("key1") is None  # Evicted
        assert cache.get("key2") == "value2"
        assert cache.get("key3") == "value3"
    
    def test_cache_lru_access_order(self):
        """Test LRU access order update"""
        cache = TranslationCache(max_size=2)
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        # Access key1 to make it more recent
        cache.get("key1")
        
        # Add third item - should evict key2 (oldest)
        cache.set("key3", "value3")
        assert cache.get("key1") == "value1"  # Still exists
        assert cache.get("key2") is None     # Evicted
        assert cache.get("key3") == "value3"
    
    def test_cache_entry_expiration(self):
        """Test cache entry TTL expiration"""
        cache = TranslationCache(ttl_seconds=1)
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Wait for expiration
        time.sleep(1.1)
        assert cache.get("key1") is None
    
    def test_cache_clear_expired(self):
        """Test clearing expired entries"""
        cache = TranslationCache(ttl_seconds=1)
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        # Wait for expiration
        time.sleep(1.1)
        
        # Add fresh entry
        cache.set("key3", "value3")
        
        # Clear expired entries
        expired_count = cache.clear_expired()
        assert expired_count == 2  # key1 and key2 expired
        assert cache.get("key3") == "value3"  # Still valid
    
    def test_cache_stats(self):
        """Test cache statistics"""
        cache = TranslationCache(max_size=100, ttl_seconds=3600)
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        stats = cache.get_stats()
        assert stats["size"] == 2
        assert stats["max_size"] == 100
        assert stats["ttl_seconds"] == 3600
        assert stats["expired_count"] == 0


class TestCacheEntry:
    """Test cases for CacheEntry class"""
    
    def test_cache_entry_creation(self):
        """Test cache entry creation"""
        now = datetime.now()
        entry = CacheEntry(data="test_value", timestamp=now)
        
        assert entry.data == "test_value"
        assert entry.timestamp == now
    
    def test_cache_entry_not_expired(self):
        """Test cache entry not expired within TTL"""
        now = datetime.now()
        entry = CacheEntry(data="test_value", timestamp=now)
        
        assert not entry.is_expired(ttl_seconds=3600)
    
    def test_cache_entry_expired(self):
        """Test cache entry expired after TTL"""
        past_time = datetime.now() - timedelta(hours=2)
        entry = CacheEntry(data="test_value", timestamp=past_time)
        
        assert entry.is_expired(ttl_seconds=3600)


@pytest.fixture
def mock_ner_service():
    """Create mock NER service"""
    ner_service = Mock()
    
    # Mock entity extraction
    mock_entities = [
        Entity(text="brain parenchyma", type="BodyPart", confidence=0.95, difficulty=5),
        Entity(text="hyperintense", type="ImagingFindings", confidence=0.92, difficulty=7),
        Entity(text="lesion", type="Disease_Syndrome_Disorder", confidence=0.90, difficulty=6)
    ]
    
    ner_result = NERResult(source_text="brain parenchyma shows hyperintense lesion", entities=mock_entities, processing_time=0.1)
    ner_service.extract_entities = AsyncMock(return_value=ner_result)
    
    return ner_service


@pytest.fixture
def mock_database_service():
    """Create mock database service"""
    with patch('services.llm.enhanced_translation.DatabaseService') as mock_db:
        # Mock bulk translations lookup
        mock_db.get_translations_bulk = AsyncMock(return_value={
            "brain parenchyma": "brain tissue",
            "hyperintense": "bright on scan"
        })
        
        # Mock translation examples
        mock_db.get_translation_examples = AsyncMock(return_value=[
            {"entity_text": "ventricle", "entity_type": "ANATOMY", "translation": "brain fluid space"},
            {"entity_text": "ischemia", "entity_type": "FINDING", "translation": "reduced blood supply"}
        ])
        
        # Mock save translation mappings
        mock_db.save_translation_mappings = AsyncMock(return_value=2)
        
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
def sample_translation_context():
    """Sample translation context for testing"""
    return TranslationContext(
        existing_translations={
            "brain parenchyma": "brain tissue",
            "hyperintense": "bright on scan"
        },
        examples=[
            {"entity_text": "ventricle", "entity_type": "ANATOMY", "translation": "brain fluid space"},
            {"entity_text": "ischemia", "entity_type": "FINDING", "translation": "reduced blood supply"}
        ],
        entity_types_present={"ANATOMY", "FINDING"},
        cache_hit_rate=0.67,
        entities_total=3
    )


class TestDatabaseEnhancedTranslationService:
    """Test cases for DatabaseEnhancedTranslationService"""
    
    def test_service_initialization(self):
        """Test service initialization"""
        service = DatabaseEnhancedTranslationService(translation_mode="batch")
        
        assert service.translation_mode == "batch"
        assert service.context_builder is not None
        assert service.translation_cache is not None
        assert service.examples_cache is not None
        assert service._cache_hits == 0
        assert service._cache_misses == 0
    
    def test_get_single_prompt_with_context(self, sample_translation_context):
        """Test single prompt generation with context"""
        service = DatabaseEnhancedTranslationService()
        service._current_context = sample_translation_context
        
        prompt = service.get_single_prompt()
        
        # Should contain context information
        assert "brain parenchyma → brain tissue" in prompt
        assert "hyperintense → bright on scan" in prompt
        assert "EXISTING TRANSLATIONS" in prompt
    
    def test_get_single_prompt_without_context(self):
        """Test single prompt generation without context"""
        service = DatabaseEnhancedTranslationService()
        service._current_context = None
        
        prompt = service.get_single_prompt()
        
        # Should be base prompt without context
        assert "EXISTING TRANSLATIONS" not in prompt
        assert prompt.count("{context}") == 0  # Context placeholder should be replaced
    
    def test_get_batch_prompt_with_context(self, sample_translation_context):
        """Test batch prompt generation with context"""
        service = DatabaseEnhancedTranslationService()
        service._current_context = sample_translation_context
        
        prompt = service.get_batch_prompt()
        
        # Should contain context information
        assert "brain parenchyma → brain tissue" in prompt
        assert "EXISTING TRANSLATIONS" in prompt
    
    async def test_get_translations_bulk_cached_cache_hit(self):
        """Test cached translation lookup with cache hits"""
        service = DatabaseEnhancedTranslationService()
        
        # Pre-populate cache
        service.translation_cache.set("trans_brain_ANATOMY", "brain tissue")
        service.translation_cache.set("trans_lesion_CONDITION", "abnormal area")
        
        entities = [
            {"text": "brain", "type": "ANATOMY"},
            {"text": "lesion", "type": "CONDITION"},
            {"text": "new_term", "type": "FINDING"}
        ]
        
        with patch.object(service, 'DatabaseService') as mock_db:
            mock_db.get_translations_bulk = AsyncMock(return_value={"new_term": "new translation"})
            
            result = await service.get_translations_bulk_cached(entities)
            
            # Should have cache hits for first two entities
            assert result["brain"] == "brain tissue"
            assert result["lesion"] == "abnormal area"
            assert result["new_term"] == "new translation"
            
            # Check cache statistics
            assert service._cache_hits == 2
            assert service._cache_misses == 1
    
    async def test_get_translation_examples_cached(self):
        """Test cached examples lookup"""
        service = DatabaseEnhancedTranslationService()
        
        with patch.object(service, 'DatabaseService') as mock_db:
            mock_examples = [
                {"entity_text": "example1", "entity_type": "ANATOMY", "translation": "trans1"}
            ]
            mock_db.get_translation_examples = AsyncMock(return_value=mock_examples)
            
            # First call - cache miss
            result1 = await service.get_translation_examples_cached("ANATOMY", 5)
            assert result1 == mock_examples
            assert service._cache_misses == 1
            
            # Second call - cache hit
            result2 = await service.get_translation_examples_cached("ANATOMY", 5)
            assert result2 == mock_examples
            assert service._cache_hits == 1
            
            # Database should only be called once
            mock_db.get_translation_examples.assert_called_once()
    
    def test_get_cache_stats(self):
        """Test cache statistics retrieval"""
        service = DatabaseEnhancedTranslationService()
        
        # Add some cache activity
        service._cache_hits = 5
        service._cache_misses = 3
        service.translation_cache.set("test_key", "test_value")
        
        stats = service.get_cache_stats()
        
        assert stats["session_hits"] == 5
        assert stats["session_misses"] == 3
        assert stats["hit_rate"] == 5/8  # 5 hits out of 8 total
        assert "translation_cache" in stats
        assert "examples_cache" in stats
    
    def test_clear_expired_cache_entries(self):
        """Test clearing expired cache entries"""
        service = DatabaseEnhancedTranslationService()
        
        # Add entries to caches
        service.translation_cache.set("key1", "value1")
        service.examples_cache.set("key2", "value2")
        
        result = service.clear_expired_cache_entries()
        
        assert "translation_expired" in result
        assert "examples_expired" in result
        assert isinstance(result["translation_expired"], int)
        assert isinstance(result["examples_expired"], int)
    
    @patch('services.llm.enhanced_translation.DatabaseService')
    async def test_build_context_with_cache(self, mock_db, sample_findings, mock_ner_service):
        """Test context building with cache"""
        service = DatabaseEnhancedTranslationService()
        
        # Mock the context builder's entity extraction
        with patch.object(service.context_builder, '_extract_entities_from_findings') as mock_extract:
            mock_extract.return_value = [
                {"text": "brain parenchyma", "type": "ANATOMY"},
                {"text": "hyperintense", "type": "FINDING"}
            ]
            
            # Mock cached database calls
            mock_db.get_translations_bulk = AsyncMock(return_value={
                "brain parenchyma": "brain tissue"
            })
            mock_db.get_translation_examples = AsyncMock(return_value=[
                {"entity_text": "example", "entity_type": "ANATOMY", "translation": "example_trans"}
            ])
            
            context = await service._build_context_with_cache(sample_findings)
            
            assert context.existing_translations == {"brain parenchyma": "brain tissue"}
            assert context.entity_types_present == {"ANATOMY", "FINDING"}
            assert len(context.examples) > 0
            assert context.cache_hit_rate == 0.5  # 1 out of 2 entities cached
    
    @patch('services.llm.enhanced_translation.DatabaseService')
    async def test_translate_findings_success(self, mock_db, sample_findings):
        """Test successful translation with enhanced features"""
        service = DatabaseEnhancedTranslationService()
        
        # Mock context building
        with patch.object(service, '_build_context_with_cache') as mock_context:
            mock_context.return_value = TranslationContext(
                existing_translations={"test": "test_translation"},
                examples=[],
                entity_types_present={"ANATOMY"},
                cache_hit_rate=0.5
            )
            
            # Mock parent translation method
            with patch.object(service.__class__.__bases__[0], 'translate_findings') as mock_parent:
                mock_parent.return_value = TranslationResult(
                    success=True,
                    translated_findings={"brain": ["translated finding"]},
                    provider_used="openai"
                )
                
                # Mock mapping extraction
                with patch.object(service.context_builder, 'extract_translation_mappings') as mock_extract:
                    mock_extract.return_value = [{"entity_text": "test", "translation": "test_trans"}]
                    mock_db.save_translation_mappings = AsyncMock(return_value=1)
                    
                    result = await service.translate_findings(sample_findings)
                    
                    assert isinstance(result, EnhancedTranslationResult)
                    assert result.success is True
                    assert result.cache_hit_rate == 0.5
                    assert result.new_translations_saved == 1
                    assert result.memory_cache_hits >= 0
                    assert result.memory_cache_misses >= 0
    
    @patch('services.llm.enhanced_translation.DatabaseService')
    async def test_translate_findings_failure(self, mock_db, sample_findings):
        """Test translation failure handling"""
        service = DatabaseEnhancedTranslationService()
        
        # Mock context building to raise exception
        with patch.object(service, '_build_context_with_cache') as mock_context:
            mock_context.side_effect = Exception("Context building failed")
            
            result = await service.translate_findings(sample_findings)
            
            assert isinstance(result, EnhancedTranslationResult)
            assert result.success is False
            assert "Context building failed" in result.error_message
            assert result.provider_used == "error"
            assert service._current_context is None  # Should be cleared on error
    
    async def test_context_clearing_after_translation(self, sample_findings):
        """Test that context is properly cleared after translation"""
        service = DatabaseEnhancedTranslationService()
        
        # Mock successful translation
        with patch.object(service, '_build_context_with_cache') as mock_context:
            mock_context.return_value = TranslationContext(
                existing_translations={},
                examples=[],
                entity_types_present=set(),
                cache_hit_rate=0.0
            )
            
            with patch.object(service.__class__.__bases__[0], 'translate_findings') as mock_parent:
                mock_parent.return_value = TranslationResult(
                    success=True,
                    translated_findings={},
                    provider_used="openai"
                )
                
                with patch.object(service.context_builder, 'extract_translation_mappings') as mock_extract:
                    mock_extract.return_value = []
                    
                    # Context should be set during translation
                    await service.translate_findings(sample_findings)
                    
                    # Context should be cleared after translation
                    assert service._current_context is None


if __name__ == "__main__":
    pytest.main([__file__])