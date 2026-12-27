# Test-time compute scaling — execution evidence

- **Status:** passed
- **Run ID:** `2ea66f23-53c0-409a-8966-48a47f47e47d`
- **Topic:** `T08`
- **Reference demo:** `test-time-scaling`
- **Runtime:** 0.501 ms
- **Acceptance:** 7/7

## Objective

Compare four test-time compute strategies under explicit generation budgets: best-of-N, self-consistency voting, adaptive early stopping, and bounded beam search with verifier-based selection.

## End-to-end flow

1. Define a fixed task set, verifier contract, compute unit and maximum budget.
2. Generate independent candidates with best-of-N and select using the same verifier.
3. Run self-consistency by normalizing candidate answers and measuring vote agreement.
4. Run adaptive sampling and stop only after the minimum sample count and verifier threshold are met.
5. Explore a bounded search tree with explicit beam width, branching factor and depth limits.
6. Compare quality signals, candidate counts, generated nodes, total spend and unspent budget.
7. Retain all candidates and verifier scores so the selected answer is auditable.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `candidate_count` | `eq` | `3` | `3` | PASS |
| `selected_score` | `gte` | `0.9` | `0.95` | PASS |
| `compute_units` | `lte` | `3` | `3` | PASS |
| `self_consistency.vote_count` | `gte` | `2` | `2` | PASS |
| `adaptive.stopped_early` | `true` | `true` | `true` | PASS |
| `bounded_tree_search.best.verifier_score` | `gte` | `0.9` | `0.98` | PASS |
| `bounded_tree_search.spent` | `lte` | `6` | `3` | PASS |

## Implementation map

- `src/agentlab/scaling.py`

## Regression tests

- `tests/test_benchmark_learning.py`

## Failure modes and controls

- Failure: A weak verifier can select confident nonsense.
- Failure: Sampling more candidates increases cost and may reduce diversity.
- Failure: Best-of-N can overfit a judge.
- Failure: A noisy or biased verifier can select a confidently wrong candidate.
- Failure: Candidate diversity can collapse when sampling is not meaningfully stochastic.
- Failure: A larger search budget can increase latency and cost without improving reliability.
- Control: Use independent executable checks or environment rewards where possible.
- Control: Report pass@k and verifier calibration.
- Control: Benchmark multiple seeds and include compute/token/latency costs.
- Control: Compare strategies on the same task set and budget; report quality-versus-compute curves.
- Control: Calibrate verifiers independently and keep human-labelled challenge cases.
- Control: Record early-stop reason, all candidate scores, and compute spent/unspent.

## Artifacts

- `scenario.json`: exact input scenario and acceptance contract.
- `workflow.json`: ordered process contract, code/test anchors and execution boundary.
- `run.json`: run metadata and evidence boundary.
- `result.json`: complete deterministic reference-demo output.
- `acceptance.json`: expected/actual acceptance values.
- `events.jsonl`: ordered lifecycle events, including the recorded workflow contract (not a provider/model token trace).
- `metrics.json`: runtime and acceptance metrics.
- `README.md`: this human-readable run report.
- `artifact_manifest.json`: SHA-256 and byte length for the other artifacts.

## Runtime and evidence boundary

This lab compares deterministic synthetic strategies. It is not a live LLM sampling benchmark and does not reproduce Tree of Thoughts, MCTS, LATS, or s1.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
