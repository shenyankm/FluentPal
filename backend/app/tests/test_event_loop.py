import asyncio
import sys
from pathlib import Path

import pytest
from backend.app.core.event_loop import configure_windows_event_loop_policy
from uvicorn.main import _external_sys_path


def test_configures_windows_selector_event_loop_policy(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []
    policy = object()

    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setattr(asyncio, "WindowsSelectorEventLoopPolicy", lambda: policy, raising=False)
    monkeypatch.setattr(asyncio, "set_event_loop_policy", lambda next_policy: calls.append(next_policy))

    configure_windows_event_loop_policy()

    assert calls == [policy]


def test_skips_event_loop_policy_on_non_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []

    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr(asyncio, "set_event_loop_policy", lambda next_policy: calls.append(next_policy))

    configure_windows_event_loop_policy()

    assert calls == []


def test_uvicorn_shim_removes_repo_root_from_delegate_path() -> None:
    repo_root = Path(sys.path[0]).resolve()
    paths = _external_sys_path(repo_root)

    assert sys.path[0] not in paths
