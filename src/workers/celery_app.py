"""Celery application configuration."""

from celery import Celery

from src.config import get_settings


settings = get_settings()

celery_app = Celery(
    "video_automation",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["src.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Sao_Paulo",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max per task
    worker_prefetch_multiplier=1,
    result_expires=86400,  # Results expire after 24 hours
)

celery_app.conf.task_routes = {
    "src.workers.tasks.generate_script": {"queue": "ai"},
    "src.workers.tasks.generate_images": {"queue": "ai"},
    "src.workers.tasks.render_video": {"queue": "render"},
}
