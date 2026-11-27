"""Execution sandboxes.

``DockerSandbox`` is the production sandbox: one disposable container per job,
created by the trusted judge worker (the only component with access to the
Docker daemon) with

* no network (``--network none``),
* a read-only root filesystem; the only writable places are two small
  ``tmpfs`` mounts (``/box`` for the code/binary and ``/tmp`` for scratch),
* a non-root user (uid 10001) and ``--cap-drop ALL`` + ``no-new-privileges``,
* cgroup limits on memory (no swap), CPU and number of processes
  (``--pids-limit``, which stops fork bombs),
* low file-descriptor and core-dump ulimits,
* automatic removal (``--rm``, a self-terminating ``sleep`` as PID 1 and an
  explicit ``docker rm -f`` when the job finishes),
* optionally a hardened runtime such as gVisor (``JUDGE_DOCKER_RUNTIME=runsc``).

Every command inside the container is executed through the in-sandbox
supervisor (``runner.py``), which adds per-run rlimits and measures time and
memory.

``LocalSandbox`` runs the same supervisor directly on the host in a temporary
directory. It provides NO isolation and exists only so the judging pipeline
can be developed and tested on machines without Docker. It refuses to start
unless ``ALLOW_UNSAFE_LOCAL_EXECUTION=1`` is set and must never be used with
untrusted code.
"""
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass, field

from .runner import MARKER

logger = logging.getLogger(__name__)

SANDBOX_UID = 10001


class SandboxError(Exception):
    """Infrastructure failure (not the user's fault) -> System Error verdict."""


@dataclass
class Outcome:
    status: str  # OK | TLE | MLE | RE | OLE | SE
    stdout: bytes = b""
    stderr: str = ""
    cpu_ms: int = 0
    wall_ms: int = 0
    memory_kb: int = 0
    exit_code: int | None = None
    extra: dict = field(default_factory=dict)


def parse_runner_output(stdout: bytes, stderr: bytes) -> Outcome:
    text = stderr.decode("utf-8", "replace")
    report = None
    for line in reversed(text.splitlines()):
        if line.startswith(MARKER):
            try:
                report = json.loads(line[len(MARKER):])
            except ValueError:
                report = None
            break
    if report is None:
        raise SandboxError(f"runner produced no report: {text[-500:]}")
    return Outcome(
        status=report.get("status", "SE"),
        stdout=stdout,
        stderr=report.get("stderr", ""),
        cpu_ms=int(report.get("cpu_ms") or 0),
        wall_ms=int(report.get("wall_ms") or 0),
        memory_kb=int(report.get("memory_kb") or 0),
        exit_code=report.get("exit_code"),
    )


class DockerSandbox:
    def __init__(self, image, memory_mb, *, docker_bin="docker", runtime=None, pids_limit=64, cpus="1",
                 box_size_mb=256, tmp_size_mb=128):
        self.image = image
        self.docker = docker_bin
        self.name = f"algolab-sbx-{uuid.uuid4().hex[:16]}"
        # The cgroup limit must also fit the compiler, so it has a floor; the
        # per-program limit is enforced by the runner (rlimits + measurement).
        self.memory_mb = max(memory_mb + 128, 768)
        self.runtime = runtime
        self.pids_limit = pids_limit
        self.cpus = cpus
        self.box_size_mb = box_size_mb
        self.tmp_size_mb = tmp_size_mb
        self.started = False

    def _docker(self, *args, input_bytes=None, timeout=60):
        try:
            return subprocess.run([self.docker, *args], input=input_bytes, capture_output=True, timeout=timeout)
        except FileNotFoundError as exc:
            raise SandboxError("docker CLI not found") from exc

    def __enter__(self):
        cmd = [
            "run", "-d", "--rm", "--name", self.name,
            "--label", "algolab.sandbox=1",
            "--network", "none",
            "--read-only",
            "--tmpfs", f"/box:rw,exec,nosuid,nodev,size={self.box_size_mb}m,uid={SANDBOX_UID},gid={SANDBOX_UID},mode=0700",
            "--tmpfs", f"/tmp:rw,noexec,nosuid,nodev,size={self.tmp_size_mb}m,uid={SANDBOX_UID},gid={SANDBOX_UID},mode=0700",
            "--user", f"{SANDBOX_UID}:{SANDBOX_UID}",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--pids-limit", str(self.pids_limit),
            "--memory", f"{self.memory_mb}m",
            "--memory-swap", f"{self.memory_mb}m",
            "--cpus", str(self.cpus),
            "--ulimit", "nofile=128:128",
            "--ulimit", "core=0",
            "--ipc", "none",
            "--workdir", "/box",
            "--env", "ALGOLAB_SANDBOX=1",
        ]
        if self.runtime:
            cmd += ["--runtime", self.runtime]
        cmd += [self.image, "sleep", "900"]
        res = self._docker(*cmd, timeout=60)
        if res.returncode != 0:
            raise SandboxError(f"could not start sandbox: {res.stderr.decode(errors='replace')[-500:]}")
        self.started = True
        return self

    def __exit__(self, *exc):
        if self.started:
            self._docker("rm", "-f", self.name, timeout=30)
        return False

    def write_file(self, name, content: bytes):
        if "/" in name or name.startswith("."):
            raise SandboxError("invalid file name")
        res = self._docker("exec", "-i", self.name, "sh", "-c", f"cat > /box/{name}", input_bytes=content, timeout=30)
        if res.returncode != 0:
            raise SandboxError(f"could not write file: {res.stderr.decode(errors='replace')[-300:]}")

    def run(self, cmd, stdin: bytes = b"", *, time_ms, memory_mb, output_limit=64 * 1024 * 1024, address_slack_mb=64):
        runner = [
            "/usr/local/bin/algolab-runner", "--time-ms", str(time_ms), "--memory-mb", str(memory_mb),
            "--address-slack-mb", str(address_slack_mb), "--output-limit", str(output_limit), "--workdir", "/tmp", "--",
            *cmd,
        ]
        hard_timeout = (2 * time_ms + 1000) / 1000 + 15
        try:
            res = self._docker("exec", "-i", self.name, *runner, input_bytes=stdin, timeout=hard_timeout)
        except subprocess.TimeoutExpired:
            return Outcome(status="TLE", cpu_ms=time_ms, wall_ms=int(hard_timeout * 1000))
        return parse_runner_output(res.stdout, res.stderr)


class LocalSandbox:
    """UNSAFE development fallback. See module docstring."""

    def __init__(self, *_, **__):
        if os.environ.get("ALLOW_UNSAFE_LOCAL_EXECUTION") != "1":
            raise SandboxError("LocalSandbox is disabled. Set ALLOW_UNSAFE_LOCAL_EXECUTION=1 for trusted local testing only.")
        self.dir = None

    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix="algolab-local-")
        return self

    def __exit__(self, *exc):
        shutil.rmtree(self.dir, ignore_errors=True)
        return False

    def write_file(self, name, content: bytes):
        with open(os.path.join(self.dir, name), "wb") as fh:
            fh.write(content)

    def run(self, cmd, stdin: bytes = b"", *, time_ms, memory_mb, output_limit=64 * 1024 * 1024, address_slack_mb=64):
        runner = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runner.py")
        local_exe = os.path.join(self.dir, cmd[0])
        if os.path.isfile(local_exe):  # Windows resolves relative programs against the parent's cwd
            cmd = [local_exe, *cmd[1:]]
        full = [sys.executable, runner, "--time-ms", str(time_ms), "--memory-mb", str(memory_mb),
                "--address-slack-mb", str(address_slack_mb), "--output-limit", str(output_limit), "--", *cmd]
        hard_timeout = (2 * time_ms + 1000) / 1000 + 30
        try:
            res = subprocess.run(full, input=stdin, capture_output=True, timeout=hard_timeout, cwd=self.dir)
        except subprocess.TimeoutExpired:
            return Outcome(status="TLE", cpu_ms=time_ms)
        return parse_runner_output(res.stdout, res.stderr)
