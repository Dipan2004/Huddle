# backend/app/integrations/sentry_client.py
"""Sentry wiring (PRD §9 optional, free tier). No-ops unless sentry_dsn is configured."""

import logging

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_initialized = False


def init_sentry() -> bool:
    global _initialized
    if not settings.sentry_dsn or settings.env == "testing":
        return False
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration
    except ImportError:
        logger.warning("sentry_dsn configured but sentry-sdk not installed")
        return False
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.env,
        traces_sample_rate=0.1,
        integrations=[StarletteIntegration(), FastApiIntegration()],
        # Credential hygiene (Phase 6 review): frame locals can hold the GitHub App
        # private key / App-JWT / installation tokens when exceptions fire inside
        # github_client.py. Ship neither locals nor PII.
        include_local_variables=False,
        send_default_pii=False,
    )
    _initialized = True
    return True


def is_enabled() -> bool:
    return _initialized


def capture_exception(exc: BaseException) -> None:
    """Report to Sentry when wired; never raises, always logs locally as backstop."""
    logger.error("unhandled error", exc_info=exc)
    if _initialized:
        try:
            import sentry_sdk

            sentry_sdk.capture_exception(exc)
        except Exception:
            pass
