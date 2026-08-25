# backend/app/sockets/chat_events.py
import uuid
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.security import decode_access_token
from app.db.session import async_session_factory
from app.models.channel import Channel
from app.models.membership import Membership
from app.models.message import Message
from app.models.user import User
from app.sockets.manager import sio


async def _authenticate(environ) -> User | None:
    cookie = environ.get("HTTP_COOKIE", "") if isinstance(environ, dict) else ""
    token = None
    for part in cookie.split(";"):
        part = part.strip()
        if part.startswith("huddle_session="):
            token = part.split("=", 1)[1]
            break
    if token is None:
        query = environ.get("QUERY_STRING", "") if isinstance(environ, dict) else ""
        for kv in query.split("&"):
            if kv.startswith("token="):
                token = kv.split("=", 1)[1]
                break
    if token is None:
        return None
    try:
        user_id = decode_access_token(token)
    except Exception:
        return None
    async with async_session_factory() as session:
        user = await session.scalar(select(User).where(User.id == user_id))
        return user


@sio.event
async def connect(sid, environ, auth):
    user = await _authenticate(environ)
    if user is None and isinstance(auth, dict) and auth.get("token"):
        try:
            user_id = decode_access_token(auth["token"])
            async with async_session_factory() as session:
                user = await session.scalar(select(User).where(User.id == user_id))
        except Exception:
            user = None
    if user is None:
        return False
    await sio.save_session(sid, {"user_id": str(user.id)})
    await sio.emit("connected", {"user_id": str(user.id)}, to=sid)


@sio.event
async def disconnect(sid):
    pass


@sio.on("join_channel")
async def join_channel(sid, data):
    session_data = await sio.get_session(sid)
    user_id = session_data.get("user_id") if session_data else None
    if not user_id:
        return {"error": "not authenticated"}
    channel_id = data.get("channel_id")
    workspace_id = data.get("workspace_id")
    if not channel_id:
        return {"error": "channel_id required"}
    try:
        cid = uuid.UUID(channel_id)
        wid = uuid.UUID(workspace_id) if workspace_id else None
    except Exception:
        return {"error": "invalid id"}
    async with async_session_factory() as session:
        if wid:
            mem = await session.scalar(select(Membership).where(Membership.user_id == uuid.UUID(user_id), Membership.workspace_id == wid))
            if mem is None:
                return {"error": "not a member"}
        ch = await session.scalar(select(Channel).where(Channel.id == cid))
        if ch is None:
            return {"error": "channel not found"}
        if wid and ch.workspace_id != wid:
            return {"error": "workspace mismatch"}
    await sio.enter_room(sid, f"channel:{channel_id}")
    return {"ok": True}


@sio.on("leave_channel")
async def leave_channel(sid, data):
    channel_id = data.get("channel_id", "")
    await sio.leave_room(sid, f"channel:{channel_id}")
    return {"ok": True}


@sio.on("send_message")
async def send_message(sid, data):
    session_data = await sio.get_session(sid)
    user_id = session_data.get("user_id") if session_data else None
    if not user_id:
        return {"error": "not authenticated"}
    channel_id = data.get("channel_id")
    content = (data.get("content") or "").strip()
    if not channel_id or not content:
        return {"error": "channel_id and content required"}
    if len(content) > 4000:
        return {"error": "message too long"}
    try:
        cid = uuid.UUID(channel_id)
        uid = uuid.UUID(user_id)
    except Exception:
        return {"error": "invalid id"}
    async with async_session_factory() as session:
        ch = await session.scalar(select(Channel).where(Channel.id == cid))
        if ch is None:
            return {"error": "channel not found"}
        mem = await session.scalar(select(Membership).where(Membership.user_id == uid, Membership.workspace_id == ch.workspace_id))
        if mem is None:
            return {"error": "not a member of workspace"}
        now = datetime.now(UTC)
        msg = Message(channel_id=cid, user_id=uid, content=content, created_at=now, updated_at=now)
        session.add(msg)
        await session.commit()
        await session.refresh(msg)
        payload = {"id": str(msg.id), "channel_id": str(msg.channel_id), "user_id": str(msg.user_id), "content": msg.content, "created_at": msg.created_at.isoformat()}
        await sio.emit("new_message", payload, room=f"channel:{channel_id}")
        return {"ok": True, "message": payload}
