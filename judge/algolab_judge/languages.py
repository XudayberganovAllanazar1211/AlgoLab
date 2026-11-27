"""Language definitions: source file name, compile and run commands.

Commands are relative to the sandbox working directory (``/box`` in Docker).
The local development sandbox swaps the toolchain for what is available on
the host (current Python interpreter, ``zig c++`` from the ``ziglang`` pip
package as a GCC-compatible C++ compiler).
"""
import os
import sys
from dataclasses import dataclass


COMPAT_INCLUDE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "compat")


@dataclass(frozen=True)
class Language:
    key: str
    source: str
    compile: tuple | None
    run: tuple
    compile_time_ms: int = 20000
    address_slack_mb: int = 64


DOCKER_LANGUAGES = {
    "python": Language(
        key="python",
        source="main.py",
        compile=("python3", "-m", "py_compile", "main.py"),
        run=("python3", "-B", "main.py"),
        compile_time_ms=10000,
        address_slack_mb=96,
    ),
    "cpp": Language(
        key="cpp",
        source="main.cpp",
        compile=("g++", "-std=gnu++17", "-O2", "-pipe", "-o", "main", "main.cpp"),
        run=("./main",),
        compile_time_ms=30000,
        address_slack_mb=16,
    ),
}


def local_languages():
    exe = "main.exe" if os.name == "nt" else "./main"
    # On Windows a venv's python.exe is a launcher that spawns the real
    # interpreter as a child, which would hide its memory/CPU usage.
    python = getattr(sys, "_base_executable", None) or sys.executable
    return {
        "python": Language(
            key="python",
            source="main.py",
            compile=(python, "-m", "py_compile", "main.py"),
            run=(python, "-B", "main.py"),
            compile_time_ms=10000,
        ),
        "cpp": Language(
            key="cpp",
            source="main.cpp",
            compile=(sys.executable, "-m", "ziglang", "c++", "-std=gnu++17", "-O2", "-I", COMPAT_INCLUDE, "-o", exe, "main.cpp"),
            run=(exe,),
            compile_time_ms=180000,  # zig builds its libc++ cache on first use
        ),
    }
