"""Bounded subprocess runner for trusted demonstrations; not a security sandbox.

The runner drains stdout/stderr on separate threads so noisy children cannot fill
an unbounded in-memory buffer or deadlock on full pipes. POSIX resource limits are
best-effort. This is not a substitute for a container/VM with network and syscall
isolation when executing untrusted code.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from threading import Thread


@dataclass(frozen=True)
class SandboxResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool
    workspace: str
    resource_limits_applied: bool = False
    output_truncated: bool = False


class ProcessSandbox:
    """Run a Python snippet in a temporary workspace under bounded process limits."""

    def __init__(
        self,
        *,
        timeout_seconds: float = 10.0,
        max_output_chars: int = 8_000,
        max_output_bytes: int = 1_000_000,
        memory_limit_bytes: int = 512 * 1024 * 1024,
        cpu_seconds: int | None = None,
    ) -> None:
        if (
            timeout_seconds <= 0 or max_output_chars < 1 or max_output_bytes < 1
            or memory_limit_bytes < 64 * 1024 * 1024
        ):
            raise ValueError("sandbox limits must be positive; memory limit must be at least 64 MiB")
        self.timeout_seconds = timeout_seconds
        self.max_output_chars = max_output_chars
        self.max_output_bytes = max_output_bytes
        self.memory_limit_bytes = memory_limit_bytes
        self.cpu_seconds = cpu_seconds or max(1, math.ceil(timeout_seconds))
        if self.cpu_seconds < 1:
            raise ValueError("cpu_seconds must be positive")

    def _preexec(self):
        if os.name != "posix":
            return None

        def apply_limits() -> None:
            import resource
            resource.setrlimit(resource.RLIMIT_CPU, (self.cpu_seconds, self.cpu_seconds + 1))
            resource.setrlimit(resource.RLIMIT_FSIZE, (self.max_output_bytes, self.max_output_bytes))
            resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
            if hasattr(resource, "RLIMIT_AS"):
                resource.setrlimit(resource.RLIMIT_AS, (self.memory_limit_bytes, self.memory_limit_bytes))
        return apply_limits

    def _terminate(self, process: subprocess.Popen[bytes]) -> None:
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
        except ProcessLookupError:
            pass
        except OSError:
            try:
                process.kill()
            except OSError:
                pass

    def run_python(self, source: str) -> SandboxResult:
        if not isinstance(source, str):
            raise TypeError("source must be a string")
        if len(source) > 20_000:
            raise ValueError("source exceeds 20,000 character sandbox limit")
        with tempfile.TemporaryDirectory(prefix="agentlab-sandbox-") as directory:
            workspace = Path(directory)
            script = workspace / "main.py"
            script.write_text(source, encoding="utf-8")
            env = {
                "PATH": os.environ.get("PATH", ""),
                "PYTHONIOENCODING": "utf-8",
                "PYTHONUNBUFFERED": "1",
                "HOME": str(workspace),
                "TMPDIR": str(workspace),
            }
            process = subprocess.Popen(
                [sys.executable, "-I", "-S", "-u", str(script)],
                cwd=workspace,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=(os.name == "posix"),
                preexec_fn=self._preexec(),
            )
            captured: dict[str, bytearray] = {"stdout": bytearray(), "stderr": bytearray()}
            truncated = {"stdout": False, "stderr": False}

            def drain(name: str, stream) -> None:
                destination = captured[name]
                while True:
                    chunk = stream.read(8192)
                    if not chunk:
                        break
                    remaining = self.max_output_bytes - len(destination)
                    if remaining > 0:
                        destination.extend(chunk[:remaining])
                    if len(chunk) > remaining:
                        truncated[name] = True
                stream.close()

            assert process.stdout is not None and process.stderr is not None
            readers = [
                Thread(target=drain, args=("stdout", process.stdout), daemon=True),
                Thread(target=drain, args=("stderr", process.stderr), daemon=True),
            ]
            for reader in readers:
                reader.start()
            timed_out = False
            try:
                returncode = process.wait(timeout=self.timeout_seconds)
            except subprocess.TimeoutExpired:
                timed_out = True
                self._terminate(process)
                process.wait()
                returncode = 124
            for reader in readers:
                reader.join(timeout=2.0)
            stdout = bytes(captured["stdout"]).decode("utf-8", errors="replace")
            stderr = bytes(captured["stderr"]).decode("utf-8", errors="replace")
            was_truncated = any(truncated.values())
            if truncated["stdout"]:
                stdout += "\n[stdout truncated by Agent Systems Lab output limit]"
            if truncated["stderr"]:
                stderr += "\n[stderr truncated by Agent Systems Lab output limit]"
            return SandboxResult(
                returncode=returncode,
                stdout=stdout[:self.max_output_chars],
                stderr=stderr[:self.max_output_chars],
                timed_out=timed_out,
                workspace="<temporary workspace removed on return>",
                resource_limits_applied=(os.name == "posix"),
                output_truncated=was_truncated,
            )
