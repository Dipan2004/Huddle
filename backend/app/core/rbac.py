# backend/app/core/rbac.py
from app.core.exceptions import InsufficientRole
from app.models.enums import WorkspaceRole
from app.models.membership import Membership

_ROLE_RANK: dict[WorkspaceRole, int] = {
    WorkspaceRole.MEMBER: 0,
    WorkspaceRole.ADMIN: 1,
    WorkspaceRole.OWNER: 2,
}


def role_at_least(role: WorkspaceRole, minimum: WorkspaceRole) -> bool:
    return _ROLE_RANK[role] >= _ROLE_RANK[minimum]


def ensure_role(membership: Membership, minimum: WorkspaceRole) -> Membership:
    if not role_at_least(membership.role, minimum):
        raise InsufficientRole(f"requires role '{minimum}' or higher, has '{membership.role}'")
    return membership