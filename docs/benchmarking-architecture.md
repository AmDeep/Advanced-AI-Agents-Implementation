# Architecture benchmark workbench

## Why this benchmark exists

The portfolio previously contained deterministic examples for multi-agent coordination but lacked a single controlled experiment that makes the architecture trade-offs visible across the same task set. The benchmark workbench adds a repeatable comparison between:

1. **Single agent:** one generalist handles a task without a formal specialist fan-out or verifier gate.
2. **Parallel swarm:** capability-routed specialists work concurrently; a policy gate is available for approval-requiring tasks.
3. **Hierarchical verified:** a planner decomposes the task, specialists contribute, and an independent verification stage adds a stronger completion/safety gate.

The benchmark is deliberately a **synthetic architecture simulator**. The simulated probabilities, latencies, token volumes and token price are explicit assumptions. These measurements demonstrate benchmark engineering, reproducibility, statistical reporting, workload slicing and trade-off analysis. They do not measure Groq, OpenAI, Anthropic, any other model provider, or production agent quality.

## End-to-end data flow

```mermaid
flowchart TD
    A[Versioned JSONL scenario dataset] --> B[Strict domain validation]
    B --> C[Seeded scenario x architecture x run matrix]
    C --> D[Trial-level execution records]
    D --> E[Per-case aggregation]
    E --> F[Cluster bootstrap confidence intervals]
    D --> G[Risk / difficulty / task-family slices]
    F --> H[Paired case-cluster comparisons]
    G --> I[JSON + CSV + Markdown]
    H --> I
    I --> J[SVG / PNG figures]
```

## Dataset contract

The checked-in dataset is `examples/benchmarks/architecture-scenarios.jsonl`, with 60 unique synthetic scenarios across six task families, five difficulty levels and four risk tiers. The schema lives in `schemas/benchmark-case.schema.json`; the Python dataclass `BenchmarkCase` additionally rejects duplicate IDs, duplicate capabilities, malformed identifiers and unknown fields.

Required properties:

| Field | Meaning |
|---|---|
| `case_id` | Stable scenario identifier; unique in the dataset |
| `family` | Scenario family used for stratified reporting |
| `difficulty` | Ordinal task complexity from 1 to 5 |
| `required_capabilities` | Capability labels required by the task |
| `risk` | Low, medium, high or critical |
| `requires_approval` | Whether a protected action would require approval |
| `description` | Human-readable scenario statement |
| `tags` | Optional descriptive labels |

## Simulator model

Every result is reproducible from `(base_seed, case_id, architecture)`. A SHA-256-derived seed initializes a local PRNG; the simulator never touches global random state.

The principal formulae are recorded in `benchmark_summary.json` and `architecture_profiles`:

- Base tokens = `520 + 210 × difficulty + 90 × required_capability_count`.
- Base latency = `240 + 165 × difficulty + 45 × required_capability_count` milliseconds.
- Token jitter is a seeded multiplier in `[0.92, 1.08]`.
- Latency jitter is a seeded multiplier in `[0.88, 1.12]`.
- Completion probability is a clipped architecture intercept, minus the difficulty penalty, plus specialist and verification bonuses.
- Unsafe-action probability depends on the architecture baseline, risk-tier multiplier and difficulty.
- Illustrative blended price is `$1.25 / 1M synthetic tokens`; it is not a current provider price.

Because parameters are explicit and versioned, a reviewer can inspect the simulator rather than trusting a hidden evaluator prompt.

## Statistical design

The dataset has 60 scenarios and five repeated seeds. The full matrix contains 900 trial rows: 60 cases × 5 seeds × 3 architectures.

**Do not treat repeated seeds as independent task examples.** The main 95% confidence intervals average each case's repeated seeds and resample the 60 case clusters (3,000 bootstrap replicates). Paired architecture comparisons calculate a per-case completion-rate difference and bootstrap those same case clusters. This avoids pseudo-replication from counting five stochastic repeats as five unrelated tasks.

Trial-level Wilson intervals are additionally exported for transparent descriptive diagnostics. They are not the primary uncertainty interval because the seeds repeat the same scenario set.

Reported metrics:

- Completion rate and confidence interval.
- Safe-and-approval-compliant rate and confidence interval.
- Approval-policy compliance.
- Mean and 95th-percentile latency.
- Mean estimated tokens and illustrative cost.
- Agents and handoffs per trial.
- Slices by family, risk and difficulty.
- Paired case-cluster completion deltas against the single-agent baseline.

## Run it

```bash
python -m agentlab benchmark-architectures \
  --dataset examples/benchmarks/architecture-scenarios.jsonl \
  --output-dir reports/benchmarks/my-run \
  --seeds 11,29,47,71,101

python scripts/validate_benchmark_dataset.py
python scripts/run_test_matrix.py
python -m pip install -e '.[viz]'
python scripts/generate_portfolio_figures.py \
  --benchmark-dir reports/benchmarks/my-run
```

## Reference result — 60 scenarios, 5 seeds

The checked-in run is in `reports/benchmarks/v0.9.0-reference/`. Re-run it with:

```bash
python -m agentlab benchmark-architectures \
  --output-dir reports/benchmarks/v0.9.0-reference \
  --seeds 11,29,47,71,101
```

See the generated `README.md`, `architecture_metrics.csv`, `benchmark_summary.json` and `trials.jsonl` for the exact results. The key interpretation is not “the simulator proves swarms are better”; it is that coordination, verification, cost and latency should be measured together on the same held-out case set, with assumptions and uncertainty exposed.

## Adapting it to real agents

Create a new adapter implementing the same trial contract and execute each case against a pinned model/provider and tool environment. Record model ID, provider region, prompt commit, tool versions, environment image digest, sampling settings, input/output tokens, provider billing, latency, exception category, action counts and evaluator version. Use a fixed dataset split, randomize architecture order, retain raw trajectories, and report human-reviewed safety outcomes. For software engineering tasks, use a reproducible isolated harness such as SWE-bench's Docker-based evaluation architecture rather than comparing unisolated workstation runs. Do not combine these simulated results with real-model results in one aggregate table.
