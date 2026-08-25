# backend/app/services/magic_link_service.py
import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import InvalidOrExpiredToken
from app.core.security import generate_opaque_token, hash_opaque_token
from app.integrations import sentry_client
from app.integrations.resend_client import EmailSender
from app.models.enums import WorkspaceRole
from app.models.magic_link import MagicLinkToken
from app.models.membership import Membership
from app.models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()


def _invite_email_html(link: str) -> str:
    return f'<p>Click to join Huddle:</p><p><a href="{link}">{link}</a></p><p>Expires in {settings.magic_link_expire_minutes} minutes.</p>'


async def request_magic_link(
    session: AsyncSession,
    email: str,
    workspace_id: uuid.UUID | None,
    email_sender: EmailSender,
) -> None:
    raw_token = generate_opaque_token()
    token = MagicLinkToken(
        token_hash=hash_opaque_token(raw_token),
        email=email,
        workspace_id=workspace_id,
        expires_at=datetime.now(UTC) + timedelta(minutes=settings.magic_link_expire_minutes),
    )
    session.add(token)
    await session.commit()

    link = f"{settings.frontend_url}/invite/{raw_token}"
    subject = "Your Huddle sign-in link"
    html = _invite_email_html(link)

    # PRD §6: transactional email off the request path via Celery+Redis.
    # Broker-down detection = catching the dispatch exception itself (kombu publish
    # failure after its bounded retries). A _redis_alive() pre-check would be a
    # TOCTOU race and pointless in eager test mode; the dispatch error IS the signal.
    try:
        from app.workers.email_tasks import send_email

        send_email.delay(to=email, subject=subject, html=html)
    except Exception as exc:
        # Celery outage: degrade to synchronous send, but make it LOUD —
        # structured log always, Sentry when wired. If the sync send also fails
        # the exception propagates (request 500s) rather than a silently lost invite.
        logger.warning(
            "celery dispatch failed for invite email; falling back to sync send",
            extra={"to": email, "workspace_id": str(workspace_id) if workspace_id else None},
            exc_info=exc,
        )
        sentry_client.capture_exception(exc)
        await email_sender.send(to=email, subject=subject, html=html)


async def consume_magic_link(
    session: AsyncSession, raw_token: str, display_name: str | None
) -> tuple[User, uuid.UUID | None]:
    token_hash = hash_opaque_token(raw_token)
    token = await session.scalar(select(MagicLinkToken).where(MagicLinkToken.token_hash == token_hash))

    if token is None or not token.is_valid:
        raise InvalidOrExpiredToken("this link is invalid or has expired")

    user = await _get_or_create_passwordless_user(session, token.email, display_name)

    token.consumed_at = datetime.now(UTC)

    if token.workspace_id is not None:
        existing_membership = await session.scalar(
            select(Membership).where(
                Membership.user_id == user.id, Membership.workspace_id == token.workspace_id
            )
        )
        if existing_membership is None:
            session.add(
                Membership(user_id=user.id, workspace_id=token.workspace_id, role=WorkspaceRole.MEMBER)
            )

    await session.commit()
    await session.refresh(user)
    return user, token.workspace_id


async def _get_or_create_passwordless_user(
    session: AsyncSession, email: str, display_name: str | None
) -> User:
    user = await session.scalar(select(User).where(User.email == email))
    if user is not None:
        return user

    user = User(email=email, display_name=display_name or email.split("@")[0], hashed_password=None)
    session.add(user)
    await session.flush()
    return user