"""Bounded subprocess execution with timeout and output-limit verification."""
from __future__ import annotations
from .common import step, workflow


def build():
    def run_examples(ctx):
        from ..sandbox import ProcessSandbox
        sandbox = ProcessSandbox(timeout_seconds=0.25, max_output_chars=500, max_output_bytes=128, memory_limit_bytes=128 * 1024 * 1024, cpu_seconds=1)
        safe = sandbox.run_python("print({'status': 'ok', 'sum': sum(range(10))})")
        timeout = sandbox.run_python("while True: pass")
        noisy = sandbox.run_python("print('x' * 100000)")
        return {"safe": {"returncode": safe.returncode, "stdout": safe.stdout, "timed_out": safe.timed_out},
                "timeout": {"returncode": timeout.returncode, "timed_out": timeout.timed_out},
                "noisy": {"output_truncated": noisy.output_truncated, "stdout_chars": len(noisy.stdout)},
                "resource_limits_applied": safe.resource_limits_applied}
    def verify(ctx):
        result = ctx.output("run_examples")
        passed = result["safe"]["returncode"] == 0 and result["timeout"]["timed_out"] and result["noisy"]["output_truncated"]
        return {"passed": passed, "criteria": {"safe_code_runs": result["safe"]["returncode"] == 0, "timeout_enforced": result["timeout"]["timed_out"], "output_bounded": result["noisy"]["output_truncated"]},
                "runtime_boundary": "Best-effort local process limits only; not a hardened security boundary for hostile code."}
    return workflow("agent-sandbox-resource-boundaries", step("run_examples", run_examples), step("verify", verify, depends_on=("run_examples",)))
