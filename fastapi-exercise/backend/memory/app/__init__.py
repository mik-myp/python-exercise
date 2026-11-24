from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, load_settings
from app.errors import register_exception_handlers
from app.routers import auth, entries, health
from app.store import MemoryStore


def create_app(
    settings: Settings | None = None,
    store: MemoryStore | None = None,
) -> FastAPI:
    """创建并装配 Memory v1 应用实例。"""
    resolved_settings = settings or load_settings()
    resolved_store = store or MemoryStore()

    app = FastAPI(title="Memory v1", version="0.1.0")
    app.state.settings = resolved_settings
    app.state.store = resolved_store

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved_settings.cors_allowed_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(entries.router)
    return app
