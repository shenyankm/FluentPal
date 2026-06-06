import importlib
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

from backend.app.core.event_loop import configure_windows_event_loop_policy


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _is_repo_path(path_entry: str, repo_root: Path) -> bool:
    try:
        path = Path(path_entry or ".").resolve()
    except OSError:
        return False
    return path == repo_root


def _external_sys_path(repo_root: Path) -> list[str]:
    return [path for path in sys.path if not _is_repo_path(path, repo_root)]


def _load_real_uvicorn_main() -> Callable[..., Any]:
    repo_root = _repo_root()
    original_path = sys.path[:]
    local_modules = {
        name: module
        for name, module in list(sys.modules.items())
        if name == "uvicorn" or name.startswith("uvicorn.")
    }
    for name in local_modules:
        sys.modules.pop(name, None)
    sys.path = _external_sys_path(repo_root)
    try:
        return cast(Callable[..., Any], importlib.import_module("uvicorn.main").main)
    finally:
        sys.path = original_path


def main(*args: Any, **kwargs: Any) -> Any:
    configure_windows_event_loop_policy()
    return _load_real_uvicorn_main()(*args, **kwargs)
