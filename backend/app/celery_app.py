from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "cdsco_regintel",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_queues={
        "ingestion": {},
        "sae": {},
        "embedding": {},
    },
)

celery_app.autodiscover_tasks(["app.tasks"])
