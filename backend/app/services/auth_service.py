# backend/app/services/auth_service.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AccountHasNoPassword, EmailAlreadyRegistered, InvalidCredentials
from app.core.security import hash_password, needs_rehash, verify_password
from app.models.user import User
from app.schemas.auth import UserLogin, UserRegister


async def register_user(session: AsyncSession, data: UserRegister) -> User:
    existing = await session.scalar(select(User).where(User.email == data.email))
    if existing is not None:
        raise EmailAlreadyRegistered(f"{data.email} is already registered")

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        display_name=data.display_name,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def authenticate_user(session: AsyncSession, data: UserLogin) -> User:
    user = await session.scalar(select(User).where(User.email == data.email))
    if user is None:
        raise InvalidCredentials("incorrect email or password")

    if not user.has_password:
        raise AccountHasNoPassword("this account signs in via oauth or magic link")

    assert user.hashed_password is not None
    if not verify_password(data.password, user.hashed_password):
        raise InvalidCredentials("incorrect email or password")

    if needs_rehash(user.hashed_password):
        user.hashed_password = hash_password(data.password)
        await session.commit()
        await session.refresh(user)

    return user