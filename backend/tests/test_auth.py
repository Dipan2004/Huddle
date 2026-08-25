# backend/tests/test_auth.py
import re

import pytest
from httpx import AsyncClient

from tests.conftest import NoopEmailSender


async def test_register_login_and_me(client: AsyncClient) -> None:
    register_response = await client.post(
        "/api/v1/auth/register",
        json={"email": "ada@example.com", "password": "correct-horse-battery", "display_name": "Ada"},
    )
    assert register_response.status_code == 201
    assert register_response.json()["email"] == "ada@example.com"
    assert "huddle_session" in register_response.cookies

    me_response = await client.get("/api/v1/auth/me")
    assert me_response.status_code == 200
    assert me_response.json()["display_name"] == "Ada"

    await client.post("/api/v1/auth/logout")

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "ada@example.com", "password": "correct-horse-battery"},
    )
    assert login_response.status_code == 200


async def test_login_with_wrong_password_is_rejected(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={"email": "grace@example.com", "password": "correct-horse-battery", "display_name": "Grace"},
    )
    await client.post("/api/v1/auth/logout")

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "grace@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


async def test_workspace_creation_seeds_channel_and_board(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={"email": "linus@example.com", "password": "correct-horse-battery", "display_name": "Linus"},
    )

    response = await client.post("/api/v1/workspaces", json={"name": "Hackathon Squad"})
    assert response.status_code == 201

    body = response.json()
    assert body["name"] == "Hackathon Squad"
    assert [c["name"] for c in body["channels"]] == ["general"]
    assert len(body["boards"]) == 1
    assert [c["name"] for c in body["boards"][0]["columns"]] == ["Backlog", "In Progress", "Done"]


async def test_signup_invite_join_flow(client: AsyncClient, email_sender: NoopEmailSender) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "password": "correct-horse-battery", "display_name": "Owner"},
    )
    workspace_response = await client.post("/api/v1/workspaces", json={"name": "Study Group"})
    workspace_id = workspace_response.json()["id"]
    await client.post("/api/v1/auth/logout")

    invite_response = await client.post(
        "/api/v1/auth/magic-link/request",
        json={"email": "invitee@example.com", "workspace_id": workspace_id},
    )
    assert invite_response.status_code == 202
    assert len(email_sender.sent) == 1

    link_match = re.search(r"/invite/([\w-]+)", email_sender.sent[0]["html"])
    assert link_match is not None
    raw_token = link_match.group(1)

    consume_response = await client.post(
        "/api/v1/auth/magic-link/consume",
        json={"token": raw_token, "display_name": "Invitee"},
    )
    assert consume_response.status_code == 200
    assert consume_response.json()["workspace_id"] == workspace_id

    workspace_view = await client.get(f"/api/v1/workspaces/{workspace_id}")
    assert workspace_view.status_code == 200