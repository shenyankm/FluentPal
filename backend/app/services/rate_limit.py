from importlib import import_module
from threading import Lock
from time import time
from typing import Any


class RateLimiter:
    def __init__(self, redis_url: str | None, limit_per_minute: int) -> None:
        self.redis_url = redis_url
        self.limit_per_minute = limit_per_minute
        self._memory: dict[str, tuple[int, int]] = {}
        self._lock = Lock()
        self._redis: Any | None = None

    def allow(self, key: str) -> bool:
        bucket = int(time() // 60)
        if self.redis_url:
            try:
                client = self._redis_client()
                redis_key = f"fluentpal:rate:{bucket}:{key}"
                count = int(client.incr(redis_key))
                if count == 1:
                    client.expire(redis_key, 90)
                return count <= self.limit_per_minute
            except Exception:
                pass
        return self._allow_memory(key, bucket)

    def _redis_client(self) -> Any:
        if self._redis is None:
            redis: Any = import_module("redis")
            self._redis = redis.from_url(self.redis_url, socket_connect_timeout=0.05, socket_timeout=0.05)
        return self._redis

    def _allow_memory(self, key: str, bucket: int) -> bool:
        with self._lock:
            count, current_bucket = self._memory.get(key, (0, bucket))
            if current_bucket != bucket:
                count = 0
                current_bucket = bucket
            count += 1
            self._memory[key] = (count, current_bucket)
            return count <= self.limit_per_minute
