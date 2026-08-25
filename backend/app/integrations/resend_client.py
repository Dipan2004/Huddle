# backend/app/integrations/resend_client.py
from typing import Protocol

import httpx

from app.config import get_settings

settings = get_settings()

_RESEND_API_URL = "https://api.resend.com/emails"


class EmailSender(Protocol):
    async def send(self, to: str, subject: str, html: str) -> None: ...


class ResendEmailSender:
    def __init__(self, api_key: str, from_email: str) -> None:
        self._api_key = api_key
        self._from_email = from_email

    async def send(self, to: str, subject: str, html: str) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                _RESEND_API_URL,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "from": self._from_email,
                    "to": [to],
                    "subject": subject,
                    "html": html,
                },
            )
            response.raise_for_status()


def get_email_sender() -> EmailSender:
    return ResendEmailSender(api_key=settings.resend_api_key, from_email=settings.resend_from_email)