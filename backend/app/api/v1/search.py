# backend/app/api/v1/search.py
import uuid

from fastapi import APIRouter, Query

from app.api.deps import DbSession, WorkspaceMembership
from app.schemas.board import CardRead
from app.schemas.message import MessageRead
from app.services.search_service import search_workspace

router = APIRouter(prefix="/workspaces/{workspace_id}/search", tags=["search"])


@router.get("")
async def search(db: DbSession, membership: WorkspaceMembership, workspace_id: uuid.UUID, q: str = Query(min_length=1, max_length=200), limit: int = Query(default=20, ge=1, le=50)):
    result = await search_workspace(db, membership.workspace_id, membership.user_id, q, limit)
    return {
        "query": result["query"],
        "messages": [MessageRead.model_validate(m).model_dump(mode="json") for m in result["messages"]],
        "cards": [
            {
                "id": str(c.id),
                "board_id": str(c.board_id),
                "column_id": str(c.column_id),
                "title": c.title,
                "description": c.description,
                "assignee_id": str(c.assignee_id) if c.assignee_id else None,
                "due_date": c.due_date.isoformat() if c.due_date else None,
                "position": c.position,
            }
            for c in result["cards"]
        ],
    }
