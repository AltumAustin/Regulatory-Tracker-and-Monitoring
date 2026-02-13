from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "regtracker",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.fetch_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# Beat schedule — configurable polling intervals
celery_app.conf.beat_schedule = {
    # Federal sources: every 6 hours
    "fetch-federal-register": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=0, hour="*/6"),
        "args": ("federal_register",),
    },
    "fetch-congress": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=15, hour="*/6"),
        "args": ("congress",),
    },
    "fetch-regulations-gov": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=30, hour="*/6"),
        "args": ("regulations_gov",),
    },
    # Daily sources
    "fetch-legiscan": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=0, hour=6),
        "args": ("legiscan",),
    },
    "fetch-sec-edgar": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=0, hour=7),
        "args": ("sec_edgar",),
    },
    "fetch-courtlistener": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=0, hour=8),
        "args": ("courtlistener",),
    },
    "fetch-eurlex": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=0, hour=9),
        "args": ("eurlex",),
    },
    "fetch-uk-gov": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=0, hour=10),
        "args": ("uk_gov",),
    },
    # Weekly sources
    "fetch-nist": {
        "task": "app.tasks.fetch_tasks.fetch_source",
        "schedule": crontab(minute=0, hour=11, day_of_week=1),
        "args": ("nist",),
    },
    # Daily health check
    "daily-health-check": {
        "task": "app.tasks.fetch_tasks.daily_health_check",
        "schedule": crontab(minute=0, hour=18),
    },
}
