# backend/app/sockets/manager.py
import socketio

from app.config import get_settings
from app.core.rate_limit import _redis_alive

settings = get_settings()


def _get_manager():
    if settings.is_production:
        return socketio.AsyncRedisManager(str(settings.redis_url))
    from urllib.parse import urlparse

    parsed = urlparse(str(settings.redis_url))
    if _redis_alive(parsed.hostname or "localhost", parsed.port or 6379):
        return socketio.AsyncRedisManager(str(settings.redis_url))
    return None


_mgr = _get_manager()

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=[settings.frontend_url],
    client_manager=_mgr,  # type: ignore[arg-type]
    logger=False,
    engineio_logger=False,
)

socket_app = socketio.ASGIApp(sio, socketio_path="socket.io")
