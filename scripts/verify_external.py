import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from backend.app.ai.realtime import BailianRealtimeClient
from backend.app.core.config import get_settings
from backend.app.services.storage import StorageService


async def verify_bailian() -> bool:
    settings = get_settings()
    if not settings.bailian_api_key:
        print("bailian: skipped, DASHSCOPE_API_KEY or ALIYUN_BAILIAN_API_KEY is not set")
        return False
    url = f"{settings.aliyun_bailian_endpoint.rstrip('/')}/chat/completions"
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            url,
            headers={"Authorization": f"Bearer {settings.bailian_api_key}"},
            json={
                "model": settings.aliyun_bailian_text_model,
                "messages": [
                    {"role": "system", "content": "Return only JSON."},
                    {"role": "user", "content": 'Return {"ok": true, "service": "bailian"}.'},
                ],
                "temperature": 0,
                "response_format": {"type": "json_object"},
            },
        )
    if response.status_code >= 400:
        print(f"bailian: http-error status={response.status_code}")
        return False
    data = response.json()
    content = data["choices"][0]["message"]["content"]
    parsed = content if isinstance(content, dict) else json.loads(str(content))
    ok = bool(parsed.get("ok"))
    print(f"bailian: {'ok' if ok else 'unexpected-response'} model={settings.aliyun_bailian_text_model}")
    return ok


async def verify_realtime() -> bool:
    settings = get_settings()
    if not settings.bailian_api_key:
        print("realtime: skipped, DASHSCOPE_API_KEY or ALIYUN_BAILIAN_API_KEY is not set")
        return False
    audio_base64 = __import__("base64").b64encode(b"\x00\x00" * 16000).decode("ascii")
    events = await BailianRealtimeClient().single_turn(audio_base64)
    event_types = {str(event.get("type")) for event in events}
    ok = "session.created" in event_types and ("response.done" in event_types or "response.audio.done" in event_types)
    print(f"realtime: {'ok' if ok else 'unexpected-response'} model={settings.aliyun_bailian_realtime_model} events={len(events)}")
    return ok


def verify_oss() -> bool:
    settings = get_settings()
    if not (settings.aliyun_oss_endpoint and settings.aliyun_oss_bucket and settings.aliyun_oss_access_key_id and settings.aliyun_oss_access_key_secret):
        print("oss: skipped, OSS endpoint/bucket/access key env vars are not all set")
        return False
    result = StorageService().save_bytes(content=b"fluentpal external storage verification", suffix=".txt")
    ok = result["provider"] == "oss" and result["signed_url"].startswith("http")
    print(f"oss: {'ok' if ok else 'unexpected-response'}")
    return ok


async def main() -> int:
    parser = argparse.ArgumentParser(description="Verify external FluentPal providers without printing secrets.")
    parser.add_argument("--target", choices=["all", "bailian", "realtime", "oss"], default="all")
    args = parser.parse_args()

    checks: list[bool] = []
    if args.target in {"all", "bailian"}:
        checks.append(await verify_bailian())
    if args.target in {"all", "realtime"}:
        checks.append(await verify_realtime())
    if args.target in {"all", "oss"}:
        checks.append(verify_oss())
    return 0 if checks and all(checks) else 2


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
