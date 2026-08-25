# backend/app/workers/celery_app.py
from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "huddle",
    broker=str(settings.redis_url),
    backend=str(settings.redis_url),
    include=["app.workers.email_tasks", "app.workers.github_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
)

# register tasks eagerly so imports see them (include= only matters for `celery worker`)
import app.workers.email_tasks  # noqa: F401, E402
import app.workers.github_tasks  # noqa: F401, E402
