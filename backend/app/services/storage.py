from importlib import import_module
from pathlib import Path
from typing import Any
from uuid import uuid4

from backend.app.core.config import get_settings


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.root = Path(self.settings.storage_root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save_bytes(self, *, content: bytes, suffix: str = ".bin") -> dict[str, str]:
        key = f"{uuid4()}{suffix}"
        if self._oss_configured():
            return self._save_to_oss(key=key, content=content)
        path = self.root / key
        path.write_bytes(content)
        return {"provider": "local", "object_key": key, "signed_url": self.signed_url(key, "local")}

    def read_bytes(self, *, object_key: str, provider: str) -> bytes | None:
        if provider == "oss" and self._oss_configured():
            oss2: Any = import_module("oss2")
            auth: Any = oss2.Auth(self.settings.aliyun_oss_access_key_id, self.settings.aliyun_oss_access_key_secret)
            bucket: Any = oss2.Bucket(auth, self.settings.aliyun_oss_endpoint, self.settings.aliyun_oss_bucket)
            return bytes(bucket.get_object(object_key).read())
        path = self.root / Path(object_key).name
        if not path.exists():
            return None
        return path.read_bytes()

    def signed_url(self, object_key: str, provider: str) -> str:
        if provider == "oss" and self._oss_configured():
            oss2: Any = import_module("oss2")
            auth: Any = oss2.Auth(self.settings.aliyun_oss_access_key_id, self.settings.aliyun_oss_access_key_secret)
            bucket: Any = oss2.Bucket(auth, self.settings.aliyun_oss_endpoint, self.settings.aliyun_oss_bucket)
            return str(bucket.sign_url("GET", object_key, 3600))
        return f"/local-assets/{Path(object_key).name}"

    def _oss_configured(self) -> bool:
        return bool(self.settings.aliyun_oss_endpoint and self.settings.aliyun_oss_bucket and self.settings.aliyun_oss_access_key_id and self.settings.aliyun_oss_access_key_secret)

    def _save_to_oss(self, *, key: str, content: bytes) -> dict[str, str]:
        oss2: Any = import_module("oss2")
        auth: Any = oss2.Auth(self.settings.aliyun_oss_access_key_id, self.settings.aliyun_oss_access_key_secret)
        bucket: Any = oss2.Bucket(auth, self.settings.aliyun_oss_endpoint, self.settings.aliyun_oss_bucket)
        bucket.put_object(key, content)
        signed_url = bucket.sign_url("GET", key, 3600)
        return {"provider": "oss", "object_key": key, "signed_url": signed_url}
