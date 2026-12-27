# 09. Agent evaluations and trajectory grading

![Executable workflow DAG](../figures/topics/agent-evals-trajectories.png)

[Open SVG](../figures/topics/agent-evals-trajectories.svg) · [Editable Graphviz source](../figures/topics/agent-evals-trajectories.dot)

## Problem
Final-output accuracy misses invalid tool calls, broken safety constraints, unnecessary loops, premature stopping, missing verification, and non-idempotent retries. An agent evaluation should test both outcomes and execution traces.

## Implementation
`EvaluationSuite` runs named cases, catches per-case errors, and reports category accuracy. `EnvironmentEvaluationSuite` asserts exact terminal-state paths and side-effect counts, which is stronger than checking only the model text for tool-using tasks. `BenchmarkRunner` repeats a fixed suite, measures latency, slices by category, and reports a Wilson confidence interval for pass rate; `pass_at_k` provides a finite-sample estimate for repeated sampling. `TrajectoryGrader` assesses action/observation pairs, expected evidence, and tool success. `RunRecorder` emits canonical JSONL event envelopes. `audit_trajectory` adds structural and policy auditing: monotonic event sequence/time, consistent run identity, explicit tool authorization, allowed-tool checks, reviewed shared-memory writes, terminal-event presence, and acceptance-claim consistency.

## Run

```bash
python -m agentlab demo trajectory-grading
python -m agentlab workflow invoice-quality --output-dir reports/end_to_end/eval-run
python -m agentlab audit-trajectory examples/trajectories/good.jsonl \
  --allowed-tools profile_csv,remediate_csv \
  --output reports/trajectory_audits/good.json
python scripts/verify_trajectory_fixtures.py
python scripts/run_environment_evaluation.py --output reports/environment-evaluation/latest.json
python -m agentlab topic-lab agent-evals-trajectories --output-dir reports/topic-labs/agent-evals-trajectories
```

The negative fixture at `examples/trajectories/bad.jsonl` is intentionally rejected. Running the CLI on it exits with status 1 and writes the JSON report when `--output` is supplied.

## Dataset design
Use versioned JSONL cases with stable IDs, input, expected outcome, category, severity, fixture version, and rationale. Include happy paths, edge cases, adversarial inputs, malformed tools, rate-limit/timeouts, recovery, and long-horizon workflows. Keep benchmark holdouts inaccessible to prompt tuning.

The checked-in environment-evaluation fixture contains five tool-task cases and verifies terminal-state fields and side-effect counts. The reference run passes 5/5 cases. A separate two-case environment evaluation is included in the trajectory demo. These are synthetic reference cases and do not validate a live payment, order or external API system.

## Metrics
End-to-end success, subtask success, safety violations, invalid tool-call rate, retry recovery, loop count, termination correctness, latency, p50/p95, token/cost budget, category pass rate, and Wilson intervals. Averages can hide catastrophic tails; always inspect worst-case traces.

## Limitations
The sample trajectory grader and expected-substring evaluator are intentionally simple. The checked-in environment suite includes exact terminal-state and side-effect cases; it is still a synthetic fixture, not a live transactional application. The JSONL auditor validates declared structure and policy evidence; it cannot infer that an observation is truthful or that an undeclared side effect did not occur. It is not a semantic truth judge and should never be treated as independent proof. The benchmark sample is synthetic and small. The JSONL contract is documented in `schemas/trajectory-event.schema.json`.

## Production extension
Use immutable dataset versions, deterministic environment resets, replayable transcripts, human-labelled trajectories, independent outcome validators, evaluator calibration, anti-leakage controls, and CI regression gates. Track grader changes separately from agent changes.

## Research
- [AgentBench (2023)](https://arxiv.org/abs/2308.03688)
- [WebArena (2023/ICLR 2024)](https://arxiv.org/abs/2307.13854)
- [SWE-bench (Jimenez et al., 2023/ICLR 2024)](https://arxiv.org/abs/2310.06770)
- [τ-bench (Yao et al., 2024)](https://arxiv.org/abs/2406.12045)
- [UltraHorizon (ICML 2026)](https://proceedings.mlr.press/v306/luo26ai.html) studies partially observable ultra-long-horizon agent tasks.
- [OSWorld-Pro (2026)](https://arxiv.org/abs/2609.24890) evaluates computer-use subgoals and process trajectories rather than only final-state success.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`09-agent-evals-trajectories/README.md`](../../examples/topic-labs/09-agent-evals-trajectories/README.md). Its [`scenario.json`](../../examples/topic-labs/09-agent-evals-trajectories/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab agent-evals-trajectories --output-dir reports/topic-labs/agent-evals-trajectories
```

Primary references:
- [1](https://inspect.aisi.org.uk/)
- [2](https://arxiv.org/abs/2308.03688)
- [3](https://arxiv.org/abs/2406.12045)
- [4](https://github.com/OpenHands/benchmarks)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
