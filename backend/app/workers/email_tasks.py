# backend/app/workers/email_tasks.py
import asyncio

from app.config import get_settings
from app.integrations.resend_client import ResendEmailSender
from app.workers.celery_app import celery_app

settings = get_settings()


def _build_sender() -> ResendEmailSender:
    return ResendEmailSender(api_key=settings.resend_api_key, from_email=settings.resend_from_email)


@celery_app.task(name="email.send", bind=True, max_retries=3, default_retry_delay=10)
def send_email(self, to: str, subject: str, html: str) -> dict:
    asyncio.run(_build_sender().send(to=to, subject=subject, html=html))
    return {"to": to, "status": "sent"}
