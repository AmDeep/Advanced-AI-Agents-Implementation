# 08. Test-time compute scaling

![Executable workflow DAG](../figures/topics/test-time-compute.png)

[Open SVG](../figures/topics/test-time-compute.svg) · [Editable Graphviz source](../figures/topics/test-time-compute.dot)

## Problem
An agent can spend additional inference-time budget generating candidates, verifying them, self-consistency sampling, or running tools. The objective is not simply to generate more; it is to spend a bounded budget where independent verification improves expected success.

## Implementation
`best_of_n` takes prompts, a generator, a verifier, and a compute-unit budget. It calculates how many candidates fit, validates verifier scores, records per-candidate cost, selects the highest-scoring candidate with deterministic tie-breaking, and reports unspent budget. Non-finite scores and impossible budgets fail early.

## Run

```bash
python -m agentlab demo test-time-scaling
```

## Metrics to report
Candidate count, pass@1, pass@k, best-of-n success, verifier calibration, token usage, tool calls, wall-clock latency, dollar cost, and confidence intervals. Keep a fixed task distribution and compare different budgets on the same cases.

## Failure modes
- Verifier reward hacking or score inflation.
- Correlated candidate errors.
- Biased candidate selection.
- More samples increase cost without improving correct outcomes.
- Candidate generation uses a different context or budget from the final evaluation.

## Production extension
Add adaptive stopping, diversity constraints, verifier ensembles, calibration holdouts, cost-aware early termination, per-task budgets, and an explicit policy for no candidate passing the minimum threshold. Track selection bias separately from candidate quality.

## Research
- [Scaling LLM Test-Time Compute Optimally (ICLR 2025)](https://proceedings.iclr.cc/paper_files/paper/2025/hash/1b623663fd9b874366f3ce019fdfdd44-Abstract-Conference.html) analyzes compute-optimal inference scaling.
- [Scaling Test-time Compute for LLM Agents (2025)](https://arxiv.org/abs/2506.12928) studies agent-specific parallel sampling, revision, verification, and diversity.
- [Test-Time Scaling in Reasoning LLMs (2026)](https://arxiv.org/abs/2608.04001) distinguishes sequential, terminal-reduction, and prefix-level compute allocation and emphasizes protocol-matched reporting.
- [Multi-Agent Reasoning Improves Compute Efficiency (ACL 2026 SRW)](https://aclanthology.org/2026.acl-srw.1/) examines Pareto trade-offs among multi-agent inference strategies.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`08-test-time-compute/README.md`](../../examples/topic-labs/08-test-time-compute/README.md). Its [`scenario.json`](../../examples/topic-labs/08-test-time-compute/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab test-time-compute --output-dir reports/topic-labs/test-time-compute
```

Primary references:
- [1](https://arxiv.org/abs/2203.11171)
- [2](https://arxiv.org/abs/2305.10601)
- [3](https://proceedings.mlr.press/v235/zhou24r.html)
- [4](https://aclanthology.org/2025.emnlp-main.1025/)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.


## Strategy comparison and limitations

The local result shows the intended control-flow differences: best-of-N consumes its fixed three-candidate budget; self-consistency records 2/3 agreement; adaptive sampling stops after two candidates and leaves one compute unit unused; bounded beam search reaches a verifier-scored goal after three generated nodes. These outcomes only validate the toy harness and its accounting. They do not establish a quality improvement on real reasoning tasks. Run repeated, held-out benchmarks with a calibrated verifier and plot success/cost/latency against budget before making scaling claims.
