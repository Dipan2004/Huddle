# backend/app/core/rate_limit.py
import threading
from functools import lru_cache
from urllib.parse import urlparse

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings

settings = get_settings()


@lru_cache
def _redis_alive(host: str, port: int, timeout: float = 2.0) -> bool:
    """True only if something speaking RESP is on (host, port): TCP dial + inline
    PING expecting '+PONG'. Hard wall-clock deadline via daemon thread join — a
    wedged DNS/socket can delay this import by at most `timeout` seconds, never
    hang it. The orphaned daemon thread dies on its own socket timeout; probes
    run at import time only (lru_cache), so no per-request thread churn.
    Note: result is cached per-process by design — one stable storage decision
    per interpreter lifetime."""
    import socket

    outcome = {"ok": False}

    def _attempt() -> bool:
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError:
            return False
        for _fam, _typ, _proto, _canon, sa in infos:
            s = socket.socket(_fam, socket.SOCK_STREAM)
            s.settimeout(timeout)
            try:
                s.connect(sa)
                s.sendall(b"PING\r\n")
                data = s.recv(16)
                if data[:1] == b"+":  # +PONG
                    return True
            except OSError:
                continue
            finally:
                s.close()
        return False

    def runner() -> None:
        try:
            outcome["ok"] = _attempt()
        except Exception:
            pass

    t = threading.Thread(target=runner, daemon=True)
    t.start()
    t.join(timeout + 2.0)
    return outcome["ok"]


def _storage_uri() -> str:
    raw = str(settings.redis_url)
    if raw.startswith("memory://"):
        return raw
    if settings.is_production:
        return raw
    parsed = urlparse(raw)
    if _redis_alive(parsed.hostname or "localhost", parsed.port or 6379):
        return raw
    return "memory://"


limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=_storage_uri(),
    strategy="fixed-window",
)

AUTH_RATE_LIMIT = "10/minute"
MAGIC_LINK_RATE_LIMIT = "5/minute"
MESSAGE_RATE_LIMIT = "30/minute"