# backend/tests/test_chat.py
import time
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.markdown import render_markdown
from app.models.membership import Membership
from app.models.enums import WorkspaceRole


async def _register(client: AsyncClient, email: str):
    r = await client.post("/api/v1/auth/register", json={"email": email, "password": "password123", "display_name": email.split("@")[0]})
    assert r.status_code == 201
    me = await client.get("/api/v1/auth/me")
    return me.json()["id"]


async def _setup_workspace(client: AsyncClient):
    email = f"u{uuid.uuid4().hex[:6]}@test.com"
    await _register(client, email)
    r = await client.post("/api/v1/workspaces", json={"name": "ChatWS"})
    assert r.status_code == 201
    ws_id = r.json()["id"]
    ch_id = r.json()["channels"][0]["id"]
    return ws_id, ch_id, email


async def test_channel_and_message_flow(client: AsyncClient):
    ws_id, ch_id, _ = await _setup_workspace(client)
    r = await client.get(f"/api/v1/workspaces/{ws_id}/channels")
    assert r.status_code == 200
    assert len(r.json()) >= 1
    r = await client.post(f"/api/v1/workspaces/{ws_id}/channels", json={"name": "dev"})
    assert r.status_code == 201
    r = await client.post(f"/api/v1/workspaces/{ws_id}/channels/{ch_id}/messages", json={"content": "hello ```py\nprint(1)\n```"})
    assert r.status_code == 201
    msg_id = r.json()["id"]
    r = await client.get(f"/api/v1/workspaces/{ws_id}/channels/{ch_id}/messages?limit=10")
    assert r.status_code == 200
    data = r.json()
    assert len(data["messages"]) == 1
    assert data["messages"][0]["id"] == msg_id


async def test_cursor_pagination_no_offset(client: AsyncClient):
    ws_id, ch_id, _ = await _setup_workspace(client)
    ids = []
    for i in range(5):
        r = await client.post(f"/api/v1/workspaces/{ws_id}/channels/{ch_id}/messages", json={"content": f"msg {i}"})
        assert r.status_code == 201
        ids.append(r.json()["id"])
    r = await client.get(f"/api/v1/workspaces/{ws_id}/channels/{ch_id}/messages?limit=2")
    assert r.status_code == 200
    page1 = r.json()
    assert len(page1["messages"]) == 2
    assert page1["has_more"] is True
    assert page1["next_cursor"] is not None
    r = await client.get(f"/api/v1/workspaces/{ws_id}/channels/{ch_id}/messages?limit=2&cursor={page1['next_cursor']}")
    assert r.status_code == 200
    page2 = r.json()
    assert len(page2["messages"]) == 2
    r = await client.get(f"/api/v1/workspaces/{ws_id}/channels/{ch_id}/messages?limit=2&cursor={page2['next_cursor']}")
    page3 = r.json()
    assert len(page3["messages"]) == 1
    assert page3["has_more"] is False
    all_ids = [m["id"] for m in page1["messages"] + page2["messages"] + page3["messages"]]
    assert set(all_ids) == set(ids)


async def test_markdown_code_blocks():
    html = render_markdown("hello ```py\nprint(1)\n``` world `inline`")
    assert '<pre><code class="language-py">print(1)</code></pre>' in html
    assert "<code>inline</code>" in html


async def test_dm_channel_type_and_routing(client: AsyncClient, db_session):
    owner_email = f"owner{uuid.uuid4().hex[:4]}@test.com"
    owner_id = await _register(client, owner_email)
    r = await client.post("/api/v1/workspaces", json={"name": "DMWS"})
    ws_id = r.json()["id"]
    await client.post("/api/v1/auth/logout")
    user2_email = f"user{uuid.uuid4().hex[:4]}@test.com"
    user2_id = await _register(client, user2_email)
    await client.post("/api/v1/auth/logout")
    r = await client.post("/api/v1/auth/login", json={"email": owner_email, "password": "password123"})
    assert r.status_code == 200
    db_session.add(Membership(user_id=uuid.UUID(user2_id), workspace_id=uuid.UUID(ws_id), role=WorkspaceRole.MEMBER))
    await db_session.commit()
    r = await client.post(f"/api/v1/workspaces/{ws_id}/dms", json={"user_id": user2_id})
    assert r.status_code == 201
    data = r.json()
    assert data["is_dm"] is True
    assert data["workspace_id"] == ws_id
    dm_id = data["id"]
    r2 = await client.post(f"/api/v1/workspaces/{ws_id}/dms", json={"user_id": user2_id})
    assert r2.status_code == 201
    assert r2.json()["id"] == dm_id
    r = await client.post(f"/api/v1/workspaces/{ws_id}/channels/{dm_id}/messages", json={"content": "hello dm"})
    assert r.status_code == 201
    r = await client.get(f"/api/v1/workspaces/{ws_id}/channels/{dm_id}/messages")
    assert r.status_code == 200
    assert len(r.json()["messages"]) == 1
    await client.post("/api/v1/auth/logout")
    r = await client.post("/api/v1/auth/login", json={"email": user2_email, "password": "password123"})
    assert r.status_code == 200
    r = await client.get(f"/api/v1/workspaces/{ws_id}/dms")
    assert r.status_code == 200
    assert any(c["id"] == dm_id for c in r.json())


async def test_message_delivery_latency(client: AsyncClient):
    ws_id, ch_id, _ = await _setup_workspace(client)
    latencies = []
    for i in range(10):
        start = time.perf_counter()
        r = await client.post(f"/api/v1/workspaces/{ws_id}/channels/{ch_id}/messages", json={"content": f"latency {i}"})
        assert r.status_code == 201
        mid = time.perf_counter()
        r = await client.get(f"/api/v1/workspaces/{ws_id}/channels/{ch_id}/messages?limit=1")
        assert r.status_code == 200
        elapsed_ms = (mid - start) * 1000
        latencies.append(elapsed_ms)
    latencies_sorted = sorted(latencies)
    p95 = latencies_sorted[int(len(latencies_sorted) * 0.95) - 1] if len(latencies_sorted) > 1 else latencies_sorted[0]
    assert p95 < 300, f"p95 latency {p95:.1f}ms exceeds 300ms target (latencies: {latencies})"
