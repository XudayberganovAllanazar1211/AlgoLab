# The AlgoLab judge

The judge is an independent service in `judge/`. It does not use Judge0 and has no Django dependency. It talks to the backend only through the internal HTTP API.

## Flow

```
user ── POST /api/submissions/ ──► Django: validate, store Submission(PENDING)
                                        │ on commit: RPUSH algolab:queue:submissions {"kind","id"}
                                        ▼
                                     Redis ──BLPOP──► judge worker thread
                                                         │ POST /api/internal/judge/claim/ {kind,id}
                                                         │   (atomic PENDING→RUNNING, returns source + tests)
                                                         ▼
                                         docker run (sandbox) ─► write source ─► compile ─► run test 1..n
                                                         │ compare output (checker), stop at first failure
                                                         ▼
                                         POST /api/internal/judge/result/ ─► Django stores verdict,
                                                                              SubmissionResult rows,
                                                                              recomputes contest standings
frontend polls GET /api/submissions/{id}/ until the verdict is final
```

The database is the source of truth. If Redis is down or a message is lost, the job stays PENDING. Whenever a worker has nothing in the queue it calls `claim` without an id, which picks the oldest pending job. That covers the Redis outage case, and it also re-claims jobs that have been RUNNING for longer than `JUDGE_STALE_SECONDS`, for example after a worker crash. Claims use a conditional `UPDATE ... WHERE verdict='PENDING'`, so two workers can never judge the same job at the same time.

Custom runs (`/api/runs/`) go through exactly the same sandbox. They use a separate, higher-priority queue and are stored in `CustomRun`. They never create submissions and never affect ratings.

## Verdicts

| Supervisor status | Verdict |
|---|---|
| Exit 0, output matches | AC |
| Exit 0, output differs | WA |
| CPU time above the limit, `SIGXCPU`, or wall time above `max(2·TL, TL+1s)` | TLE |
| Peak RSS above the limit, or `MemoryError` / `std::bad_alloc` | MLE |
| Non-zero exit or killed by a signal | RE |
| Output larger than 64 MB | RE |
| Compiler or `py_compile` failed, including compile timeout | CE |
| Infrastructure failure: Docker unavailable, missing report | SE |

Tests run in order and judging stops at the first non-AC test. The reported time and memory are the maxima over the tests that ran. Each per-test row contains only the test number, verdict, time and memory, never any test data.

## Sandbox (production: `DockerSandbox`)

One container per job, created from `algolab-sandbox:latest` (`judge/sandbox/Dockerfile`: Python 3.12, g++, and the supervisor):

| Control | Setting |
|---|---|
| Network | `--network none` |
| Filesystem | `--read-only` root; writable tmpfs only: `/box` (code and binary, 256 MB) and `/tmp` (`noexec`, 128 MB), both `nosuid,nodev` |
| User | uid/gid 10001, never root |
| Privileges | `--cap-drop ALL`, `--security-opt no-new-privileges`, `--ipc none` |
| Processes | `--pids-limit 64`, which stops fork bombs |
| Memory | `--memory` = `--memory-swap` = max(limit + 128 MB, 768 MB), so there is no swap and the compiler still fits; the per-program limit is enforced by the supervisor |
| CPU | `--cpus 1` |
| Files | `--ulimit nofile=128`, `core=0` |
| Lifetime | PID 1 is `sleep 900` with `--rm`, so the container removes itself even if the worker dies; the worker also runs `docker rm -f` in a `finally` block |
| Optional | `JUDGE_DOCKER_RUNTIME=runsc` to use gVisor |

Inside the container every command runs through `algolab-runner` (`judge/algolab_judge/runner.py`). It adds per-run rlimits: `RLIMIT_CPU`, `RLIMIT_AS` (limit plus a language-specific slack), `RLIMIT_STACK`, `RLIMIT_FSIZE`, `RLIMIT_NOFILE` and `RLIMIT_CORE`. It also enforces a wall-clock timer, kills the whole process group, and finally kills every remaining process of the sandbox user. That last step means background processes cannot leak from one test into the next. The supervisor writes its report as the last stderr line, after all user processes are dead. Forged earlier lines are ignored.

The worker never mounts host paths into the sandbox. Source code and test input reach the container through `docker exec -i` on stdin. The expected output never enters the container, so user code cannot read it.

Only the worker container has `/var/run/docker.sock`. Django has no Docker access, and no other component can start containers. Anyone who can reach the Docker socket effectively has root on that host. Run the worker on a host you trust, and preferably a dedicated one.

## Development sandbox (`LocalSandbox`)

`JUDGE_SANDBOX=local` together with `ALLOW_UNSAFE_LOCAL_EXECUTION=1` runs the same supervisor directly on the host. On Windows it enforces limits by polling memory and CPU with Win32 calls. It provides **no isolation** and refuses to start without the explicit opt-in. It exists so that the compile → run → compare → aggregate pipeline can be developed and tested on machines without Docker. For C++ it uses `zig c++` from the `ziglang` pip package, plus a `<bits/stdc++.h>` shim.

## Verification status

The following were tested and pass. The local sandbox ran real programs in each case:

- Correct Python and C++ solutions get AC, including multiple tests.
- WA reports the number of the failing test.
- Python syntax errors and C++ compilation errors get CE with the compiler output.
- Runtime errors get RE: a Python exception, a non-zero exit code, and C++ `abort()`.
- Infinite loops (Python and C++) and a sleeping program get TLE.
- Large allocations get MLE in Python and C++.
- Empty input and large input (200 000 numbers) are handled correctly.
- The full end-to-end path was exercised: browser → API → worker → verdict.
- Docker command construction was tested by asserting that every hardening flag is present and that cleanup always runs. A failure to start Docker yields SE.

**Not yet verified:** running the Docker sandbox itself, because Docker was not available in the build environment. That includes the Linux branch of the supervisor (rlimits and `wait4`) and fork-bomb containment through `--pids-limit`. After deploying, run this on a Docker host:

```bash
docker build -t algolab-sandbox:latest -f judge/sandbox/Dockerfile judge
cd judge && JUDGE_TEST_SANDBOX=docker python -m unittest discover -s tests -v
```
