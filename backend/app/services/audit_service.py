# backend/app/services/audit_service.py
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


async def record(session: AsyncSession, actor_id: uuid.UUID, action: str, target_type: str, workspace_id: uuid.UUID | None = None, target_id: uuid.UUID | None = None, detail: str | None = None) -> AuditLog:
    entry = AuditLog(workspace_id=workspace_id, actor_id=actor_id, action=action, target_type=target_type, target_id=target_id, detail=detail)
    session.add(entry)
    await session.flush()
    return entry


async def list_for_workspace(session: AsyncSession, workspace_id: uuid.UUID, limit: int = 100):
    rows = await session.scalars(
        select(AuditLog)
        .where(AuditLog.workspace_id == workspace_id)
        .order_by(AuditLog.created_at.desc())
        .limit(min(limit, 500))
    )
    return list(rows.all())
