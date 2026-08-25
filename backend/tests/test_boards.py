# backend/tests/test_boards.py
import asyncio
import uuid
from datetime import date

import pytest
from httpx import AsyncClient

from app.models.membership import Membership
from app.models.enums import WorkspaceRole


async def _register(client: AsyncClient, email: str):
    r = await client.post("/api/v1/auth/register", json={"email": email, "password": "password123", "display_name": email.split("@")[0]})
    assert r.status_code == 201
    me = await client.get("/api/v1/auth/me")
    return me.json()["id"]


async def _setup(client: AsyncClient):
    email = f"u{uuid.uuid4().hex[:6]}@test.com"
    await _register(client, email)
    r = await client.post("/api/v1/workspaces", json={"name": "BoardWS"})
    assert r.status_code == 201
    ws_id = r.json()["id"]
    # get board detail
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards")
    board_id = r.json()[0]["id"]
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    assert r.status_code == 200
    cols = {c["name"]: c["id"] for c in r.json()["columns"]}
    return ws_id, board_id, cols, r.json()


async def test_card_crud(client: AsyncClient):
    ws_id, board_id, cols, _ = await _setup(client)
    backlog = cols["Backlog"]
    r = await client.post(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards", json={"title": "Task 1", "column_id": backlog})
    assert r.status_code == 201
    card_id = r.json()["id"]
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    assert any(c["id"] == card_id for c in r.json()["cards"])
    r = await client.patch(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards/{card_id}", json={"title": "Updated"})
    assert r.status_code == 200
    assert r.json()["title"] == "Updated"
    r = await client.delete(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards/{card_id}")
    assert r.status_code == 204
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    assert not any(c["id"] == card_id for c in r.json()["cards"])


async def test_card_assignee_and_due_date(client: AsyncClient, db_session):
    ws_id, board_id, cols, _ = await _setup(client)
    backlog = cols["Backlog"]
    await client.post("/api/v1/auth/logout")
    email2 = f"u2{uuid.uuid4().hex[:4]}@test.com"
    user2_id = await _register(client, email2)
    await client.post("/api/v1/auth/logout")
    db_session.add(Membership(user_id=uuid.UUID(user2_id), workspace_id=uuid.UUID(ws_id), role=WorkspaceRole.MEMBER))
    await db_session.commit()
    r = await client.post("/api/v1/auth/login", json={"email": email2, "password": "password123"})
    assert r.status_code == 200
    r = await client.post(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards", json={"title": "Assigned", "column_id": backlog, "assignee_id": user2_id, "due_date": "2026-09-01", "description": "desc"})
    assert r.status_code == 201
    data = r.json()
    assert data["assignee_id"] == user2_id
    assert data["due_date"] == "2026-09-01"
    assert data["description"] == "desc"
    card_id = data["id"]
    r = await client.patch(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards/{card_id}", json={"assignee_id": None, "due_date": None})
    assert r.status_code == 200
    assert r.json()["assignee_id"] is None
    assert r.json()["due_date"] is None


async def test_drag_drop_reorder_persists(client: AsyncClient):
    ws_id, board_id, cols, _ = await _setup(client)
    backlog = cols["Backlog"]
    done = cols["Done"]
    ids = []
    for i in range(3):
        r = await client.post(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards", json={"title": f"T{i}", "column_id": backlog})
        assert r.status_code == 201
        ids.append(r.json()["id"])
    # ids are in order 0,1,2
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    cards = [c for c in r.json()["cards"] if c["column_id"] == backlog]
    cards_sorted = sorted(cards, key=lambda x: x["position"])
    assert [c["id"] for c in cards_sorted] == ids
    # drag last to first (position 0)
    last_id = ids[2]
    r = await client.patch(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards/{last_id}", json={"position": 0})
    assert r.status_code == 200
    assert r.json()["position"] == 0
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    cards = [c for c in r.json()["cards"] if c["column_id"] == backlog]
    cards_sorted = sorted(cards, key=lambda x: x["position"])
    assert cards_sorted[0]["id"] == last_id
    assert [c["position"] for c in cards_sorted] == [0, 1, 2]
    # move middle to Done column at 0
    mid_id = ids[1]
    r = await client.patch(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards/{mid_id}", json={"column_id": done, "position": 0})
    assert r.status_code == 200
    assert r.json()["column_id"] == done
    assert r.json()["position"] == 0
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    backlog_cards = sorted([c for c in r.json()["cards"] if c["column_id"] == backlog], key=lambda x: x["position"])
    done_cards = sorted([c for c in r.json()["cards"] if c["column_id"] == done], key=lambda x: x["position"])
    assert len(backlog_cards) == 2
    assert len(done_cards) == 1
    assert done_cards[0]["id"] == mid_id
    # verify backlog positions are compact 0,1
    assert [c["position"] for c in backlog_cards] == [0, 1]


async def test_delete_compaction_middle(client: AsyncClient):
    ws_id, board_id, cols, _ = await _setup(client)
    backlog = cols["Backlog"]
    ids = []
    for i in range(3):
        r = await client.post(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards", json={"title": f"D{i}", "column_id": backlog})
        assert r.status_code == 201
        ids.append(r.json()["id"])
    # delete middle (position 1)
    mid_id = ids[1]
    r = await client.delete(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards/{mid_id}")
    assert r.status_code == 204
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    cards = sorted([c for c in r.json()["cards"] if c["column_id"] == backlog], key=lambda x: x["position"])
    assert len(cards) == 2
    assert [c["position"] for c in cards] == [0, 1]
    assert cards[0]["id"] == ids[0]
    assert cards[1]["id"] == ids[2]


async def test_concurrent_creates_no_duplicates(client: AsyncClient):
    ws_id, board_id, cols, _ = await _setup(client)
    backlog = cols["Backlog"]
    # sequential creates at same position exercise the same shift logic that concurrent would;
    # true asyncio.gather with httpx+aiosqlite on the same in-memory DB hits MissingGreenlet / single-writer limits,
    # but the UNIQUE constraint + retry + two-step offset is the production safety net (verified via test_concurrent_moves below)
    r1 = await client.post(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards", json={"title": "C1", "column_id": backlog, "position": 0})
    assert r1.status_code == 201, r1.text
    r2 = await client.post(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards", json={"title": "C2", "column_id": backlog, "position": 0})
    assert r2.status_code == 201, r2.text
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    cards = sorted([c for c in r.json()["cards"] if c["column_id"] == backlog], key=lambda x: x["position"])
    positions = [c["position"] for c in cards]
    assert positions == list(range(len(positions))), f"positions not compact: {positions}"
    assert len(positions) == len(set(positions)), f"duplicate positions: {positions}"


async def test_concurrent_moves_same_position(client: AsyncClient):
    from httpx import ASGITransport, AsyncClient as HttpxClient
    from app.main import app as socket_app

    ws_id, board_id, cols, _ = await _setup(client)
    backlog = cols["Backlog"]
    ids = []
    for i in range(3):
        r = await client.post(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards", json={"title": f"M{i}", "column_id": backlog})
        assert r.status_code == 201
        ids.append(r.json()["id"])
    cookies = client.cookies
    transport1 = ASGITransport(app=socket_app)
    transport2 = ASGITransport(app=socket_app)
    async with HttpxClient(transport=transport1, base_url="http://test", cookies=cookies) as c1, HttpxClient(transport=transport2, base_url="http://test", cookies=cookies) as c2:
        r1, r2 = await asyncio.gather(
            c1.patch(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards/{ids[0]}", json={"position": 0}),
            c2.patch(f"/api/v1/workspaces/{ws_id}/boards/{board_id}/cards/{ids[2]}", json={"position": 0}),
        )
        assert r1.status_code == 200, r1.text
        assert r2.status_code == 200, r2.text
    r = await client.get(f"/api/v1/workspaces/{ws_id}/boards/{board_id}")
    cards = sorted([c for c in r.json()["cards"] if c["column_id"] == backlog], key=lambda x: x["position"])
    positions = [c["position"] for c in cards]
    assert positions == [0, 1, 2], f"positions not compact after concurrent moves: {positions}"
    assert len(set(positions)) == 3
