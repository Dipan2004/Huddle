# backend/app/workers/github_tasks.py
import asyncio
import logging
import threading

from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def _run(coro):
    """Execute a coroutine from sync Celery context. In prod workers there is no
    running loop → asyncio.run directly. Under eager mode inside the ASGI process
    a loop IS running → isolate on a helper thread with its own loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    out: dict = {}

    def runner() -> None:
        try:
            out["result"] = asyncio.run(coro)
        except Exception as exc:  # surface into caller
            out["error"] = exc

    t = threading.Thread(target=runner, daemon=True)
    t.start()
    t.join()
    if "error" in out:
        raise out["error"]
    return out["result"]


@celery_app.task(name="github.process_push")
def process_push(repo_full_name: str, branch_ref: str, commit_messages: list[str], default_branch: str) -> dict:
    from app.db.session import db_session_ctx
    from app.integrations.github_client import get_github_client
    from app.services.github_service import handle_push_event

    async def work() -> dict:
        async with db_session_ctx() as session:
            result = await handle_push_event(session, get_github_client(), repo_full_name, branch_ref, commit_messages, default_branch)
            return result

    out = _run(work())
    if out.get("moved"):
        logger.info("checkpoint sync moved cards: %s", out["moved"])
    return out
