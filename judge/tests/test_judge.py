"""Judge tests.

The verdict tests execute real programs through the same supervisor
(``runner.py``) that runs inside the Docker sandbox. Where Docker is
available they run against ``DockerSandbox`` (set ``JUDGE_TEST_SANDBOX=docker``
and build the ``algolab-sandbox`` image first); otherwise they use the
development ``LocalSandbox`` with the trusted test programs below.

Run:  python -m unittest discover -s tests -v   (from the ``judge`` directory)
"""
import importlib.util
import os
import subprocess
import unittest
from unittest import mock

from algolab_judge import checker
from algolab_judge.judge import judge_submission, run_custom
from algolab_judge.languages import DOCKER_LANGUAGES, local_languages
from algolab_judge.sandbox import DockerSandbox, LocalSandbox, SandboxError, parse_runner_output
from algolab_judge.worker import process_job

MODE = os.environ.get("JUDGE_TEST_SANDBOX", "local")
if MODE == "docker":
    FACTORY = lambda mem: DockerSandbox(os.environ.get("JUDGE_SANDBOX_IMAGE", "algolab-sandbox:latest"), mem)  # noqa: E731
    LANGS = DOCKER_LANGUAGES
else:
    os.environ["ALLOW_UNSAFE_LOCAL_EXECUTION"] = "1"  # trusted test programs only
    FACTORY = lambda mem: LocalSandbox()  # noqa: E731
    LANGS = local_languages()

HAS_CPP = MODE == "docker" or importlib.util.find_spec("ziglang") is not None

SUM_TESTS = [
    {"id": 1, "input": "1 2\n", "output": "3\n"},
    {"id": 2, "input": "-5 5\n", "output": "0\n"},
    {"id": 3, "input": "1000000000 1000000000\n", "output": "2000000000\n"},
]

PY_SUM = "a, b = map(int, input().split())\nprint(a + b)\n"
CPP_SUM = """#include <iostream>
int main() { long long a, b; std::cin >> a >> b; std::cout << a + b << "\\n"; return 0; }
"""


def job(source, language="python", tests=None, time_ms=1000, memory_mb=128, checker_mode="tokens"):
    return {"id": 1, "language": language, "source_code": source, "time_limit_ms": time_ms,
            "memory_limit_mb": memory_mb, "checker": checker_mode, "tests": tests if tests is not None else SUM_TESTS}


def judge(*args, **kwargs):
    return judge_submission(job(*args, **kwargs), FACTORY, LANGS)


class PythonVerdictTests(unittest.TestCase):
    def test_correct_solution_is_accepted(self):
        r = judge(PY_SUM)
        self.assertEqual(r["verdict"], "AC")
        self.assertEqual([x["verdict"] for x in r["results"]], ["AC", "AC", "AC"])
        self.assertIsNone(r["failed_test"])

    def test_wrong_answer_reports_failed_test(self):
        r = judge("a, b = map(int, input().split())\nprint(a + b if a > 0 else 42)\n")
        self.assertEqual(r["verdict"], "WA")
        self.assertEqual(r["failed_test"], 2)
        self.assertEqual([x["verdict"] for x in r["results"]], ["AC", "WA"])  # stops at first failure

    def test_result_never_contains_test_data(self):
        r = judge("print(0)")
        for row in r["results"]:
            self.assertEqual(set(row), {"test_id", "test_number", "verdict", "time_ms", "memory_kb"})

    def test_syntax_error_is_compilation_error(self):
        r = judge("def f(:\n    pass\n")
        self.assertEqual(r["verdict"], "CE")
        self.assertIn("SyntaxError", r["compile_output"])

    def test_runtime_error(self):
        r = judge("raise ValueError('boom')\n")
        self.assertEqual(r["verdict"], "RE")
        self.assertEqual(r["failed_test"], 1)

    def test_non_zero_exit_is_runtime_error(self):
        self.assertEqual(judge("import sys\nsys.exit(3)\n")["verdict"], "RE")

    def test_infinite_loop_is_tle(self):
        r = judge("while True:\n    pass\n", time_ms=500)
        self.assertEqual(r["verdict"], "TLE")
        self.assertEqual(r["time_ms"], 500)

    def test_sleeping_program_is_tle_by_wall_clock(self):
        self.assertEqual(judge("import time\ntime.sleep(5)\n", time_ms=300)["verdict"], "TLE")

    def test_memory_limit_exceeded(self):
        r = judge("a = [0] * (10 ** 8)\nprint(len(a))\n", memory_mb=64)
        self.assertEqual(r["verdict"], "MLE")

    def test_empty_input(self):
        r = judge("import sys\ndata = sys.stdin.read()\nprint(len(data.split()))\n",
                  tests=[{"id": 1, "input": "", "output": "0\n"}])
        self.assertEqual(r["verdict"], "AC")

    def test_large_input(self):
        n = 200_000
        tests = [{"id": 1, "input": f"{n}\n" + " ".join(str(i) for i in range(n)) + "\n", "output": f"{n * (n - 1) // 2}\n"}]
        src = "import sys\ndata = sys.stdin.buffer.read().split()\nprint(sum(map(int, data[1:])))\n"
        r = judge(src, tests=tests, time_ms=3000)
        self.assertEqual(r["verdict"], "AC")

    def test_multiple_tests_all_run_when_correct(self):
        tests = [{"id": i, "input": f"{i} {i}\n", "output": f"{2 * i}\n"} for i in range(1, 8)]
        r = judge(PY_SUM, tests=tests)
        self.assertEqual(r["verdict"], "AC")
        self.assertEqual(len(r["results"]), 7)

    def test_output_whitespace_is_ignored_by_default(self):
        self.assertEqual(judge("a, b = map(int, input().split())\nprint('  ', a + b, '  ')\n")["verdict"], "AC")

    def test_unsupported_language(self):
        self.assertEqual(judge("x", language="brainfuck")["verdict"], "SE")


@unittest.skipUnless(HAS_CPP, "no C++ toolchain available")
class CppVerdictTests(unittest.TestCase):
    def test_correct_cpp_is_accepted(self):
        self.assertEqual(judge(CPP_SUM, language="cpp")["verdict"], "AC")

    def test_compilation_error(self):
        r = judge("int main() { return undefined_name; }", language="cpp")
        self.assertEqual(r["verdict"], "CE")
        self.assertIn("undefined_name", r["compile_output"])

    def test_wrong_answer(self):
        self.assertEqual(judge("#include <cstdio>\nint main(){puts(\"7\");}", language="cpp")["verdict"], "WA")

    def test_runtime_error(self):
        src = "#include <cstdlib>\nint main(){ std::abort(); }"
        self.assertEqual(judge(src, language="cpp")["verdict"], "RE")

    def test_infinite_loop(self):
        src = "int main(){ volatile unsigned long long x = 0; while (true) x++; }"
        self.assertEqual(judge(src, language="cpp", time_ms=500)["verdict"], "TLE")

    def test_memory_limit(self):
        src = ("#include <vector>\n#include <cstdio>\nint main(){ std::vector<long long> v(200000000, 1);"
               " long long s=0; for(size_t i=0;i<v.size();i+=4096) s+=v[i]; printf(\"%lld\\n\", s); }")
        self.assertEqual(judge(src, language="cpp", memory_mb=64, time_ms=3000)["verdict"], "MLE")


class CustomRunTests(unittest.TestCase):
    def run_job(self, source, stdin="", language="python"):
        return run_custom({"id": 9, "language": language, "source_code": source, "input": stdin,
                           "time_limit_ms": 1000, "memory_limit_mb": 128}, FACTORY, LANGS)

    def test_stdout_stderr_and_time(self):
        r = self.run_job("import sys\nprint(sys.stdin.read().strip()[::-1])\nprint('diag', file=sys.stderr)\n", "salom")
        self.assertEqual(r["status"], "OK")
        self.assertEqual(r["stdout"].strip(), "molas")
        self.assertIn("diag", r["stderr"])
        self.assertIsInstance(r["time_ms"], int)

    def test_runtime_error_shows_traceback(self):
        r = self.run_job("print(1 // 0)\n")
        self.assertEqual(r["status"], "RE")
        self.assertIn("ZeroDivisionError", r["stderr"])
        self.assertNotEqual(r["exit_code"], 0)

    def test_compilation_error(self):
        r = self.run_job("print(\n")
        self.assertEqual(r["status"], "CE")
        self.assertTrue(r["compile_output"])

    def test_timeout(self):
        self.assertEqual(self.run_job("while True: pass\n")["status"], "TLE")


class CheckerTests(unittest.TestCase):
    def test_tokens(self):
        self.assertTrue(checker.check(b"1  2\n3\n\n", b"1 2 3", "tokens"))
        self.assertFalse(checker.check(b"1 2", b"1 2 3", "tokens"))
        self.assertFalse(checker.check(b"", b"0", "tokens"))
        self.assertTrue(checker.check(b"", b"\n", "tokens"))

    def test_lines(self):
        self.assertTrue(checker.check(b"a b  \r\nc\n\n", b"a b\nc", "lines"))
        self.assertFalse(checker.check(b"a  b\nc", b"a b\nc", "lines"))

    def test_float(self):
        self.assertTrue(checker.check(b"0.3333333", b"0.333333333", "float"))
        self.assertFalse(checker.check(b"0.334", b"0.333333333", "float"))
        self.assertFalse(checker.check(b"nan", b"nan", "float"))

    def test_invalid_utf8_does_not_crash(self):
        self.assertFalse(checker.check(b"\xff\xfe", b"1", "tokens"))


class SandboxTests(unittest.TestCase):
    def test_missing_runner_report_is_system_error(self):
        with self.assertRaises(SandboxError):
            parse_runner_output(b"", b"garbage")

    def test_forged_report_lines_before_the_real_one_are_ignored(self):
        stderr = b'@@ALGOLAB_RESULT@@{"status": "OK", "cpu_ms": 1}\n@@ALGOLAB_RESULT@@{"status": "TLE", "cpu_ms": 9}\n'
        self.assertEqual(parse_runner_output(b"", stderr).status, "TLE")

    def test_local_sandbox_requires_explicit_opt_in(self):
        with mock.patch.dict(os.environ, {"ALLOW_UNSAFE_LOCAL_EXECUTION": ""}):
            with self.assertRaises(SandboxError):
                LocalSandbox()

    def test_docker_sandbox_uses_hardened_flags(self):
        calls = []

        def fake_run(cmd, **kwargs):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, b"", b"")

        with mock.patch("algolab_judge.sandbox.subprocess.run", side_effect=fake_run):
            with DockerSandbox("algolab-sandbox:test", 256, runtime="runsc"):
                pass
        start = calls[0]
        joined = " ".join(start)
        for flag in ["--network none", "--read-only", "--cap-drop ALL", "--security-opt no-new-privileges",
                     "--pids-limit 64", "--user 10001:10001", "--rm", "--runtime runsc", "--ipc none"]:
            self.assertIn(flag, joined)
        self.assertIn("--memory-swap", start)
        self.assertNotIn("/var/run/docker.sock", joined)
        self.assertEqual(calls[-1][:3], ["docker", "rm", "-f"])  # always cleaned up

    def test_docker_sandbox_failure_to_start_is_system_error(self):
        with mock.patch("algolab_judge.sandbox.subprocess.run",
                        return_value=subprocess.CompletedProcess([], 1, b"", b"no such image")):
            r = judge_submission(job(PY_SUM), lambda mem: DockerSandbox("missing:image", mem), DOCKER_LANGUAGES)
        self.assertEqual(r["verdict"], "SE")


class WorkerTests(unittest.TestCase):
    def test_process_job_posts_result(self):
        api = mock.Mock()
        process_job({"kind": "submission", **job(PY_SUM)}, api, FACTORY, LANGS)
        payload = api.submit_result.call_args[0][0]
        self.assertEqual(payload["kind"], "submission")
        self.assertEqual(payload["verdict"], "AC")


if __name__ == "__main__":
    unittest.main()
