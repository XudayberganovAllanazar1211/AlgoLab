"""Redis-backed judge queue (producer side).

Django only pushes small job references (``{"kind": ..., "id": ...}``). The
judge worker pops them and fetches the job details through the internal judge
API. The database is the source of truth: if Redis is unavailable the job
stays PENDING and the worker's recovery sweep (``claim`` without an id)
picks it up, so a Redis outage delays judging but never loses submissions.
"""
import json
import logging

from django.conf import settings

logger = logging.getLogger(__name__)
_client = None


def _redis():
    global _client
    if not settings.REDIS_URL:
        return None
    if _client is None:
        import redis

        _client = redis.Redis.from_url(settings.REDIS_URL, socket_timeout=2, socket_connect_timeout=2)
    return _client


def enqueue(kind, job_id):
    queue = settings.JUDGE_QUEUE_RUNS if kind == "run" else settings.JUDGE_QUEUE_SUBMISSIONS
    client = _redis()
    if client is None:
        logger.debug("REDIS_URL not configured; %s %s will be picked up by worker polling", kind, job_id)
        return False
    try:
        client.rpush(queue, json.dumps({"kind": kind, "id": job_id}))
        return True
    except Exception:  # noqa: BLE001 - the recovery sweep handles it
        logger.warning("Could not enqueue %s %s; worker recovery sweep will pick it up", kind, job_id, exc_info=True)
        return False
