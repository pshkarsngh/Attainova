from functools import lru_cache

from redis import Redis
from rq import Queue

from app.core.config import settings


@lru_cache
def get_redis() -> Redis:
    return Redis.from_url(settings.redis_url, decode_responses=False)


def get_queue(name: str | None = None) -> Queue:
    return Queue(name or settings.queue_name, connection=get_redis())


def enqueue_job(func: str, *args, **kwargs):
    """Enqueue a job by import path (e.g. 'app.tasks.ocr.process_submission')."""
    queue = get_queue()
    return queue.enqueue(func, *args, **kwargs)
