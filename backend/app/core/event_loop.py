import asyncio
import sys


def configure_windows_event_loop_policy() -> None:
    if sys.platform != "win32":
        return

    policy_factory = getattr(asyncio, "WindowsSelectorEventLoopPolicy", None)
    if policy_factory is not None:
        asyncio.set_event_loop_policy(policy_factory())


def assert_compatible_event_loop() -> None:
    """Fail fast when the running loop cannot drive async psycopg.

    The Windows ``ProactorEventLoop`` lacks the ``add_reader``/``add_writer``
    APIs async psycopg requires, so every database call would fail. This
    happens when an entry point (for example the ``uvicorn`` console script)
    creates the event loop before the application import can apply the
    selector policy. Raising one actionable error here beats the connection
    traceback that would otherwise surface mid-startup or be swallowed by
    logging reconfiguration.
    """
    if sys.platform != "win32":
        return

    loop = asyncio.get_running_loop()
    if type(loop).__name__ != "ProactorEventLoop":
        return

    raise RuntimeError(
        "the backend event loop is the Windows ProactorEventLoop, which async psycopg does not support; "
        "start the backend from the repository root with 'python -m uvicorn backend.app.main:app' "
        "so the selector event-loop policy is applied before the loop is created"
    )
