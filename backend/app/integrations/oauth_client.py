# backend/app/integrations/oauth_client.py
from dataclasses import dataclass
from typing import NamedTuple

import httpx
from authlib.integrations.httpx_client import AsyncOAuth2Client

from app.config import get_settings
from app.core.exceptions import InvalidCredentials
from app.models.enums import OAuthProvider

settings = get_settings()


@dataclass(frozen=True, slots=True)
class OAuthProviderConfig:
    client_id: str
    client_secret: str
    authorize_url: str
    token_url: str
    userinfo_url: str
    scope: str
    redirect_path: str


class OAuthUserInfo(NamedTuple):
    provider_account_id: str
    email: str
    display_name: str


_PROVIDER_CONFIGS: dict[OAuthProvider, OAuthProviderConfig] = {
    OAuthProvider.GOOGLE: OAuthProviderConfig(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        userinfo_url="https://openidconnect.googleapis.com/v1/userinfo",
        scope="openid email profile",
        redirect_path="/api/v1/auth/oauth/google/callback",
    ),
    OAuthProvider.GITHUB: OAuthProviderConfig(
        client_id=settings.github_client_id,
        client_secret=settings.github_client_secret,
        authorize_url="https://github.com/login/oauth/authorize",
        token_url="https://github.com/login/oauth/access_token",
        userinfo_url="https://api.github.com/user",
        scope="read:user user:email",
        redirect_path="/api/v1/auth/oauth/github/callback",
    ),
}


def _redirect_uri(provider: OAuthProvider) -> str:
    return f"{settings.oauth_redirect_base_url}{_PROVIDER_CONFIGS[provider].redirect_path}"


def build_authorization_url(provider: OAuthProvider, state: str) -> str:
    config = _PROVIDER_CONFIGS[provider]
    client = AsyncOAuth2Client(
        client_id=config.client_id,
        redirect_uri=_redirect_uri(provider),
        scope=config.scope,
    )
    url, _ = client.create_authorization_url(config.authorize_url, state=state)
    return url


async def _fetch_google_userinfo(client: AsyncOAuth2Client, config: OAuthProviderConfig) -> OAuthUserInfo:
    response = await client.get(config.userinfo_url)
    response.raise_for_status()
    data = response.json()
    return OAuthUserInfo(
        provider_account_id=data["sub"],
        email=data["email"],
        display_name=data.get("name") or data["email"].split("@")[0],
    )


async def _fetch_github_userinfo(client: AsyncOAuth2Client, config: OAuthProviderConfig) -> OAuthUserInfo:
    user_response = await client.get(config.userinfo_url, headers={"Accept": "application/vnd.github+json"})
    user_response.raise_for_status()
    user_data = user_response.json()

    email = user_data.get("email")
    if email is None:
        emails_response = await client.get(
            "https://api.github.com/user/emails", headers={"Accept": "application/vnd.github+json"}
        )
        emails_response.raise_for_status()
        primary = next(
            (e["email"] for e in emails_response.json() if e.get("primary") and e.get("verified")),
            None,
        )
        if primary is None:
            raise InvalidCredentials("github account has no verified primary email")
        email = primary

    return OAuthUserInfo(
        provider_account_id=str(user_data["id"]),
        email=email,
        display_name=user_data.get("name") or user_data["login"],
    )


_USERINFO_FETCHERS = {
    OAuthProvider.GOOGLE: _fetch_google_userinfo,
    OAuthProvider.GITHUB: _fetch_github_userinfo,
}


async def exchange_code_for_userinfo(provider: OAuthProvider, code: str) -> OAuthUserInfo:
    config = _PROVIDER_CONFIGS[provider]
    async with AsyncOAuth2Client(
        client_id=config.client_id,
        client_secret=config.client_secret,
        redirect_uri=_redirect_uri(provider),
    ) as client:
        try:
            await client.fetch_token(config.token_url, code=code)
        except httpx.HTTPStatusError as exc:
            raise InvalidCredentials("oauth code exchange failed") from exc

        fetcher = _USERINFO_FETCHERS[provider]
        return await fetcher(client, config)