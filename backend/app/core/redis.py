import json
import time
from typing import Any, Optional
import redis
from app.core.config import settings


class InMemoryFallbackRedis:
    """Thread-safe-enough in-memory fallback when Redis server is unavailable in local dev/tests."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[str, Optional[float]]] = {}
        self._lists: dict[str, list[str]] = {}

    def _cleanup(self, key: str) -> None:
        item = self._store.get(key)
        if item and item[1] is not None and time.time() > item[1]:
            self._store.pop(key, None)

    def get(self, key: str) -> Optional[str]:
        self._cleanup(key)
        item = self._store.get(key)
        return item[0] if item else None

    def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        expires_at = time.time() + ex if ex else None
        self._store[key] = (str(value), expires_at)
        return True

    def delete(self, *keys: str) -> int:
        count = 0
        for key in keys:
            if key in self._store:
                self._store.pop(key, None)
                count += 1
            if key in self._lists:
                self._lists.pop(key, None)
                count += 1
        return count

    def incr(self, key: str) -> int:
        self._cleanup(key)
        current = int(self.get(key) or 0) + 1
        existing_exp = self._store[key][1] if key in self._store else None
        self._store[key] = (str(current), existing_exp)
        return current

    def expire(self, key: str, seconds: int) -> bool:
        if key in self._store:
            val, _ = self._store[key]
            self._store[key] = (val, time.time() + seconds)
            return True
        return False

    def ttl(self, key: str) -> int:
        self._cleanup(key)
        item = self._store.get(key)
        if not item or item[1] is None:
            return -1
        return max(0, int(item[1] - time.time()))

    def lpush(self, key: str, *values: str) -> int:
        lst = self._lists.setdefault(key, [])
        for v in values:
            lst.insert(0, str(v))
        return len(lst)

    def rpop(self, key: str) -> Optional[str]:
        lst = self._lists.get(key, [])
        if not lst:
            return None
        return lst.pop()

    def lrange(self, key: str, start: int, end: int) -> list[str]:
        lst = self._lists.get(key, [])
        if end == -1:
            return lst[start:]
        return lst[start : end + 1]

    def ping(self) -> bool:
        return True


class RedisClient:
    """Wrapper around Redis with JSON helpers, rate limiting, caching, and graceful fallback."""

    def __init__(self) -> None:
        self._client: Any = None
        self._fallback = InMemoryFallbackRedis()
        self.using_fallback = False

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            client = redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            client.ping()
            self._client = client
            self.using_fallback = False
        except Exception:
            self._client = self._fallback
            self.using_fallback = True
        return self._client

    @property
    def raw(self) -> Any:
        return self._get_client()

    def get_json(self, key: str) -> Optional[Any]:
        val = self.raw.get(key)
        if val is None:
            return None
        try:
            return json.loads(val)
        except Exception:
            return None

    def set_json(self, key: str, value: Any, ttl_seconds: int = 120) -> None:
        self.raw.set(key, json.dumps(value, default=str), ex=ttl_seconds)

    def invalidate_prefix(self, prefix: str) -> None:
        client = self.raw
        if isinstance(client, InMemoryFallbackRedis):
            keys = [k for k in list(client._store.keys()) if k.startswith(prefix)]
            if keys:
                client.delete(*keys)
        else:
            try:
                keys = list(client.scan_iter(match=f"{prefix}*"))
                if keys:
                    client.delete(*keys)
            except Exception:
                pass

    def check_rate_limit(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        """Fixed-window rate limiter. Returns (allowed, remaining)."""
        client = self.raw
        bucket_key = f"rl:{key}:{int(time.time() // window_seconds)}"
        count = client.incr(bucket_key)
        if count == 1:
            client.expire(bucket_key, window_seconds)
        remaining = max(0, limit - count)
        return count <= limit, remaining

    def blacklist_token(self, jti: str, ttl_seconds: int) -> None:
        self.raw.set(f"bl:{jti}", "1", ex=max(1, ttl_seconds))

    def is_token_blacklisted(self, jti: str) -> bool:
        return self.raw.get(f"bl:{jti}") is not None


redis_client = RedisClient()
