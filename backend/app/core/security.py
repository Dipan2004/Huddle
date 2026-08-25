# backend/app/core/security.py
import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Final

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHash, VerifyMismatchError

from app.config import get_settings
from app.core.exceptions import InvalidCredentials, InvalidOrExpiredToken

settings = get_settings()

_JWT_SUBJECT_CLAIM: Final = "sub"
_JWT_EXPIRY_CLAIM: Final = "exp"
_JWT_ISSUED_AT_CLAIM: Final = "iat"


@lru_cache
def _hasher() -> PasswordHasher:
    return PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4)


def hash_password(raw_password: str) -> str:
    return _hasher().hash(raw_password)


def verify_password(raw_password: str, hashed_password: str) -> bool:
    try:
        _hasher().verify(hashed_password, raw_password)
    except (VerifyMismatchError, InvalidHash):
        return False
    return True


def needs_rehash(hashed_password: str) -> bool:
    return _hasher().check_needs_rehash(hashed_password)


def create_access_token(user_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    payload = {
        _JWT_SUBJECT_CLAIM: str(user_id),
        _JWT_ISSUED_AT_CLAIM: now,
        _JWT_EXPIRY_CLAIM: now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> uuid.UUID:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise InvalidCredentials("session expired") from exc
    except jwt.InvalidTokenError as exc:
        raise InvalidCredentials("invalid session token") from exc

    raw_subject = payload.get(_JWT_SUBJECT_CLAIM)
    if raw_subject is None:
        raise InvalidCredentials("malformed session token")

    try:
        return uuid.UUID(raw_subject)
    except ValueError as exc:
        raise InvalidCredentials("malformed session token") from exc


def generate_opaque_token() -> str:
    return secrets.token_urlsafe(32)


def hash_opaque_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def verify_opaque_token(raw_token: str, token_hash: str) -> None:
    if not secrets.compare_digest(hash_opaque_token(raw_token), token_hash):
        raise InvalidOrExpiredToken("invalid or expired token")