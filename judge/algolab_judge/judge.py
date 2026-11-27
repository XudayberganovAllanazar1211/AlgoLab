"""Judging logic: compile once, run every test, aggregate a verdict.

This module is pure with respect to I/O other than the sandbox, so it can be
unit-tested with any sandbox implementation.
"""
import logging

from .checker import check
from .sandbox import SandboxError

logger = logging.getLogger(__name__)

COMPILE_OUTPUT_LIMIT = 16 * 1024
OUTPUT_LIMIT = 64 * 1024 * 1024
RUN_STDOUT_LIMIT = 64 * 1024

# Runner status -> submission verdict (OK is decided by the checker).
STATUS_TO_VERDICT = {"TLE": "TLE", "MLE": "MLE", "RE": "RE", "OLE": "RE", "SE": "SE"}


def _compile(sandbox, lang, source):
    sandbox.write_file(lang.source, source.encode("utf-8"))
    if not lang.compile:
        return None
    outcome = sandbox.run(list(lang.compile), b"", time_ms=lang.compile_time_ms, memory_mb=1024,
                          output_limit=1024 * 1024, address_slack_mb=1024)
    if outcome.status == "OK":
        return None
    message = (outcome.stderr or "").strip()
    if outcome.status == "TLE":
        message = "Kompilyatsiya vaqti limitdan oshdi.\n" + message
    elif outcome.status == "MLE":
        message = "Kompilyatsiya uchun xotira yetmadi.\n" + message
    return message[:COMPILE_OUTPUT_LIMIT] or "Kompilyatsiya xatosi."


def judge_submission(job, sandbox_factory, languages):
    """Return the result payload for the internal API ``result`` endpoint."""
    result = {"kind": "submission", "id": job["id"], "results": [], "compile_output": "", "error_message": ""}
    lang = languages.get(job["language"])
    if lang is None:
        return {**result, "verdict": "SE", "error_message": f"unsupported language {job['language']}"}
    tests = job.get("tests") or []
    if not tests:
        return {**result, "verdict": "SE", "error_message": "problem has no tests"}

    time_ms, memory_mb = int(job["time_limit_ms"]), int(job["memory_limit_mb"])
    try:
        with sandbox_factory(memory_mb) as sandbox:
            compile_error = _compile(sandbox, lang, job["source_code"])
            if compile_error is not None:
                return {**result, "verdict": "CE", "compile_output": compile_error}

            verdict, failed, max_time, max_mem = "AC", None, 0, 0
            for number, test in enumerate(tests, start=1):
                outcome = sandbox.run(list(lang.run), test["input"].encode("utf-8"), time_ms=time_ms, memory_mb=memory_mb,
                                      output_limit=OUTPUT_LIMIT, address_slack_mb=lang.address_slack_mb)
                if outcome.status == "OK":
                    ok = check(outcome.stdout, test["output"].encode("utf-8"), job.get("checker", "tokens"))
                    test_verdict = "AC" if ok else "WA"
                else:
                    test_verdict = STATUS_TO_VERDICT.get(outcome.status, "SE")
                shown_time = min(outcome.cpu_ms, time_ms) if test_verdict != "TLE" else time_ms
                shown_mem = min(outcome.memory_kb, memory_mb * 1024) if test_verdict != "MLE" else memory_mb * 1024
                result["results"].append({"test_id": test.get("id"), "test_number": number, "verdict": test_verdict,
                                          "time_ms": shown_time, "memory_kb": shown_mem})
                max_time, max_mem = max(max_time, shown_time), max(max_mem, shown_mem)
                if test_verdict == "SE":
                    result["error_message"] = (outcome.stderr or "")[:2000]
                if test_verdict != "AC":
                    verdict, failed = test_verdict, number
                    break
            return {**result, "verdict": verdict, "failed_test": failed, "time_ms": max_time, "memory_kb": max_mem}
    except SandboxError as exc:
        logger.exception("sandbox failure while judging submission %s", job["id"])
        return {**result, "verdict": "SE", "error_message": str(exc)[:2000]}


def run_custom(job, sandbox_factory, languages):
    """Execute code with custom input. Never compares output."""
    base = {"kind": "run", "id": job["id"], "stdout": "", "stderr": "", "compile_output": ""}
    lang = languages.get(job["language"])
    if lang is None:
        return {**base, "status": "SE", "stderr": "unsupported language"}
    time_ms, memory_mb = int(job["time_limit_ms"]), int(job["memory_limit_mb"])
    try:
        with sandbox_factory(memory_mb) as sandbox:
            compile_error = _compile(sandbox, lang, job["source_code"])
            if compile_error is not None:
                return {**base, "status": "CE", "compile_output": compile_error}
            outcome = sandbox.run(list(lang.run), (job.get("input") or "").encode("utf-8"), time_ms=time_ms,
                                  memory_mb=memory_mb, output_limit=RUN_STDOUT_LIMIT * 4,
                                  address_slack_mb=lang.address_slack_mb)
            status = {"OK": "OK", "OLE": "RE"}.get(outcome.status, outcome.status)
            stdout = outcome.stdout[:RUN_STDOUT_LIMIT].decode("utf-8", "replace")
            if outcome.status == "OLE":
                stdout += "\n... (chiqish hajmi limitdan oshdi)"
            return {**base, "status": status, "stdout": stdout, "stderr": outcome.stderr, "exit_code": outcome.exit_code,
                    "time_ms": min(outcome.cpu_ms, time_ms) if status != "TLE" else time_ms,
                    "memory_kb": outcome.memory_kb}
    except SandboxError as exc:
        logger.exception("sandbox failure for custom run %s", job["id"])
        return {**base, "status": "SE", "stderr": str(exc)[:2000]}
