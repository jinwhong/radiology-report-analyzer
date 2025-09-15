"""
Standalone tests for translation cache functionality.
This file contains the cache classes and their tests in isolation.
"""

import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class CacheEntry:
    """Cache entry with timestamp for TTL management"""
    data: Any
    timestamp: datetime
    
    def is_expired(self, ttl_seconds: int = 3600) -> bool:
        """Check if cache entry is expired (default 1 hour TTL)"""
        return datetime.now() - self.timestamp > timedelta(seconds=ttl_seconds)


class TranslationCache:
    """In-memory cache for translation lookups with TTL support"""
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, CacheEntry] = {}
        self._access_order: List[str] = []  # For LRU eviction
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache if exists and not expired"""
        if key not in self._cache:
            return None
        
        entry = self._cache[key]
        if entry.is_expired(self.ttl_seconds):
            self._remove(key)
            return None
        
        # Update access order for LRU
        self._access_order.remove(key)
        self._access_order.append(key)
        return entry.data
    
    def set(self, key: str, value: Any) -> None:
        """Set value in cache with current timestamp"""
        # Remove existing entry if present
        if key in self._cache:
            self._access_order.remove(key)
        
        # Add new entry
        self._cache[key] = CacheEntry(data=value, timestamp=datetime.now())
        self._access_order.append(key)
        
        # Evict oldest entries if cache is full
        while len(self._cache) > self.max_size:
            oldest_key = self._access_order.pop(0)
            del self._cache[oldest_key]
    
    def _remove(self, key: str) -> None:
        """Remove entry from cache"""
        if key in self._cache:
            del self._cache[key]
            self._access_order.remove(key)
    
    def clear_expired(self) -> int:
        """Remove all expired entries and return count removed"""
        expired_keys = [
            key for key, entry in self._cache.items() 
            if entry.is_expired(self.ttl_seconds)
        ]
        
        for key in expired_keys:
            self._remove(key)
        
        return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            'size': len(self._cache),
            'max_size': self.max_size,
            'ttl_seconds': self.ttl_seconds,
            'expired_count': len([
                entry for entry in self._cache.values() 
                if entry.is_expired(self.ttl_seconds)
            ])
        }


# Test Cases
class TestTranslationCache:
    """Test cases for TranslationCache class"""
    
    def test_cache_initialization(self):
        """Test cache initialization with default parameters"""
        cache = TranslationCache()
        assert cache.max_size == 1000
        assert cache.ttl_seconds == 3600
        assert len(cache._cache) == 0
        assert len(cache._access_order) == 0
        print("✓ Cache initialization test passed")
    
    def test_cache_initialization_custom(self):
        """Test cache initialization with custom parameters"""
        cache = TranslationCache(max_size=500, ttl_seconds=1800)
        assert cache.max_size == 500
        assert cache.ttl_seconds == 1800
        print("✓ Custom cache initialization test passed")
    
    def test_cache_set_and_get(self):
        """Test basic set and get operations"""
        cache = TranslationCache()
        
        # Set value
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Get non-existent key
        assert cache.get("non_existent") is None
        print("✓ Basic set/get test passed")
    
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
        print("✓ LRU eviction test passed")
    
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
        print("✓ LRU access order test passed")
    
    def test_cache_entry_expiration(self):
        """Test cache entry TTL expiration"""
        cache = TranslationCache(ttl_seconds=1)
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Wait for expiration
        time.sleep(1.1)
        assert cache.get("key1") is None
        print("✓ Cache expiration test passed")
    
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
        print("✓ Clear expired test passed")
    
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
        print("✓ Cache statistics test passed")
    
    def run_all_tests(self):
        """Run all cache tests"""
        print("Running TranslationCache tests...")
        self.test_cache_initialization()
        self.test_cache_initialization_custom()
        self.test_cache_set_and_get()
        self.test_cache_lru_eviction()
        self.test_cache_lru_access_order()
        self.test_cache_entry_expiration()
        self.test_cache_clear_expired()
        self.test_cache_stats()
        print("All TranslationCache tests passed! ✅")


class TestCacheEntry:
    """Test cases for CacheEntry class"""
    
    def test_cache_entry_creation(self):
        """Test cache entry creation"""
        now = datetime.now()
        entry = CacheEntry(data="test_value", timestamp=now)
        
        assert entry.data == "test_value"
        assert entry.timestamp == now
        print("✓ Cache entry creation test passed")
    
    def test_cache_entry_not_expired(self):
        """Test cache entry not expired within TTL"""
        now = datetime.now()
        entry = CacheEntry(data="test_value", timestamp=now)
        
        assert not entry.is_expired(ttl_seconds=3600)
        print("✓ Cache entry not expired test passed")
    
    def test_cache_entry_expired(self):
        """Test cache entry expired after TTL"""
        past_time = datetime.now() - timedelta(hours=2)
        entry = CacheEntry(data="test_value", timestamp=past_time)
        
        assert entry.is_expired(ttl_seconds=3600)
        print("✓ Cache entry expired test passed")
    
    def run_all_tests(self):
        """Run all cache entry tests"""
        print("Running CacheEntry tests...")
        self.test_cache_entry_creation()
        self.test_cache_entry_not_expired()
        self.test_cache_entry_expired()
        print("All CacheEntry tests passed! ✅")


def run_performance_test():
    """Run a simple performance test"""
    print("\nRunning performance test...")
    cache = TranslationCache(max_size=10000)
    
    # Test insertion performance
    start_time = time.time()
    for i in range(1000):
        cache.set(f"key_{i}", f"value_{i}")
    insert_time = time.time() - start_time
    
    # Test retrieval performance
    start_time = time.time()
    for i in range(1000):
        cache.get(f"key_{i}")
    retrieve_time = time.time() - start_time
    
    print(f"✓ Inserted 1000 items in {insert_time:.4f} seconds")
    print(f"✓ Retrieved 1000 items in {retrieve_time:.4f} seconds")
    print(f"✓ Cache size: {len(cache._cache)} items")
    print("Performance test completed! ✅")


if __name__ == "__main__":
    print("Starting Translation Cache Tests")
    print("=" * 50)
    
    # Run cache entry tests
    cache_entry_tester = TestCacheEntry()
    cache_entry_tester.run_all_tests()
    
    print()
    
    # Run cache tests
    cache_tester = TestTranslationCache()
    cache_tester.run_all_tests()
    
    # Run performance test
    run_performance_test()
    
    print("\n" + "=" * 50)
    print("All tests completed successfully! 🎉")