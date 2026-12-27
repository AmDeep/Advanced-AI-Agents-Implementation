"""Bounded, offline compile and unit-test execution for generated packages."""
from __future__ import annotations

import os
from pathlib import Path
import re
try:  # resource is POSIX-only; Windows still gets subprocess timeouts.
    import resource
except ImportError:  # pragma: no cover - exercised on Windows
    resource = None  # type: ignore[assignment]
import subprocess
import sys
import time
from typing import Any

from .models import FactoryPolicy


def _resource_limits(memory_bytes: int, cpu_seconds: int):
    """Build a POSIX child initializer; returns None on unsupported platforms."""
    if os.name != "posix" or resource is None:
        return None

    def apply() -> None:
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))
        resource.setrlimit(resource.RLIMIT_FSIZE, (10 * 1024 * 1024, 10 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        try:
            resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
        except (ValueError, OSError):
            pass
    return apply


class BoundedPythonRunner:
    def __init__(self, policy: FactoryPolicy | None = None) -> None:
        self.policy = policy or FactoryPolicy()

    def _environment(self, root: Path) -> dict[str, str]:
        temp = root / ".tmp"
        home = root / ".home"
        temp.mkdir(exist_ok=True)
        home.mkdir(exist_ok=True)
        return {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONIOENCODING": "utf-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTHONHASHSEED": "0",
            "PYTHONPATH": str(root / "src"),
            "HOME": str(home),
            "TMPDIR": str(temp),
            "TEMP": str(temp),
            "TMP": str(temp),
            **({"SystemRoot": os.environ["SystemRoot"]} if os.name == "nt" and "SystemRoot" in os.environ else {}),
        }

    def compile(self, root: str | Path) -> dict[str, Any]:
        target = Path(root).resolve()
        started = time.perf_counter()
        try:
            process = subprocess.run(
                [sys.executable, "-m", "compileall", "-q", str(target / "src"), str(target / "tests")],
                cwd=target, env=self._environment(target), text=True, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, timeout=self.policy.compile_timeout_seconds,
                check=False, preexec_fn=_resource_limits(self.policy.max_memory_bytes, self.policy.max_cpu_seconds),
            )
            output = process.stdout or ""
            return {
                "passed": process.returncode == 0,
                "returncode": process.returncode,
                "duration_ms": round((time.perf_counter() - started) * 1000, 3),
                "output": self._bounded(output),
                "output_truncated": len(output.encode("utf-8")) > self.policy.max_output_bytes,
            }
        except subprocess.TimeoutExpired as exc:
            return {"passed": False, "returncode": None,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 3),
                    "output": self._bounded(self._decode(exc.stdout)), "output_truncated": False,
                    "error": "compile timeout"}

    def test(self, root: str | Path) -> dict[str, Any]:
        target = Path(root).resolve()
        started = time.perf_counter()
        try:
            process = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                cwd=target, env=self._environment(target), text=True, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, timeout=self.policy.test_timeout_seconds, check=False,
                preexec_fn=_resource_limits(self.policy.max_memory_bytes, self.policy.max_cpu_seconds),
            )
            output = process.stdout or ""
            count_match = re.search(r"Ran (\d+) tests?", output)
            summary_match = re.search(r"^OK(?: \(.*?\))?$", output, re.MULTILINE)
            return {
                "passed": process.returncode == 0 and count_match is not None and summary_match is not None,
                "returncode": process.returncode,
                "tests_run": int(count_match.group(1)) if count_match else 0,
                "summary": summary_match.group(0) if summary_match else "failure or unparsed summary",
                "duration_ms": round((time.perf_counter() - started) * 1000, 3),
                "output": self._bounded(output),
                "output_truncated": len(output.encode("utf-8")) > self.policy.max_output_bytes,
            }
        except subprocess.TimeoutExpired as exc:
            output = self._decode(exc.stdout)
            return {"passed": False, "returncode": None, "tests_run": 0, "summary": "timeout",
                    "duration_ms": round((time.perf_counter() - started) * 1000, 3),
                    "output": self._bounded(output), "output_truncated": False, "error": "test timeout"}

    def _bounded(self, text: str) -> str:
        raw = text.encode("utf-8")
        if len(raw) <= self.policy.max_output_bytes:
            return text
        return raw[-self.policy.max_output_bytes:].decode("utf-8", errors="replace")

    @staticmethod
    def _decode(output: str | bytes | None) -> str:
        if output is None:
            return ""
        return output.decode("utf-8", errors="replace") if isinstance(output, bytes) else output
