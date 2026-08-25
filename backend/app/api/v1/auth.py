# backend/app/api/v1/auth.py
import secrets
import uuid

from fastapi import APIRouter, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from app.api.deps import CurrentUser, DbSession, EmailSenderDep
from app.config import get_settings
from app.core.exceptions import InvalidOrExpiredToken
from app.core.rate_limit import AUTH_RATE_LIMIT, MAGIC_LINK_RATE_LIMIT, limiter
from app.core.security import create_access_token
from app.integrations.oauth_client import build_authorization_url, exchange_code_for_userinfo
from app.models.enums import OAuthProvider
from app.schemas.auth import MagicLinkConsume, MagicLinkRequest, UserLogin, UserRead, UserRegister
from app.services.auth_service import authenticate_user, register_user
from app.services.magic_link_service import consume_magic_link, request_magic_link
from app.services.oauth_service import get_or_create_user_from_oauth

settings = get_settings()
router = APIRouter(prefix="/auth", tags=["auth"])

_OAUTH_STATE_COOKIE = "oauth_state"


class MagicLinkConsumeResponse(BaseModel):
    user: UserRead
    workspace_id: uuid.UUID | None


def _set_session_cookie(response: Response, user_id: uuid.UUID) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=create_access_token(user_id),
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        domain=settings.cookie_domain,
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.cookie_name, domain=settings.cookie_domain)


@router.post("/register", response_model=UserRead, status_code=201)
@limiter.limit(AUTH_RATE_LIMIT)
async def register(request: Request, response: Response, db: DbSession, data: UserRegister) -> UserRead:
    user = await register_user(db, data)
    _set_session_cookie(response, user.id)
    return UserRead.model_validate(user)


@router.post("/login", response_model=UserRead)
@limiter.limit(AUTH_RATE_LIMIT)
async def login(request: Request, response: Response, db: DbSession, data: UserLogin) -> UserRead:
    user = await authenticate_user(db, data)
    _set_session_cookie(response, user.id)
    return UserRead.model_validate(user)


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    _clear_session_cookie(response)


@router.get("/me", response_model=UserRead)
async def me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)


@router.get("/oauth/{provider}/authorize")
async def oauth_authorize(provider: OAuthProvider, response: Response) -> RedirectResponse:
    state = secrets.token_urlsafe(24)
    authorize_url = build_authorization_url(provider, state)
    redirect = RedirectResponse(authorize_url, status_code=302)
    redirect.set_cookie(
        key=_OAUTH_STATE_COOKIE,
        value=f"{provider.value}:{state}",
        max_age=600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return redirect


@router.get("/oauth/{provider}/callback")
async def oauth_callback(
    provider: OAuthProvider,
    code: str,
    state: str,
    request: Request,
    db: DbSession,
) -> RedirectResponse:
    stored_state = request.cookies.get(_OAUTH_STATE_COOKIE, "")
    expected = f"{provider.value}:{state}"
    if not secrets.compare_digest(stored_state, expected):
        raise InvalidOrExpiredToken("oauth state mismatch")

    userinfo = await exchange_code_for_userinfo(provider, code)
    user = await get_or_create_user_from_oauth(db, provider, userinfo)

    redirect = RedirectResponse(f"{settings.frontend_url}/workspaces", status_code=302)
    redirect.delete_cookie(_OAUTH_STATE_COOKIE)
    _set_session_cookie(redirect, user.id)
    return redirect


@router.post("/magic-link/request", status_code=202)
@limiter.limit(MAGIC_LINK_RATE_LIMIT)
async def magic_link_request(
    request: Request, db: DbSession, data: MagicLinkRequest, email_sender: EmailSenderDep
) -> None:
    await request_magic_link(db, data.email, data.workspace_id, email_sender)


@router.post("/magic-link/consume", response_model=MagicLinkConsumeResponse)
async def magic_link_consume(
    response: Response, db: DbSession, data: MagicLinkConsume
) -> MagicLinkConsumeResponse:
    user, workspace_id = await consume_magic_link(db, data.token, data.display_name)
    _set_session_cookie(response, user.id)
    return MagicLinkConsumeResponse(user=UserRead.model_validate(user), workspace_id=workspace_id)