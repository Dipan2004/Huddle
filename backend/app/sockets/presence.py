# backend/app/sockets/presence.py
from app.sockets.manager import sio


@sio.on("typing")
async def typing(sid, data):
    session = await sio.get_session(sid)
    user_id = session.get("user_id") if session else None
    channel_id = data.get("channel_id")
    is_typing = data.get("typing", True)
    if not channel_id or not user_id:
        return
    await sio.emit("typing", {"channel_id": channel_id, "user_id": user_id, "typing": bool(is_typing)}, room=f"channel:{channel_id}", skip_sid=sid)
