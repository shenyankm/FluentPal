from __future__ import annotations

import pytest
from backend.app.services import rate_limit
from backend.app.services.rate_limit import RateLimiter


class FakeRedis:
    def __init__(self) -> None:
        self.counts: dict[str, int] = {}
        self.expirations: list[tuple[str, int]] = []

    def incr(self, key: str) -> int:
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    def expire(self, key: str, seconds: int) -> None:
        self.expirations.append((key, seconds))


class FailingRedis:
    def incr(self, key: str) -> int:
        del key
        raise RuntimeError("redis unavailable")


def set_time(monkeypatch: pytest.MonkeyPatch, timestamp: float) -> None:
    monkeypatch.setattr(rate_limit, "time", lambda: timestamp)


def test_memory_limiter_allows_until_limit_then_rejects(monkeypatch: pytest.MonkeyPatch) -> None:
    set_time(monkeypatch, 120.0)
    limiter = RateLimiter(redis_url=None, limit_per_minute=2)

    assert limiter.allow("client:/practice") is True
    assert limiter.allow("client:/practice") is True
    assert limiter.allow("client:/practice") is False


def test_memory_limiter_resets_on_new_minute_bucket(monkeypatch: pytest.MonkeyPatch) -> None:
    current_time = 120.0

    def now() -> float:
        return current_time

    monkeypatch.setattr(rate_limit, "time", now)
    limiter = RateLimiter(redis_url=None, limit_per_minute=1)

    assert limiter.allow("client:/practice") is True
    assert limiter.allow("client:/practice") is False

    current_time = 180.0

    assert limiter.allow("client:/practice") is True


def test_redis_limiter_sets_expiry_and_rejects_over_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    set_time(monkeypatch, 240.0)
    redis = FakeRedis()
    limiter = RateLimiter(redis_url="redis://localhost:6379/0", limit_per_minute=2)
    limiter._redis = redis

    assert limiter.allow("client:/practice") is True
    assert limiter.allow("client:/practice") is True
    assert limiter.allow("client:/practice") is False

    redis_key = "fluentpal:rate:4:client:/practice"
    assert redis.counts == {redis_key: 3}
    assert redis.expirations == [(redis_key, 90)]


def test_redis_errors_fall_back_to_memory_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    set_time(monkeypatch, 300.0)
    limiter = RateLimiter(redis_url="redis://localhost:6379/0", limit_per_minute=2)
    limiter._redis = FailingRedis()

    assert limiter.allow("client:/practice") is True
    assert limiter.allow("client:/practice") is True
    assert limiter.allow("client:/practice") is False
    assert limiter._memory == {"client:/practice": (3, 5)}
