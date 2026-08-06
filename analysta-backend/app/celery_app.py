from celery import Celery

from app.config import settings

celery_app = Celery(
    "analysta",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    task_time_limit=60 * 10,  # 10 min hard limit per task
    worker_prefetch_multiplier=1,
)

# Ensures tasks.py is registered when the worker starts (celery -A app.celery_app worker)
celery_app.autodiscover_tasks(["app"])
