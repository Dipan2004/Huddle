# backend/tests/conftest.py
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.rate_limit import limiter
from app.db.base import Base
from app.db.session import get_db
from app.integrations.resend_client import EmailSender, get_email_sender
from app.main import app as socket_app
from app.main import fastapi_app
from app.workers.celery_app import celery_app

limiter.enabled = False

# Celery eager mode: .delay() executes inline so NoopEmailSender captures mail synchronously
celery_app.conf.update(task_always_eager=True, task_eager_propagates=True)

_TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


class NoopEmailSender:
    def __init__(self) -> None:
        self.sent: list[dict[str, str]] = []

    async def send(self, to: str, subject: str, html: str) -> None:
        self.sent.append({"to": to, "subject": subject, "html": html})


@pytest.fixture
async def db_engine():
    engine = create_async_engine(_TEST_DATABASE_URL, poolclass=None, connect_args={"check_same_thread": False})
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()
    # clean up file after test
    import pathlib

    pathlib.Path("./test.db").unlink(missing_ok=True)


@pytest.fixture
async def db_session(db_engine) -> AsyncIterator[AsyncSession]:
    session_factory = async_sessionmaker(bind=db_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session


@pytest.fixture
def email_sender() -> NoopEmailSender:
    return NoopEmailSender()


@pytest.fixture
async def client(db_engine, email_sender: EmailSender) -> AsyncIterator[AsyncClient]:
    import app.db.session as db_sess_mod
    import app.sockets.chat_events as chat_events_mod

    test_factory = async_sessionmaker(bind=db_engine, expire_on_commit=False, autoflush=False)
    orig_factory = db_sess_mod.async_session_factory
    orig_chat_factory = chat_events_mod.async_session_factory

    # route Celery email task through the same NoopEmailSender this fixture hands out
    import app.workers.email_tasks as email_tasks_mod

    orig_build_sender = email_tasks_mod._build_sender
    email_tasks_mod._build_sender = lambda: email_sender
    db_sess_mod.async_session_factory = test_factory  # type: ignore
    chat_events_mod.async_session_factory = test_factory  # type: ignore

    async def _override_get_db() -> AsyncIterator[AsyncSession]:
        async with test_factory() as s:
            yield s

    fastapi_app.dependency_overrides[get_db] = _override_get_db
    fastapi_app.dependency_overrides[get_email_sender] = lambda: email_sender

    transport = ASGITransport(app=socket_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    fastapi_app.dependency_overrides.clear()
    db_sess_mod.async_session_factory = orig_factory  # type: ignore
    chat_events_mod.async_session_factory = orig_chat_factory  # type: ignore
    email_tasks_mod._build_sender = orig_build_sender