# backend/app/services/github_service.py
import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import Forbidden, NotFound
from app.integrations.github_client import GithubClient
from app.models.board import Board, BoardColumn, Card
from app.models.enums import BoardColumnKey
from app.models.github import GithubConnection
from app.models.membership import Membership

_TASK_ID_RE = re.compile(r"(?<![A-Za-z])[A-Za-z]{2,8}-\d{1,6}(?![A-Za-z0-9])")


async def connect_repo(session: AsyncSession, workspace_id: uuid.UUID, installation_id: int, repo_full_name: str, default_branch: str) -> GithubConnection:
    existing = await session.scalar(select(GithubConnection).where(GithubConnection.workspace_id == workspace_id))
    if existing:
        existing.installation_id = installation_id
        existing.repo_full_name = repo_full_name
        existing.default_branch = default_branch or "main"
        await session.commit()
        await session.refresh(existing)
        return existing
    conn = GithubConnection(workspace_id=workspace_id, installation_id=installation_id, repo_full_name=repo_full_name, default_branch=default_branch or "main")
    session.add(conn)
    await session.commit()
    await session.refresh(conn)
    return conn


async def get_connection(session: AsyncSession, workspace_id: uuid.UUID) -> GithubConnection | None:
    return await session.scalar(select(GithubConnection).where(GithubConnection.workspace_id == workspace_id))


async def disconnect_repo(session: AsyncSession, workspace_id: uuid.UUID) -> None:
    conn = await get_connection(session, workspace_id)
    if conn is None:
        raise NotFound("no github connection for this workspace")
    await session.delete(conn)
    await session.commit()


def parse_task_ids(*texts: str | None) -> set[str]:
    """Extract checkpoint task IDs like TH-14 from commit messages / branch names."""
    out: set[str] = set()
    for t in texts:
        if not t:
            continue
        for m in _TASK_ID_RE.finditer(t):
            out.add(m.group(0).upper())
    return out


async def move_cards_for_task_ids(session: AsyncSession, workspace_id: uuid.UUID, task_ids: set[str], target: BoardColumnKey) -> list[str]:
    """Move matching cards to the target column, compacting positions (same two-step
    shift discipline as board_service). Returns moved card titles."""
    if not task_ids:
        return []
    moved: list[str] = []
    boards = (await session.scalars(select(Board).where(Board.workspace_id == workspace_id))).all()
    for board in boards:
        columns = {
            col.key: col
            for col in (
                await session.scalars(select(BoardColumn).where(BoardColumn.board_id == board.id))
            ).all()
        }
        done_col = columns.get(target)
        if done_col is None:
            continue
        cards = (
            await session.scalars(
                select(Card).where(
                    Card.board_id == board.id,
                    Card.card_key.in_(task_ids),
                    Card.column_id != done_col.id,
                )
            )
        ).all()
        for card in cards:
            old_col = card.column_id
            old_pos = card.position
            # close gap at source
            from sqlalchemy import update

            await session.execute(update(Card).where(Card.column_id == old_col, Card.position > old_pos).values(position=Card.position + 1000))
            await session.execute(update(Card).where(Card.column_id == old_col, Card.position > old_pos + 1000).values(position=Card.position - 1001))
            # append at end of target column
            from sqlalchemy import func

            max_pos = await session.scalar(select(func.max(Card.position)).where(Card.column_id == done_col.id))
            card.column_id = done_col.id
            card.position = (max_pos if max_pos is not None else -1) + 1
            moved.append(card.title)
    if moved:
        await session.commit()
    return moved


async def handle_push_event(session: AsyncSession, gh: GithubClient, repo_full_name: str, branch_ref: str, commit_messages: list[str], default_branch: str) -> dict:
    """Webhook push handler: parse task IDs from commits+branch; pushes to the
    default branch move referenced cards to Done (PRD §5.7 checkpoint sync)."""
    conn = await session.scalar(select(GithubConnection).where(GithubConnection.repo_full_name == repo_full_name))
    if conn is None:
        return {"matched_workspace": False}
    branch = branch_ref.removeprefix("refs/heads/")
    ids = parse_task_ids(branch, *commit_messages)
    if not ids:
        return {"matched_workspace": True, "task_ids": [], "moved": []}
    target = BoardColumnKey.DONE if branch == default_branch else BoardColumnKey.IN_PROGRESS
    moved = await move_cards_for_task_ids(session, conn.workspace_id, ids, target)
    return {"matched_workspace": True, "task_ids": sorted(ids), "moved": moved}


async def generate_prd_markdown(session: AsyncSession, workspace_id: uuid.UUID) -> str:
    """Auto-generated PRD.md body: progress = % of kanban cards Done (PRD §5.7)."""
    total = 0
    done = 0
    lines: list[str] = []
    boards = (await session.scalars(select(Board).where(Board.workspace_id == workspace_id))).all()
    for board in boards:
        cols = {c.id: c for c in (await session.scalars(select(BoardColumn).where(BoardColumn.board_id == board.id))).all()}
        cards = (await session.scalars(select(Card).where(Card.board_id == board.id))).all()
        total += len(cards)
        for card in cards:
            col = cols.get(card.column_id)
            mark = "x" if col and col.key == BoardColumnKey.DONE else " "
            lines.append(f"- [{mark}] {card.card_key or ''} {card.title}".rstrip())
            if col and col.key == BoardColumnKey.DONE:
                done += 1
    pct = round(100 * done / total) if total else 0
    header = f"# Workspace PRD\n\nProgress: {done}/{total} cards done ({pct}%)\n"
    return header + ("\n\n## Tasks\n" + "\n".join(lines) if lines else "")


async def upload_prd(session: AsyncSession, gh: GithubClient, workspace_id: uuid.UUID, markdown: str | None, actor_membership: Membership) -> tuple[GithubConnection, str]:
    ensure_admin = actor_membership.role in ("owner", "admin")
    if not ensure_admin:
        raise Forbidden("only admins can push the PRD")
    conn = await get_connection(session, workspace_id)
    if conn is None:
        raise NotFound("connect a github repo first")
    content = markdown if markdown is not None else await generate_prd_markdown(session, workspace_id)
    sha = gh.commit_file(conn.installation_id, conn.repo_full_name, "docs/PRD.md", content, f"PRD sync ({conn.default_branch})", conn.default_branch)
    return conn, sha


async def branch_status(session: AsyncSession, gh: GithubClient, workspace_id: uuid.UUID) -> tuple[GithubConnection, list]:
    conn = await get_connection(session, workspace_id)
    if conn is None:
        raise NotFound("no github connection for this workspace")
    branches = gh.list_branch_status(conn.installation_id, conn.repo_full_name)
    return conn, branches


async def progress_percent(session: AsyncSession, workspace_id: uuid.UUID) -> dict:
    total = 0
    done = 0
    boards = (await session.scalars(select(Board).where(Board.workspace_id == workspace_id))).all()
    for board in boards:
        cols = {c.id: c for c in (await session.scalars(select(BoardColumn).where(BoardColumn.board_id == board.id))).all()}
        for card in (await session.scalars(select(Card).where(Card.board_id == board.id))).all():
            total += 1
            col = cols.get(card.column_id)
            if col and col.key == BoardColumnKey.DONE:
                done += 1
    pct = round(100 * done / total) if total else 0
    return {"total": total, "done": done, "percent": pct}
