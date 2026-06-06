from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from backend.app.core.event_loop import configure_windows_event_loop_policy

# psycopg's async driver rejects the Windows-default ProactorEventLoop, so the
# documented ``uvicorn backend.app.main:app`` command crashes at startup when
# DATABASE_URL points at PostgreSQL. Select the selector loop policy before any
# event loop is created via the shared helper, which no-ops on non-Windows.
configure_windows_event_loop_policy()

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from backend.app.api.v1.routes import api_router, ws_router  # noqa: E402
from backend.app.core.config import get_settings  # noqa: E402
from backend.app.db.session import AsyncSessionLocal, init_database  # noqa: E402
from backend.app.services.rate_limit import RateLimiter  # noqa: E402
from backend.app.services.seed import seed_database  # noqa: E402


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Run startup bootstrap through the lifespan protocol.

    FastAPI deprecated ``@app.on_event("startup")`` in favor of lifespan
    handlers, so database init and seeding live here.
    """
    await init_database()
    async with AsyncSessionLocal() as db:
        await seed_database(db)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=_lifespan)
    rate_limiter = RateLimiter(settings.redis_url, settings.rate_limit_per_minute)
    storage_root = Path(settings.storage_root)
    storage_root.mkdir(parents=True, exist_ok=True)
    app.mount("/local-assets", StaticFiles(directory=storage_root), name="local-assets")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    app.include_router(ws_router)

    @app.middleware("http")
    async def rate_limit(request: Request, call_next: Any) -> Any:
        if request.url.path == "/health" or request.url.path.startswith("/local-assets"):
            return await call_next(request)
        client_host = request.client.host if request.client else "unknown"
        if not rate_limiter.allow(f"{client_host}:{request.url.path}"):
            return JSONResponse(status_code=429, content={"code": 429, "message": "rate_limited", "data": None})
        return await call_next(request)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "fluentpal-backend"}

    return app


app = create_app()
