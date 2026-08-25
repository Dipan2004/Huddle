# backend/app/api/v1/github.py
import hashlib
import hmac
import json
import uuid

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, Field

from app.api.deps import DbSession, WorkspaceMembership
from app.config import get_settings
from app.core.exceptions import Forbidden
from app.integrations.github_client import get_github_client

router = APIRouter(prefix="/workspaces/{workspace_id}/github", tags=["github"])
webhook_router = APIRouter(prefix="/webhooks", tags=["github"])

settings = get_settings()


class ConnectRequest(BaseModel):
    installation_id: int = Field(ge=1)
    repo_full_name: str = Field(min_length=3, max_length=255, pattern=r"^[\w.\-]+/[\w.\-]+$")
    default_branch: str = Field(default="main", max_length=255)


class ConnectResponse(BaseModel):
    workspace_id: uuid.UUID
    installation_id: int
    repo_full_name: str
    default_branch: str


@router.post("/connect", response_model=ConnectResponse)
async def connect(db: DbSession, membership: WorkspaceMembership, workspace_id: uuid.UUID, data: ConnectRequest) -> ConnectResponse:
    from app.services.github_service import connect_repo

    conn = await connect_repo(db, workspace_id, data.installation_id, data.repo_full_name, data.default_branch)
    return ConnectResponse(workspace_id=conn.workspace_id, installation_id=conn.installation_id, repo_full_name=conn.repo_full_name, default_branch=conn.default_branch)


@router.get("")
async def connection_status(db: DbSession, membership: WorkspaceMembership, workspace_id: uuid.UUID):
    from app.services.github_service import branch_status, get_connection, progress_percent

    conn = await get_connection(db, workspace_id)
    if conn is None:
        return {"connected": False}
    _, branches = await branch_status(db, get_github_client(), workspace_id)
    progress = await progress_percent(db, workspace_id)
    return {
        "connected": True,
        "repo_full_name": conn.repo_full_name,
        "default_branch": conn.default_branch,
        "branches": [{"name": b.name, "sha": b.sha[:10], "committed_at": b.committed_at} for b in branches],
        "progress": progress,
    }


@router.delete("", status_code=204)
async def disconnect(db: DbSession, membership: WorkspaceMembership, workspace_id: uuid.UUID) -> None:
    if membership.role not in ("owner", "admin"):
        raise Forbidden("only admins can disconnect the repo")
    from app.services.github_service import disconnect_repo

    await disconnect_repo(db, workspace_id)


class PrdUploadRequest(BaseModel):
    markdown: str | None = Field(default=None, max_length=200_000)


@router.post("/prd-upload")
async def prd_upload(db: DbSession, membership: WorkspaceMembership, workspace_id: uuid.UUID, data: PrdUploadRequest | None = None) -> dict:
    from app.services.github_service import upload_prd

    markdown = data.markdown if data else None
    _, sha = await upload_prd(db, get_github_client(), workspace_id, markdown, membership)
    return {"committed_sha": sha}


def _verify_signature(payload: bytes, signature_header: str | None) -> bool:
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    mac = hmac.new(settings.github_webhook_secret.encode(), payload, hashlib.sha256)
    expected = f"sha256={mac.hexdigest()}"
    return hmac.compare_digest(expected, signature_header)


@webhook_router.post("/github")
async def github_webhook(request: Request, x_hub_signature_256: str | None = Header(default=None), x_github_event: str | None = Header(default=None)) -> dict:
    payload = await request.body()
    if not _verify_signature(payload, x_hub_signature_256):
        raise Forbidden("invalid webhook signature")

    event = json.loads(payload or b"{}")
    if x_github_event == "push":
        repo = (event.get("repository") or {}).get("full_name", "")
        ref = event.get("ref", "")
        commits = [c.get("message", "") for c in event.get("commits", [])]
        default_branch = (event.get("repository") or {}).get("default_branch") or "main"
        from app.workers.github_tasks import process_push

        process_push.delay(repo_full_name=repo, branch_ref=ref, commit_messages=commits, default_branch=default_branch)
        return {"queued": True}
    if x_github_event == "pull_request":
        action = event.get("action")
        if action in ("opened", "synchronize", "reopened"):
            repo = (event.get("repository") or {}).get("full_name", "")
            pr = event.get("pull_request") or {}
            branch_ref = f"refs/heads/{(pr.get('head') or {}).get('ref', '')}"
            title = pr.get("title", "")
            default_branch = (event.get("repository") or {}).get("default_branch", "main")
            from app.workers.github_tasks import process_push

            process_push.delay(repo_full_name=repo, branch_ref=branch_ref, commit_messages=[title], default_branch=default_branch)
            return {"queued": True}
    return {"ignored": True}
