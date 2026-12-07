import hashlib
import json
import time
from typing import Optional, Any
from .config import config

try:
    import redis
    _redis_client = redis.Redis.from_url(
        config.redis_url,
        decode_responses=True,
        socket_connect_timeout=0.3,
        socket_timeout=0.8,
    )
    # Ping to check if server is actually up
    _redis_client.ping()
    _has_redis = True
except Exception:
    _redis_client = None
    _has_redis = False

# In-memory fallback cache when Valkey/Redis is unavailable
_memory_cache = {}
_daily_counter_mem = {}

def compute_cache_key(task: str, prompt: str, schema_version: str = "v1") -> str:
    """
    Keyed by SHA-256 of task, prompt, and schema version (FR-LLM-4).
    """
    content = f"{task}:{prompt}:{schema_version}".encode("utf-8")
    return f"llm_cache:{hashlib.sha256(content).hexdigest()}"

def get_cached_response(key: str) -> Optional[dict]:
    if _has_redis and _redis_client:
        try:
            val = _redis_client.get(key)
            if val:
                return json.loads(val)
        except Exception:
            pass
    
    # Check in-memory fallback
    item = _memory_cache.get(key)
    if item:
        if item["expires_at"] > time.time():
            return item["data"]
        else:
            del _memory_cache[key]
    return None

def set_cached_response(key: str, data: dict, ttl_seconds: Optional[int] = None) -> None:
    ttl = ttl_seconds or config.cache_ttl_seconds
    if _has_redis and _redis_client:
        try:
            _redis_client.setex(key, ttl, json.dumps(data))
            return
        except Exception:
            pass
    
    # In-memory fallback
    _memory_cache[key] = {
        "data": data,
        "expires_at": time.time() + ttl
    }

def get_daily_requests(provider: str) -> int:
    today = time.strftime("%Y-%m-%d")
    key = f"llm_usage:{provider}:{today}"
    if _has_redis and _redis_client:
        try:
            val = _redis_client.get(key)
            return int(val) if val else 0
        except Exception:
            pass
    return _daily_counter_mem.get(key, 0)

def increment_daily_requests(provider: str) -> int:
    today = time.strftime("%Y-%m-%d")
    key = f"llm_usage:{provider}:{today}"
    if _has_redis and _redis_client:
        try:
            pipe = _redis_client.pipeline()
            pipe.incr(key)
            pipe.expire(key, 86400 * 2)  # 2 days
            res = pipe.execute()
            return res[0]
        except Exception:
            pass
    
    _daily_counter_mem[key] = _daily_counter_mem.get(key, 0) + 1
    return _daily_counter_mem[key]
