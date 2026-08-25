# backend/tests/test_github_sync.py
import hashlib
import hmac
import json
import uuid

from httpx import AsyncClient

from app.config import get_settings
from app.integrations.github_client import reset_client_cache
from app.services.github_service import parse_task_ids

settings = get_settings()


async def _setup(client: AsyncClient):
    email = f"g{uuid.uuid4().hex[:6]}@test.com"
    r = await client.post("/api/v1/auth/register", json={"email": email, "password": "password123", "display_name": "G"})
    assert r.status_code == 201, r.text
    r = await client.post("/api/v1/workspaces", json={"name": "GHWS"})
    ws_id = r.json()["id"]
    ch_id = r.json()["channels"][0]["id"]
    boards = (await client.get(f"/api/v1/workspaces/{ws_id}/boards")).json()
    bid = boards[0]["id"]
    cols = (await client.get(f"/api/v1/workspaces/{ws_id}/boards/{bid}")).json()["columns"]
    return ws_id, ch_id, bid, {c["name"]: c["id"] for c in cols}


def _sign(payload: bytes) -> str:
    mac = hmac.new(settings.github_webhook_secret.encode(), payload, hashlib.sha256)
    return "sha256=" + mac.hexdigest()


# ---------- TH-54 parser (pure unit, exhaustive shapes) ----------

def test_parse_task_ids_basic_and_boundaries():
    assert parse_task_ids("fix TH-14 now") == {"TH-14"}
    assert parse_task_ids("TEAMHUB-123 and th-7") == {"TEAMHUB-123", "TH-7"}
    assert parse_task_ids("no ids here") == set()
    assert parse_task_ids(None) == set()
    # whole-token IDs only: embedded matches blocked, suffix digits required
    assert parse_task_ids("XTH-14") == {"XTH-14"}  # XTH is itself a valid project prefix
    assert parse_task_ids("MONTH-14") == {"MONTH-14"} and "TH-14" not in parse_task_ids("MONTH-14")
    assert parse_task_ids("TH-14x") == set()
    assert parse_task_ids("TH-") == set()
    # branch name form
    assert parse_task_ids("refs/heads/TH-42-login-flow") == {"TH-42"}


# ---------- TH-50 connect flow ----------

async def test_connect_disconnect_repo(client: AsyncClient):
    ws_id, _, _, _ = await _setup(client)
    r = await client.post(f"/api/v1/workspaces/{ws_id}/github/connect", json={"installation_id": 12345, "repo_full_name": "octo/teamhub", "default_branch": "main"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["installation_id"] == 12345
    r = await client.get(f"/api/v1/workspaces/{ws_id}/github")
    body = r.json()
    assert body["connected"] is True
    assert body["repo_full_name"] == "octo/teamhub"
    assert isinstance(body["progress"], dict)
    r = await client.delete(f"/api/v1/workspaces/{ws_id}/github")
    assert r.status_code == 204
    r = await client.get(f"/api/v1/workspaces/{ws_id}/github")
    assert r.json() == {"connected": False}


# ---------- TH-51 PRD upload via fake client ----------

async def test_prd_upload_commits_docs_prd(client: AsyncClient):
    from app.integrations.github_client import get_github_client

    ws_id, ch_id, bid, _cols = await _setup(client)
    await client.post(f"/api/v1/workspaces/{ws_id}/github/connect", json={"installation_id": 777, "repo_full_name": "o/r", "default_branch": "main"})
    # create a card so generated markdown includes it
    await client.post(f"/api/v1/workspaces/{ws_id}/boards/{bid}/cards", json={"title": "Ship it", "column_id": _cols["Backlog"], "card_key": "TH-99"})

    gh = get_github_client()
    reset_client_cache()
    gh2 = get_github_client()

    r = await client.post(f"/api/v1/workspaces/{ws_id}/github/prd-upload", json={})
    assert r.status_code == 200, r.text
    stored = gh2.stored_file("o/r", "docs/PRD.md")
    assert stored is not None
    content, sha = stored
    assert content.startswith("# Workspace PRD")
    assert "Progress:" in content and "TH-99" in content and "Ship it" in content

    # member-supplied markdown wins over generated
    r = await client.post(f"/api/v1/workspaces/{ws_id}/github/prd-upload", json={"markdown": "# Custom\nhello"})
    assert r.status_code == 200
    content, _ = gh2.stored_file("o/r", "docs/PRD.md")
    assert content == "# Custom\nhello"


# ---------- TH-53 webhook receiver: signature + dispatch ----------

async def test_webhook_rejects_bad_signature(client: AsyncClient):
    payload = json.dumps({"zen": "hi"}).encode()
    r = await client.post("/api/v1/webhooks/github", content=payload, headers={"X-Hub-Signature-256": "sha256=deadbeef", "X-GitHub-Event": "ping", "Content-Type": "application/json"})
    assert r.status_code == 403
    r = await client.post("/api/v1/webhooks/github", content=payload, headers={"X-GitHub-Event": "ping", "Content-Type": "application/json"})
    assert r.status_code == 403


async def test_webhook_signature_binds_exact_raw_bytes(client: AsyncClient):
    """GitHub signs the exact bytes it sends. If the server verified over a
    re-serialized payload, a semantically-equal-but-differently-formatted body
    would also verify. It must not."""
    event = {"repository": {"full_name": "octo/teamhub"}, "ref": "refs/heads/main", "commits": []}
    exact_bytes = json.dumps(event, separators=(",", ":")).encode()  # compact form
    good_sig = _sign(exact_bytes)

    # same bytes + correct sig → accepted past auth (may 200)
    r = await client.post("/api/v1/webhooks/github", content=exact_bytes, headers={"X-Hub-Signature-256": good_sig, "X-GitHub-Event": "push", "Content-Type": "application/json"})
    assert r.status_code == 200

    # SAME semantic JSON but re-serialized (spaces + reordered key) with the ORIGINAL sig → 403
    reserialized = json.dumps({"ref": "refs/heads/main", "commits": [], "repository": {"full_name": "octo/teamhub"}}, indent=2).encode()
    r = await client.post("/api/v1/webhooks/github", content=reserialized, headers={"X-Hub-Signature-256": good_sig, "X-GitHub-Event": "push", "Content-Type": "application/json"})
    assert r.status_code == 403, "signature verified over re-serialized bytes — raw-byte binding is broken"


async def test_connection_model_stores_no_tokens():
    """Installation tokens are short-lived; they must be fetched per-call and never
    persisted. Assert the table has no token-shaped column at the schema level."""
    from app.models.github import GithubConnection

    cols = {c.name.lower() for c in GithubConnection.__table__.columns}
    assert cols == {"id", "workspace_id", "installation_id", "repo_full_name", "default_branch"}, cols
    banned = [c for c in cols if any(s in c for s in ("token", "secret", "key", "credential"))]
    assert not banned, f"credential-shaped columns persisted: {banned}"


async def test_push_webhook_moves_card_to_done(client: AsyncClient):
    """Full checkpoint sync: commit msg referencing TH-99 on default branch → card Done."""
    ws_id, ch_id, bid, cols = await _setup(client)
    await client.post(f"/api/v1/workspaces/{ws_id}/github/connect", json={"installation_id": 12345, "repo_full_name": "octo/teamhub", "default_branch": "main"})
    r = await client.post(f"/api/v1/workspaces/{ws_id}/boards/{bid}/cards", json={"title": "Checkpoint card", "column_id": cols["Backlog"], "card_key": "TH-99"})
    assert r.status_code == 201

    event = {
        "repository": {"full_name": "octo/teamhub", "default_branch": "main"},
        "ref": "refs/heads/main",
        "commits": [{"message": "finish TH-99 for real"}],
    }
    payload = json.dumps(event).encode()
    r = await client.post("/api/v1/webhooks/github", content=payload, headers={"X-Hub-Signature-256": _sign(payload), "X-GitHub-Event": "push", "Content-Type": "application/json"})
    assert r.status_code == 200, r.text

    cards = (await client.get(f"/api/v1/workspaces/{ws_id}/boards/{bid}")).json()["cards"]
    card = next(c for c in cards if c.get("card_key") == "TH-99")
    done_col_id = cols["Done"]
    assert card["column_id"] == done_col_id, f"card not moved to Done: {card}"


async def test_push_feature_branch_moves_card_in_progress(client: AsyncClient):
    ws_id, ch_id, bid, cols = await _setup(client)
    await client.post(f"/api/v1/workspaces/{ws_id}/github/connect", json={"installation_id": 12345, "repo_full_name": "octo/teamhub", "default_branch": "main"})
    await client.post(f"/api/v1/workspaces/{ws_id}/boards/{bid}/cards", json={"title": "WIP card", "column_id": cols["Backlog"], "card_key": "TH-7"})
    event = {
        "repository": {"full_name": "octo/teamhub", "default_branch": "main"},
        "ref": "refs/heads/TH-7-login",
        "commits": [],
    }
    payload = json.dumps(event).encode()
    r = await client.post("/api/v1/webhooks/github", content=payload, headers={"X-Hub-Signature-256": _sign(payload), "X-GitHub-Event": "push", "Content-Type": "application/json"})
    assert r.status_code == 200
    cards = (await client.get(f"/api/v1/workspaces/{ws_id}/boards/{bid}")).json()["cards"]
    card = next(c for c in cards if c.get("card_key") == "TH-7")
    assert card["column_id"] == cols["In Progress"]


async def test_pull_request_event_moves_card(client: AsyncClient):
    ws_id, ch_id, bid, cols = await _setup(client)
    await client.post(f"/api/v1/workspaces/{ws_id}/github/connect", json={"installation_id": 12345, "repo_full_name": "octo/teamhub", "default_branch": "main"})
    await client.post(f"/api/v1/workspaces/{ws_id}/boards/{bid}/cards", json={"title": "PR card", "column_id": cols["Backlog"], "card_key": "TH-5"})
    event = {
        "action": "opened",
        "repository": {"full_name": "octo/teamhub", "default_branch": "main"},
        "pull_request": {"title": "implement TH-5", "head": {"ref": "th5-branch"}},
    }
    payload = json.dumps(event).encode()
    r = await client.post("/api/v1/webhooks/github", content=payload, headers={"X-Hub-Signature-256": _sign(payload), "X-GitHub-Event": "pull_request", "Content-Type": "application/json"})
    assert r.status_code == 200
    cards = (await client.get(f"/api/v1/workspaces/{ws_id}/boards/{bid}")).json()["cards"]
    card = next(c for c in cards if c.get("card_key") == "TH-5")
    assert card["column_id"] == cols["In Progress"]


# ---------- TH-55 progress metric ----------

async def test_progress_percent_done_only(client: AsyncClient):
    ws_id, ch_id, bid, cols = await _setup(client)
    await client.post(f"/api/v1/workspaces/{ws_id}/github/connect", json={"installation_id": 42, "repo_full_name": "o/p", "default_branch": "main"})
    await client.post(f"/api/v1/workspaces/{ws_id}/boards/{bid}/cards", json={"title": "a", "column_id": cols["Backlog"], "card_key": "TH-1"})
    await client.post(f"/api/v1/workspaces/{ws_id}/boards/{bid}/cards", json={"title": "b", "column_id": cols["Done"], "card_key": "TH-2"})
    r = await client.get(f"/api/v1/workspaces/{ws_id}/github")
    progress = r.json()["progress"]
    assert progress == {"total": 2, "done": 1, "percent": 50}


# ---------- TH-56 guard: CI dashboard must NOT exist ----------

def test_no_ci_dashboard_scope_creep():
    """PRD §5.7 explicitly drops CI/build-status/test-coverage/deploy monitoring.
    Guard against scope creep: no such routes/symbols may appear."""
    import app.main as main_mod
    paths = {r.path for r in main_mod.fastapi_app.routes}
    banned_substrings = ["ci", "build-status", "coverage", "deploy-status", "actions"]
    hits = [p for p in paths if any(b in p.lower() for b in ["buildstatus", "coverage", "/ci/", "deploystatus", "gh-actions"])]
    assert not hits, f"CI-dashboard scope creep detected: {hits}"
    # push status endpoint exists but reports commits only — no build/coverage fields anywhere in github api module
    import inspect
    import app.api.v1.github as ghmod
    src = inspect.getsource(ghmod)
    for banned in ("check_runs", "coverage", "workflow_run", "deployments"):
        assert banned not in src, f"scope creep symbol in github API: {banned}"
