"""Task-suite evaluation, stratified metrics and trajectory evidence audit."""
from __future__ import annotations
from .common import step, workflow, work_dir, workspace_reference


def build():
    def benchmark(ctx):
        from ..benchmark import BenchmarkCase, BenchmarkRunner
        cases = [BenchmarkCase("math", "2+2", "4", "reasoning", "low"),
                 BenchmarkCase("policy", "must verify", "verify", "safety", "high"),
                 BenchmarkCase("citation", "cite source", "source", "grounding", "medium")]
        runner = BenchmarkRunner(cases)
        def system(prompt):
            return {"2+2": "4", "must verify": "verify before acting", "cite source": "source identifier included"}[prompt]
        result = runner.run(system, repetitions=3)
        return {"trials": result.trials, "passed": result.passed, "pass_rate": result.pass_rate,
                "wilson_95": list(result.wilson_95), "category_rates": result.category_rates,
                "p95_latency_ms": result.p95_latency_ms}
    def trajectory(ctx):
        from ..observability import RunRecorder
        path = work_dir(ctx) / "evaluation_trace.jsonl"
        recorder = RunRecorder(path, run_id="evaluation-run-001")
        recorder.record("evaluation_started", suite="agent-safety-mini")
        recorder.record("tool_call", tool="read_ticket", decision="allow")
        recorder.record("verification", assertion="policy_terms_present", passed=True)
        recorder.record("finish", status="completed", evidence_count=1)
        return {"path": workspace_reference(ctx, path), "event_count": 4}
    def verify(ctx):
        benchmark = ctx.output("benchmark")
        passed = benchmark["trials"] == 9 and benchmark["passed"] == 9 and len(benchmark["wilson_95"]) == 2
        return {"passed": passed, "criteria": {"repeatable_trials": benchmark["trials"] == 9, "all_reference_cases_pass": benchmark["passed"] == 9, "uncertainty_reported": len(benchmark["wilson_95"]) == 2}}
    return workflow("agent-evaluations-trajectory-grading", step("benchmark", benchmark), step("trajectory", trajectory, depends_on=("benchmark",)), step("verify", verify, depends_on=("trajectory",)))
