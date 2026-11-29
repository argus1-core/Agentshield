import pytest
from agentshield.cache.engine import PromptCache

def test_cache_set_and_get(tmp_path):
    db_file = str(tmp_path / "test_cache.db")
    cache = PromptCache(db_path=db_file)
    
    msgs = [{"role": "user", "content": "Hello, world!"}]
    mock_resp = {"id": "chatcmpl-123", "choices": [{"message": {"content": "Hi there!"}}]}
    
    # Cache miss initially
    assert cache.get("gpt-4o", msgs) is None
    
    # Store
    cache.set("gpt-4o", msgs, mock_resp, prompt_tokens=10, completion_tokens=5, cost_saved_usd=0.0001)
    
    # Cache hit
    hit = cache.get("gpt-4o", msgs)
    assert hit is not None
    assert hit["_cached"] is True
    assert hit["choices"][0]["message"]["content"] == "Hi there!"
    
    stats = cache.get_stats()
    assert stats["total_cached_queries"] == 1
    assert stats["total_cache_hits"] == 1
