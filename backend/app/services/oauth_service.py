# backend/app/services/oauth_service.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.integrations.oauth_client import OAuthUserInfo
from app.models.enums import OAuthProvider
from app.models.oauth_account import OAuthAccount
from app.models.user import User


async def get_or_create_user_from_oauth(
    session: AsyncSession, provider: OAuthProvider, info: OAuthUserInfo
) -> User:
    linked_account = await session.scalar(
        select(OAuthAccount)
        .options(selectinload(OAuthAccount.user))
        .where(
            OAuthAccount.provider == provider,
            OAuthAccount.provider_account_id == info.provider_account_id,
        )
    )
    if linked_account is not None:
        return linked_account.user

    user = await session.scalar(select(User).where(User.email == info.email))
    if user is None:
        user = User(email=info.email, display_name=info.display_name, hashed_password=None)
        session.add(user)
        await session.flush()

    session.add(
        OAuthAccount(
            user_id=user.id,
            provider=provider,
            provider_account_id=info.provider_account_id,
        )
    )
    await session.commit()
    await session.refresh(user)
    return user