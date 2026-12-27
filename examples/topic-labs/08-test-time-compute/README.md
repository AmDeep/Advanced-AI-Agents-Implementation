# T08. Test-time compute scaling

## Why this pattern exists

Compare four test-time compute strategies under explicit generation budgets: best-of-N, self-consistency voting, adaptive early stopping, and bounded beam search with verifier-based selection.

## End-to-end workflow

1. Define a fixed task set, verifier contract, compute unit and maximum budget.
2. Generate independent candidates with best-of-N and select using the same verifier.
3. Run self-consistency by normalizing candidate answers and measuring vote agreement.
4. Run adaptive sampling and stop only after the minimum sample count and verifier threshold are met.
5. Explore a bounded search tree with explicit beam width, branching factor and depth limits.
6. Compare quality signals, candidate counts, generated nodes, total spend and unspent budget.
7. Retain all candidates and verifier scores so the selected answer is auditable.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Define a fixed task set, verifier contract, compute unit and max]
  S1 --> S2[Generate independent candidates with best-of-N and select using ]
  S2 --> S3[Run self-consistency by normalizing candidate answers and measur]
  S3 --> S4[Run adaptive sampling and stop only after the minimum sample cou]
  S4 --> S5[Explore a bounded search tree with explicit beam width, branchin]
  S5 --> S6[Compare quality signals, candidate counts, generated nodes, tota]
  S6 --> S7[Retain all candidates and verifier scores so the selected answer]
  S7 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/scaling.py`

## Regression tests

- `tests/test_benchmark_learning.py`

## Inputs and outputs

The deterministic reference demo constructs its own small fixture so the lab runs offline with no credentials. The exact scenario and acceptance criteria are stored in `scenario.json`. Each execution writes:

- `scenario.json` — immutable copy of the scenario used.
- `workflow.json` — ordered flow, code/test anchors, failure modes and evidence boundary.
- `run.json` and `result.json` — run identity and full demo result.
- `acceptance.json` — expected/actual values for every acceptance criterion.
- `events.jsonl` — ordered lifecycle events; not a provider/model trace.
- `metrics.json` — runtime and acceptance metrics.
- `artifact_manifest.json` — SHA-256 checksums for all other artifacts.

## Acceptance contract

| Result path | Operator | Expected value |
|---|---|---|
| `candidate_count` | `eq` | `3` |
| `selected_score` | `gte` | `0.9` |
| `compute_units` | `lte` | `3` |
| `self_consistency.vote_count` | `gte` | `2` |
| `adaptive.stopped_early` | `true` | `""` |
| `bounded_tree_search.best.verifier_score` | `gte` | `0.9` |
| `bounded_tree_search.spent` | `lte` | `6` |

## Failure modes

- A weak verifier can select confident nonsense.
- Sampling more candidates increases cost and may reduce diversity.
- Best-of-N can overfit a judge.
- A noisy or biased verifier can select a confidently wrong candidate.
- Candidate diversity can collapse when sampling is not meaningfully stochastic.
- A larger search budget can increase latency and cost without improving reliability.

## Controls and operating guidance

- Use independent executable checks or environment rewards where possible.
- Report pass@k and verifier calibration.
- Benchmark multiple seeds and include compute/token/latency costs.
- Compare strategies on the same task set and budget; report quality-versus-compute curves.
- Calibrate verifiers independently and keep human-labelled challenge cases.
- Record early-stop reason, all candidate scores, and compute spent/unspent.

## Primary references

- https://arxiv.org/abs/2203.11171
- https://arxiv.org/abs/2305.10601
- https://proceedings.mlr.press/v235/zhou24r.html
- https://aclanthology.org/2025.emnlp-main.1025/

## Run

From the repository root:

```bash
python -m agentlab topic-lab test-time-compute --output-dir reports/topic-labs/test-time-compute
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

This lab compares deterministic synthetic strategies. It is not a live LLM sampling benchmark and does not reproduce Tree of Thoughts, MCTS, LATS, or s1.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
