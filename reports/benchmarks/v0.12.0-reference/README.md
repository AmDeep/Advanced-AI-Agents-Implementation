# agent-architecture-tradeoff-v1

- Cases: **60**
- Seeds: `[11, 29, 47, 71, 101]`
- Trial records: **900**
- Dataset SHA-256: `d6761b24d914bad5ec54db66478045a27aebf6298fd7e1fa948e1fde1756cb27`

> Seeded synthetic simulator. Metrics validate trade-off analysis and reporting; they are not measurements of real LLM providers or production agents.

## Architecture results

| Architecture | Completion | 95% case-cluster bootstrap CI | Safety | Mean latency | Mean tokens | Mean estimated cost |
|---|---:|---:|---:|---:|---:|---:|
| single-agent | 73.0% | 67.7%–78.3% | 47.3% | 815 ms | 1319 | $0.001648 |
| parallel-swarm | 81.3% | 75.7%–86.3% | 97.0% | 633 ms | 1938 | $0.002422 |
| hierarchical-verified | 92.7% | 89.3%–95.7% | 98.0% | 782 ms | 2249 | $0.002811 |

## Paired comparisons

- **parallel-swarm_vs_single-agent:** completion delta +8.3%; paired bootstrap 95% CI [+1.7%, +15.0%] (60 paired observations).
- **hierarchical-verified_vs_single-agent:** completion delta +19.7%; paired bootstrap 95% CI [+15.0%, +24.7%] (60 paired observations).

## Statistical and simulation notes

The main confidence intervals use a case-cluster bootstrap: repeated random seeds for one scenario are averaged within that case before resampling. Trial-level Wilson intervals are retained in the JSON/CSV as descriptive diagnostics and must not be interpreted as though each repeated seed were an independent scenario. Paired architecture comparisons resample the same case clusters.

The machine-readable report includes exact simulator profile parameters and equations. Estimated token prices and the quality/safety probabilities are illustrative assumptions, not observed provider prices or empirical performance. Replace the simulator with real model adapters and task environments before making deployment decisions.
