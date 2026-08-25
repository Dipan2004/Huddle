# backend/app/main.py
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

import socketio

from app.api.v1.auth import router as auth_router
from app.api.v1.boards import router as boards_router
from app.api.v1.channels import router as channels_router
from app.api.v1.files import router as files_router
from app.api.v1.github import router as github_router, webhook_router
from app.api.v1.messages import router as messages_router
from app.api.v1.search import router as search_router
from app.api.v1.workspaces import router as workspaces_router
from app.config import get_settings
from app.core.exceptions import DomainError
from app.core.rate_limit import limiter
from app.db.session import engine
from app.sockets.manager import sio

import app.sockets.chat_events  # noqa: F401
import app.sockets.presence  # noqa: F401

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="Huddle API", version="0.1.0", lifespan=lifespan)

    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
        return JSONResponse(status_code=429, content={"detail": "too many requests, slow down"})

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(workspaces_router, prefix="/api/v1")
    app.include_router(channels_router, prefix="/api/v1")
    app.include_router(messages_router, prefix="/api/v1")
    app.include_router(boards_router, prefix="/api/v1")
    app.include_router(files_router, prefix="/api/v1")
    app.include_router(search_router, prefix="/api/v1")
    app.include_router(github_router, prefix="/api/v1")
    app.include_router(webhook_router, prefix="/api/v1")

    return app


from app.integrations.sentry_client import init_sentry  # noqa: E402

_sentry_ready = init_sentry()


fastapi_app = create_app()
app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)