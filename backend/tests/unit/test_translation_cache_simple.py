import pytest
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import sys
from pathlib import Path

# Add the backend directory to Python path to enable imports
backend_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(backend_dir))

# Mock the database modules before importing our services
mock_database_service = MagicMock()
mock_ner_service = MagicMock()
mock_translation_service = MagicMock()

sys.modules['database'] = MagicMock()
sys.modules['database.service'] = mock_database_service
sys.modules['database.models'] = MagicMock()
sys.modules['database.connection'] = MagicMock()
sys.modules['services.ner.ner_service'] = mock_ner_service
sys.modules['services.ner.schemas'] = MagicMock()
sys.modules['services.llm.service'] = mock_translation_service
sys.modules['services.llm.translation'] = MagicMock()

# Now import the classes we want to test
from services.llm.enhanced_translation import TranslationCache, CacheEntry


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
    
    def test_cache_update_existing_key(self):
        """Test updating an existing key"""
        cache = TranslationCache()
        
        cache.set("key1", "value1")
        cache.set("key1", "value2")  # Update
        
        assert cache.get("key1") == "value2"
        assert len(cache._cache) == 1  # Should still be only one entry
    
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
        assert len(cache._cache) == 1
    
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
    
    def test_cache_stats_with_expired(self):
        """Test cache statistics with expired entries"""
        cache = TranslationCache(ttl_seconds=1)
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        # Wait for expiration
        time.sleep(1.1)
        
        stats = cache.get_stats()
        assert stats["size"] == 2  # Still in cache until explicitly cleared
        assert stats["expired_count"] == 2  # But marked as expired
    
    def test_cache_remove_method(self):
        """Test internal _remove method"""
        cache = TranslationCache()
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        
        # Remove key1
        cache._remove("key1")
        
        assert cache.get("key1") is None
        assert cache.get("key2") == "value2"
        assert len(cache._cache) == 1
        assert len(cache._access_order) == 1
    
    def test_cache_edge_case_max_size_zero(self):
        """Test cache with max_size of 0"""
        cache = TranslationCache(max_size=0)
        
        cache.set("key1", "value1")
        assert cache.get("key1") is None  # Should be immediately evicted
        assert len(cache._cache) == 0
    
    def test_cache_edge_case_max_size_one(self):
        """Test cache with max_size of 1"""
        cache = TranslationCache(max_size=1)
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        cache.set("key2", "value2")
        assert cache.get("key1") is None  # Evicted
        assert cache.get("key2") == "value2"
        assert len(cache._cache) == 1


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
    
    def test_cache_entry_expired_edge_case(self):
        """Test cache entry expiration edge case"""
        # Test exactly at the TTL boundary
        exactly_ttl_ago = datetime.now() - timedelta(seconds=3600)
        entry = CacheEntry(data="test_value", timestamp=exactly_ttl_ago)
        
        # Should be expired (>= TTL)
        assert entry.is_expired(ttl_seconds=3600)
    
    def test_cache_entry_different_data_types(self):
        """Test cache entry with different data types"""
        now = datetime.now()
        
        # Test with string
        entry1 = CacheEntry(data="string_value", timestamp=now)
        assert entry1.data == "string_value"
        
        # Test with dict
        entry2 = CacheEntry(data={"key": "value"}, timestamp=now)
        assert entry2.data == {"key": "value"}
        
        # Test with list
        entry3 = CacheEntry(data=[1, 2, 3], timestamp=now)
        assert entry3.data == [1, 2, 3]
        
        # Test with None
        entry4 = CacheEntry(data=None, timestamp=now)
        assert entry4.data is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])