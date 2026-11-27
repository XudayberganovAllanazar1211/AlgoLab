"""Judge worker process.

Loop: take a job reference from Redis (or poll the backend when Redis is not
configured / idle), claim the job through the internal API, judge it inside a
sandbox and post the result back. Several worker threads can run in one
process (``JUDGE_CONCURRENCY``) and several worker processes/containers can
run side by side; claiming is atomic in the database so a job is never
judged twice concurrently.
"""
import json
import logging
import os
import signal
import socket
import threading
import time
import urllib.error
import urllib.request

from .judge import judge_submission, run_custom
from .languages import DOCKER_LANGUAGES, local_languages
from .sandbox import DockerSandbox, LocalSandbox

logger = logging.getLogger("algolab.judge")


class Config:
    def __init__(self, environ=os.environ):
        self.api_url = environ.get("JUDGE_API_URL", "http://localhost:8000/api/internal/judge").rstrip("/")
        self.token = environ.get("JUDGE_API_TOKEN", "")
        self.redis_url = environ.get("REDIS_URL", "")
        self.sandbox = environ.get("JUDGE_SANDBOX", "docker")
        self.image = environ.get("JUDGE_SANDBOX_IMAGE", "algolab-sandbox:latest")
        self.runtime = environ.get("JUDGE_DOCKER_RUNTIME") or None
        self.concurrency = max(1, int(environ.get("JUDGE_CONCURRENCY", "2")))
        self.poll_interval = float(environ.get("JUDGE_POLL_INTERVAL", "2"))
        self.queue_submissions = environ.get("JUDGE_QUEUE_SUBMISSIONS", "algolab:queue:submissions")
        self.queue_runs = environ.get("JUDGE_QUEUE_RUNS", "algolab:queue:runs")


class ApiClient:
    def __init__(self, base_url, token, timeout=30):
        self.base_url, self.token, self.timeout = base_url, token, timeout

    def _post(self, endpoint, payload):
        req = urllib.request.Request(
            f"{self.base_url}/{endpoint}/",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "X-Judge-Token": self.token,
                     "User-Agent": f"algolab-judge/{socket.gethostname()}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = resp.read()
            return resp.status, (json.loads(body) if body else None)

    def claim(self, kind=None, job_id=None):
        payload = {} if job_id is None else {"kind": kind, "id": job_id}
        status, data = self._post("claim", payload)
        return data if status == 200 else None

    def submit_result(self, payload, attempts=5):
        delay = 1
        for attempt in range(attempts):
            try:
                self._post("result", payload)
                return True
            except urllib.error.HTTPError as exc:
                if exc.code == 409:  # job no longer running (e.g. rejudged meanwhile)
                    logger.warning("result for %s %s rejected: not running", payload["kind"], payload["id"])
                    return False
                logger.warning("result upload failed (HTTP %s), retrying", exc.code)
            except (urllib.error.URLError, OSError) as exc:
                logger.warning("result upload failed (%s), retrying", exc)
            time.sleep(delay)
            delay = min(delay * 2, 30)
        return False


class Queue:
    """Consumer side of the Redis queue. Falls back to polling without Redis."""

    def __init__(self, config):
        self.keys = [config.queue_runs, config.queue_submissions]
        self.client = None
        if config.redis_url:
            import redis

            self.client = redis.Redis.from_url(config.redis_url, socket_timeout=10, socket_connect_timeout=5)

    def pop(self, timeout):
        if self.client is None:
            return None
        try:
            item = self.client.blpop(self.keys, timeout=max(1, int(timeout)))
        except Exception as exc:  # noqa: BLE001 - keep working via polling
            logger.warning("redis unavailable (%s); polling backend instead", exc)
            time.sleep(timeout)
            return None
        if not item:
            return None
        try:
            ref = json.loads(item[1])
            return ref["kind"], int(ref["id"])
        except (ValueError, KeyError, TypeError):
            logger.error("discarding malformed queue item %r", item[1])
            return None


def build_sandbox_factory(config):
    if config.sandbox == "docker":
        return (lambda memory_mb: DockerSandbox(config.image, memory_mb, runtime=config.runtime)), DOCKER_LANGUAGES
    if config.sandbox == "local":
        LocalSandbox()  # raises unless explicitly allowed
        logger.warning("!!! LOCAL SANDBOX: user code runs WITHOUT isolation. Development use only. !!!")
        return (lambda memory_mb: LocalSandbox()), local_languages()
    raise SystemExit(f"unknown JUDGE_SANDBOX={config.sandbox!r}")


def process_job(job, api, factory, languages):
    started = time.monotonic()
    if job["kind"] == "run":
        result = run_custom(job, factory, languages)
        label = result["status"]
    else:
        result = judge_submission(job, factory, languages)
        label = result["verdict"]
    api.submit_result(result)
    logger.info("%s %s -> %s (%.2fs)", job["kind"], job["id"], label, time.monotonic() - started)


def worker_loop(config, api, queue, factory, languages, stop):
    while not stop.is_set():
        try:
            ref = queue.pop(config.poll_interval)
            job = api.claim(*ref) if ref else api.claim()
            if job is None:
                if queue.client is None:
                    stop.wait(config.poll_interval)
                continue
            process_job(job, api, factory, languages)
        except (urllib.error.URLError, OSError) as exc:
            logger.warning("backend unreachable: %s", exc)
            stop.wait(config.poll_interval * 2)
        except Exception:  # noqa: BLE001 - never let one job kill the worker
            logger.exception("unexpected worker error")
            stop.wait(config.poll_interval)


def main():
    logging.basicConfig(level=os.environ.get("JUDGE_LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = Config()
    if not config.token:
        raise SystemExit("JUDGE_API_TOKEN is required")
    factory, languages = build_sandbox_factory(config)
    api = ApiClient(config.api_url, config.token)
    stop = threading.Event()

    def shutdown(*_):
        logger.info("shutting down after current jobs finish")
        stop.set()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    logger.info("judge worker started: sandbox=%s concurrency=%s redis=%s", config.sandbox, config.concurrency,
                bool(config.redis_url))
    threads = [
        threading.Thread(target=worker_loop, args=(config, api, Queue(config), factory, languages, stop), daemon=True)
        for _ in range(config.concurrency)
    ]
    for t in threads:
        t.start()
    while any(t.is_alive() for t in threads):
        for t in threads:
            t.join(timeout=1)


if __name__ == "__main__":
    main()
