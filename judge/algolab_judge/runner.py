#!/usr/bin/env python3
"""AlgoLab in-sandbox supervisor.

This file is copied into the sandbox image as ``/usr/local/bin/algolab-runner``
and executed *inside* the disposable, network-less container for every
compilation and every test. It only uses the standard library.

Usage::

    algolab-runner --time-ms 1000 --memory-mb 256 --output-limit 67108864 \
        --workdir /tmp -- ./main

The program reads its stdin from the runner's stdin. When the program has
finished, the runner writes the program's stdout (capped) to its own stdout
and, as the very last line on stderr, a JSON report prefixed by ``MARKER``::

    {"status": "OK|TLE|MLE|RE|OLE|SE", "exit_code": 0, "signal": null,
     "cpu_ms": 12, "wall_ms": 30, "memory_kb": 9000, "stderr": "..."}

Defence in depth on Linux (the container itself is the main boundary):
RLIMIT_CPU, RLIMIT_AS, RLIMIT_FSIZE, RLIMIT_NOFILE, RLIMIT_CORE, a wall-clock
timer, killing the whole process group, and (inside the sandbox image only)
killing every leftover process of the sandbox user after each run.

On Windows (local development mode only) a polling fallback enforces the wall
time and memory limits using Win32 APIs via ctypes.
"""
import argparse
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time

MARKER = "@@ALGOLAB_RESULT@@"
STDERR_KEEP = 8 * 1024
MEMORY_ERROR_SIGNATURES = ("MemoryError", "std::bad_alloc", "Cannot allocate memory", "out of memory")


def parse_args(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--time-ms", type=int, required=True)
    parser.add_argument("--memory-mb", type=int, required=True)
    parser.add_argument("--address-slack-mb", type=int, default=64)
    parser.add_argument("--output-limit", type=int, default=64 * 1024 * 1024)
    parser.add_argument("--workdir", default=None)
    parser.add_argument("--max-processes", type=int, default=0, help="RLIMIT_NPROC (0 = do not set)")
    parser.add_argument("cmd", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.cmd and args.cmd[0] == "--":
        args.cmd = args.cmd[1:]
    if not args.cmd:
        parser.error("missing command")
    return args


def wall_limit_ms(time_ms):
    return max(2 * time_ms, time_ms + 1000)


def classify(*, timed_out, cpu_ms, time_ms, memory_kb, memory_mb, exit_code, sig, stderr, output_exceeded):
    if timed_out or cpu_ms > time_ms:
        return "TLE"
    if hasattr(signal, "SIGXCPU") and sig == signal.SIGXCPU:
        return "TLE"
    if output_exceeded or (hasattr(signal, "SIGXFSZ") and sig == signal.SIGXFSZ):
        return "OLE"
    if memory_kb > memory_mb * 1024:
        return "MLE"
    if exit_code != 0 or sig:
        if any(s in stderr for s in MEMORY_ERROR_SIGNATURES):
            return "MLE"
        return "RE"
    return "OK"


def _read_capped(path, limit):
    try:
        with open(path, "rb") as fh:
            return fh.read(limit + 1)
    except OSError:
        return b""


# --------------------------------------------------------------------------- POSIX

def run_posix(args, out_path, err_path):
    import resource

    cpu_seconds = max(1, math.ceil(args.time_ms / 1000))
    address_limit = (args.memory_mb + args.address_slack_mb) * 1024 * 1024

    def cap(kind, soft, hard):
        # Never ask for more than the current hard limit (e.g. a Docker
        # --ulimit); raising it is not permitted and would abort every run.
        current_hard = resource.getrlimit(kind)[1]
        if current_hard != resource.RLIM_INFINITY:
            soft, hard = min(soft, current_hard), min(hard, current_hard)
        resource.setrlimit(kind, (soft, hard))

    def limit_child():
        os.setsid()
        cap(resource.RLIMIT_CPU, cpu_seconds, cpu_seconds + 1)
        cap(resource.RLIMIT_AS, address_limit, address_limit)
        cap(resource.RLIMIT_STACK, address_limit, address_limit)
        cap(resource.RLIMIT_FSIZE, args.output_limit, args.output_limit)
        cap(resource.RLIMIT_CORE, 0, 0)
        cap(resource.RLIMIT_NOFILE, 64, 64)
        if args.max_processes:
            cap(resource.RLIMIT_NPROC, args.max_processes, args.max_processes)

    timed_out = threading.Event()
    start = time.monotonic()
    with open(out_path, "wb") as out, open(err_path, "wb") as err:
        try:
            proc = subprocess.Popen(
                args.cmd, stdin=sys.stdin.fileno(), stdout=out, stderr=err,
                preexec_fn=limit_child, close_fds=True, cwd=args.workdir_exec,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
                     "PYTHONUNBUFFERED": "0", "HOME": "/tmp"},
            )
        except OSError as exc:
            status = "MLE" if getattr(exc, "errno", None) == 12 else "RE"
            return {"status": status, "exit_code": None, "signal": None, "cpu_ms": 0, "wall_ms": 0,
                    "memory_kb": 0, "stderr": f"exec failed: {exc}"}

        def on_timeout():
            timed_out.set()
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                pass

        timer = threading.Timer(wall_limit_ms(args.time_ms) / 1000.0, on_timeout)
        timer.start()
        try:
            _, raw_status, usage = os.wait4(proc.pid, 0)
        finally:
            timer.cancel()
        wall_ms = int((time.monotonic() - start) * 1000)
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # stray children
        except OSError:
            pass
        proc.returncode = 0

    cpu_ms = int((usage.ru_utime + usage.ru_stime) * 1000)
    memory_kb = int(usage.ru_maxrss)  # kilobytes on Linux
    sig = os.WTERMSIG(raw_status) if os.WIFSIGNALED(raw_status) else None
    exit_code = os.WEXITSTATUS(raw_status) if os.WIFEXITED(raw_status) else None
    return {"timed_out": timed_out.is_set(), "cpu_ms": cpu_ms, "wall_ms": wall_ms, "memory_kb": memory_kb,
            "exit_code": exit_code, "signal": sig}


def kill_sandbox_leftovers():
    """Inside the sandbox image only: kill every other process of our uid except PID 1."""
    if os.environ.get("ALGOLAB_SANDBOX") != "1" or not os.path.isdir("/proc"):
        return
    me, uid = os.getpid(), os.getuid()
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        pid = int(entry)
        if pid in (1, me):
            continue
        try:
            if os.stat(f"/proc/{pid}").st_uid == uid:
                os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


# --------------------------------------------------------------------------- Windows (dev only)

def run_windows(args, out_path, err_path):
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    psapi = ctypes.WinDLL("psapi")
    kernel32 = ctypes.WinDLL("kernel32")

    def memory_kb(handle):
        counters = PMC()
        counters.cb = ctypes.sizeof(PMC)
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return int(max(counters.PeakWorkingSetSize, counters.PeakPagefileUsage) // 1024)
        return 0

    def cpu_ms(handle):
        c, e, k, u = (wintypes.FILETIME() for _ in range(4))
        if kernel32.GetProcessTimes(handle, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
            to100ns = lambda ft: (ft.dwHighDateTime << 32) | ft.dwLowDateTime  # noqa: E731
            return int((to100ns(k) + to100ns(u)) / 10000)
        return 0

    limit_kb = args.memory_mb * 1024
    wall_limit = wall_limit_ms(args.time_ms) / 1000.0
    timed_out = killed_for_memory = False
    peak = cpu = 0
    start = time.monotonic()
    with open(out_path, "wb") as out, open(err_path, "wb") as err:
        proc = subprocess.Popen(args.cmd, stdin=sys.stdin, stdout=out, stderr=err, cwd=args.workdir_exec)
        handle = int(proc._handle)  # noqa: SLF001
        while proc.poll() is None:
            peak = max(peak, memory_kb(handle))
            cpu = cpu_ms(handle)
            elapsed = time.monotonic() - start
            if peak > limit_kb:
                killed_for_memory = True
                proc.kill()
            elif elapsed > wall_limit or cpu > args.time_ms + 200:
                timed_out = True
                proc.kill()
            time.sleep(0.003)
        proc.wait()
        peak = max(peak, memory_kb(handle))
        cpu = max(cpu, cpu_ms(handle))
    wall_ms = int((time.monotonic() - start) * 1000)
    if killed_for_memory:
        peak = max(peak, limit_kb + 1)
    return {"timed_out": timed_out, "cpu_ms": cpu, "wall_ms": wall_ms, "memory_kb": peak,
            "exit_code": proc.returncode, "signal": None}


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    args.workdir_exec = os.getcwd()
    scratch = args.workdir or tempfile.gettempdir()
    fd_out, out_path = tempfile.mkstemp(prefix="out-", dir=scratch)
    fd_err, err_path = tempfile.mkstemp(prefix="err-", dir=scratch)
    os.close(fd_out)
    os.close(fd_err)
    try:
        try:
            raw = run_windows(args, out_path, err_path) if os.name == "nt" else run_posix(args, out_path, err_path)
        except Exception as exc:  # noqa: BLE001
            raw = {"status": "SE", "stderr": f"runner failure: {exc!r}", "cpu_ms": 0, "wall_ms": 0, "memory_kb": 0,
                   "exit_code": None, "signal": None}
        finally:
            if os.name != "nt":
                kill_sandbox_leftovers()

        stdout = _read_capped(out_path, args.output_limit)
        output_exceeded = len(stdout) > args.output_limit
        stderr = _read_capped(err_path, STDERR_KEEP).decode("utf-8", "replace")[:STDERR_KEEP]
        if "status" not in raw:
            raw["status"] = classify(
                timed_out=raw.pop("timed_out"), cpu_ms=raw["cpu_ms"], time_ms=args.time_ms,
                memory_kb=raw["memory_kb"], memory_mb=args.memory_mb, exit_code=raw["exit_code"],
                sig=raw["signal"], stderr=stderr, output_exceeded=output_exceeded,
            )
            raw["stderr"] = stderr
        raw.pop("timed_out", None)
        sys.stdout.buffer.write(stdout[: args.output_limit])
        sys.stdout.buffer.flush()
        sys.stderr.write("\n" + MARKER + json.dumps(raw) + "\n")
        sys.stderr.flush()
    finally:
        for path in (out_path, err_path):
            try:
                os.unlink(path)
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
