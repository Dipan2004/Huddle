# backend/app/api/deps.py
import uuid
from typing import Annotated

from fastapi import Cookie, Depends, Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.core.exceptions import NotAMember, NotAuthenticated
from app.core.rbac import ensure_role
from app.core.security import decode_access_token
from app.db.session import get_db
from app.integrations.resend_client import EmailSender, get_email_sender
from app.models.enums import WorkspaceRole
from app.models.membership import Membership
from app.models.user import User

settings = get_settings()

DbSession = Annotated[AsyncSession, Depends(get_db)]
EmailSenderDep = Annotated[EmailSender, Depends(get_email_sender)]


async def get_current_user(
    db: DbSession,
    session_cookie: Annotated[str | None, Cookie(alias=settings.cookie_name)] = None,
) -> User:
    raw_token = session_cookie
    if raw_token is None:
        raise NotAuthenticated("no active session")

    user_id = decode_access_token(raw_token)
    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        raise NotAuthenticated("session no longer valid")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_workspace_membership(
    db: DbSession,
    current_user: CurrentUser,
    workspace_id: Annotated[uuid.UUID, Path()],
) -> Membership:
    membership = await db.scalar(
        select(Membership)
        .options(selectinload(Membership.workspace))
        .where(Membership.user_id == current_user.id, Membership.workspace_id == workspace_id)
    )
    if membership is None:
        raise NotAMember("not a member of this workspace")
    return membership


WorkspaceMembership = Annotated[Membership, Depends(get_workspace_membership)]


def require_role(minimum: WorkspaceRole):
    async def _dependency(membership: WorkspaceMembership) -> Membership:
        return ensure_role(membership, minimum)

    return _dependency