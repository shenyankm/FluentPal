from types import SimpleNamespace
from typing import Any

from backend.app.core.config import get_settings
from backend.app.services.storage import StorageService


def test_storage_service_uses_oss_when_configured(monkeypatch: Any) -> None:
    calls: dict[str, Any] = {}

    class FakeAuth:
        def __init__(self, access_key_id: str, access_key_secret: str) -> None:
            calls["auth"] = (access_key_id, access_key_secret)

    class FakeBucket:
        def __init__(self, auth: FakeAuth, endpoint: str, bucket: str) -> None:
            calls["bucket"] = (endpoint, bucket)

        def put_object(self, key: str, content: bytes) -> None:
            calls["put_object"] = (key, content)

        def sign_url(self, method: str, key: str, expires: int) -> str:
            calls["sign_url"] = (method, key, expires)
            return f"https://signed.example.test/{key}?expires={expires}"

    monkeypatch.setenv("ALIYUN_OSS_ENDPOINT", "oss-cn-test.aliyuncs.com")
    monkeypatch.setenv("ALIYUN_OSS_BUCKET", "fluentpal-test")
    monkeypatch.setenv("ALIYUN_OSS_ACCESS_KEY_ID", "test-access-key-id")
    monkeypatch.setenv("ALIYUN_OSS_ACCESS_KEY_SECRET", "test-access-key-secret")
    monkeypatch.setitem(__import__("sys").modules, "oss2", SimpleNamespace(Auth=FakeAuth, Bucket=FakeBucket))
    get_settings.cache_clear()

    result = StorageService().save_bytes(content=b"audio-bytes", suffix=".webm")

    assert result["provider"] == "oss"
    assert result["object_key"].endswith(".webm")
    assert result["signed_url"].startswith("https://signed.example.test/")
    assert calls["auth"] == ("test-access-key-id", "test-access-key-secret")
    assert calls["bucket"] == ("oss-cn-test.aliyuncs.com", "fluentpal-test")
    assert calls["put_object"][1] == b"audio-bytes"
    assert calls["sign_url"][0] == "GET"
    get_settings.cache_clear()
