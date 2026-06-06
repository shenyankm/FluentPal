import asyncio
import sys
from pathlib import Path

import pytest
from backend.app.core.event_loop import assert_compatible_event_loop, configure_windows_event_loop_policy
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


def test_assert_compatible_event_loop_rejects_windows_proactor(monkeypatch: pytest.MonkeyPatch) -> None:
    class ProactorEventLoop:
        pass

    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setattr(asyncio, "get_running_loop", lambda: ProactorEventLoop())

    with pytest.raises(RuntimeError, match="python -m uvicorn backend.app.main:app"):
        assert_compatible_event_loop()


def test_assert_compatible_event_loop_accepts_windows_selector(monkeypatch: pytest.MonkeyPatch) -> None:
    class SelectorEventLoop:
        pass

    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setattr(asyncio, "get_running_loop", lambda: SelectorEventLoop())

    assert_compatible_event_loop()


def test_assert_compatible_event_loop_skips_non_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []

    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr(asyncio, "get_running_loop", lambda: calls.append(object()))

    assert_compatible_event_loop()

    assert calls == []


def test_uvicorn_shim_removes_repo_root_from_delegate_path() -> None:
    repo_root = Path(sys.path[0]).resolve()
    paths = _external_sys_path(repo_root)

    assert sys.path[0] not in paths


def test_entrypoints_reuse_single_shared_policy_helper() -> None:
    import backend.app.core.event_loop as event_loop_module
    import backend.app.db.session as session_module
    import backend.app.main as main_module

    # Both startup surfaces (the ``uvicorn backend.app.main:app`` entry point and
    # the DB session import path) must bind the one shared helper, so there is a
    # single Windows event-loop policy implementation rather than an inline copy.
    shared_helper = event_loop_module.configure_windows_event_loop_policy
    assert main_module.configure_windows_event_loop_policy is shared_helper
    assert session_module.configure_windows_event_loop_policy is shared_helper
