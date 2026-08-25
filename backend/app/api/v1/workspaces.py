# backend/app/api/v1/workspaces.py
import uuid

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, WorkspaceMembership
from app.core.exceptions import Forbidden, NotFound
from app.core.rbac import ensure_role
from app.models.audit_log import AuditLog
from app.models.enums import WorkspaceRole
from app.models.membership import Membership
from app.schemas.workspace import (
    AuditLogRead,
    MembershipRead,
    RoleUpdate,
    WorkspaceCreate,
    WorkspaceDetailRead,
    WorkspaceMemberRead,
)
from app.services.audit_service import record as audit_record
from app.services.workspace_service import (
    create_workspace_with_seed,
    get_workspace_detail,
    list_user_workspaces,
    list_workspace_members,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceDetailRead, status_code=201)
async def create_workspace(
    db: DbSession, current_user: CurrentUser, data: WorkspaceCreate
) -> WorkspaceDetailRead:
    workspace = await create_workspace_with_seed(db, current_user, data.name)
    return WorkspaceDetailRead.model_validate(workspace)


@router.get("", response_model=list[MembershipRead])
async def list_my_workspaces(db: DbSession, current_user: CurrentUser) -> list[MembershipRead]:
    memberships = await list_user_workspaces(db, current_user.id)
    return [MembershipRead.model_validate(m) for m in memberships]


@router.get("/{workspace_id}/members", response_model=list[WorkspaceMemberRead])
async def list_members(db: DbSession, membership: WorkspaceMembership) -> list[WorkspaceMemberRead]:
    members = await list_workspace_members(db, membership.workspace_id)
    return [WorkspaceMemberRead.model_validate(m) for m in members]


@router.patch("/{workspace_id}/members/{user_id}", response_model=WorkspaceMemberRead)
async def update_member_role(
    db: DbSession,
    membership: WorkspaceMembership,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    data: RoleUpdate,
) -> WorkspaceMemberRead:
    actor = ensure_role(membership, WorkspaceRole.ADMIN)
    if data.role == WorkspaceRole.OWNER and actor.role != WorkspaceRole.OWNER:
        raise Forbidden("only an owner can grant the owner role")
    target = await db.scalar(
        select(Membership).where(Membership.workspace_id == workspace_id, Membership.user_id == user_id)
    )
    if target is None:
        raise NotFound("member not found")
    if target.role == WorkspaceRole.OWNER:
        raise Forbidden("the owner role cannot be changed by this endpoint")
    old_role = target.role
    target.role = data.role
    await audit_record(db, actor.user_id, "member.role_changed", "membership", workspace_id=workspace_id, target_id=user_id, detail=f"{old_role} -> {data.role}")
    await db.commit()
    await db.refresh(target)
    return WorkspaceMemberRead.model_validate(target)


@router.delete("/{workspace_id}", status_code=204)
async def delete_workspace(
    db: DbSession,
    membership: WorkspaceMembership,
    workspace_id: uuid.UUID,
) -> None:
    ensure_role(membership, WorkspaceRole.OWNER)
    from app.models.workspace import Workspace

    ws = await db.scalar(select(Workspace).where(Workspace.id == workspace_id))
    if ws is None:
        raise NotFound("workspace not found")
    # audit row first with workspace_id intact; SET NULL keeps it after delete
    await audit_record(db, membership.user_id, "workspace.deleted", "workspace", workspace_id=workspace_id, target_id=workspace_id, detail=f"name={ws.name}")
    await db.refresh(membership.workspace)
    await db.delete(ws)
    await db.commit()


@router.get("/{workspace_id}/audit-log", response_model=list[AuditLogRead])
async def get_audit_log(
    db: DbSession,
    membership: WorkspaceMembership,
    workspace_id: uuid.UUID,
) -> list[AuditLogRead]:
    rows = await db.scalars(
        select(AuditLog)
        .where(AuditLog.workspace_id == workspace_id)
        .order_by(AuditLog.created_at.desc())
        .limit(100)
    )
    return [AuditLogRead.model_validate(r) for r in rows.all()]


@router.get("/{workspace_id}", response_model=WorkspaceDetailRead)
async def get_workspace(db: DbSession, membership: WorkspaceMembership) -> WorkspaceDetailRead:
    workspace = await get_workspace_detail(db, membership.workspace_id)
    return WorkspaceDetailRead.model_validate(workspace)