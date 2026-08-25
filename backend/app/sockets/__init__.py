# backend/app/sockets/__init__.py
from app.sockets import chat_events, presence  # noqa: F401
from app.sockets.manager import sio
