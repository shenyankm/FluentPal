from fastapi import APIRouter

from backend.app.api.v1 import admin, auth, learning, practice, scenarios, ws

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(scenarios.router)
api_router.include_router(practice.router)
api_router.include_router(learning.router)
api_router.include_router(admin.router)

ws_router = APIRouter()
ws_router.include_router(ws.router)
