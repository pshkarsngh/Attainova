from functools import lru_cache

from redis import Redis
from redis.backoff import NoBackoff
from redis.retry import Retry
from rq import Queue

from app.core.config import settings


@lru_cache
def get_redis() -> Redis:
    # Short timeouts keep request threads from piling up when Redis is down.
    # Fail-open/fail-closed policy is decided by the caller.
    return Redis.from_url(
        settings.redis_url,
        decode_responses=False,
        socket_connect_timeout=0.5,
        socket_timeout=1.0,
        retry=Retry(NoBackoff(), 0),
    )


def get_queue(name: str | None = None) -> Queue:
    return Queue(name or settings.queue_name, connection=get_redis())


def enqueue_job(func: str, *args, **kwargs):
    """Enqueue a job by import path (e.g. 'app.tasks.ocr.process_submission')."""
    queue = get_queue()
    return queue.enqueue(func, *args, **kwargs)
