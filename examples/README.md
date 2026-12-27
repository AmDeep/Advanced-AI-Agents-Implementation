# Examples Index

| Example | Purpose | Run command |
|---|---|---|
| Invoice quality | End-to-end agent workflow with imperfect CSV, brief, quarantine, evaluation and manifest | `python examples/run_invoice_quality.py` |
| Factory counter | Spec-driven multi-file generation, compile/test gates and manifest | `python examples/run_factory_project.py` |
| Evaluation cases | JSONL test-case dataset for task/trajectory evaluation | Read `evaluations/cases.jsonl` |
| Good/bad trajectories | Canonical trace fixtures with safe and unsafe tool/memory/acceptance behavior | `python scripts/verify_trajectory_fixtures.py`; read `trajectories/*.jsonl` |
| A2A envelope | Illustrative message contract fixture | Read `a2a/message.json` |
| CUA mock page | Explicit desktop task and action allowlist | Read `cua/mock-page.json` |
| GRPO rollouts | Synthetic training fixture; no model training | Read `learning/rollouts.json` |
| Context items | Context prioritization and protected-item fixture | Read `context/context-items.json` |
| Topic-lab scenarios | 19 runnable, versioned topic contracts with workflows, references, implementation/test maps and acceptance checks | `python -m agentlab topic-lab all --output-dir reports/topic-labs/latest` |
| Grader calibration | Human-labelled adversarial cases used to assess the keyword grader | `python scripts/run_grader_calibration.py` |
| Environment evaluations | Exact terminal-state and side-effect assertions for tool-using tasks | `python scripts/run_environment_evaluation.py` |

All included business records and evaluation fixtures are synthetic. They must not be replaced with customer data in public commits.

JSON contracts are documented under `../schemas/`. The trajectory JSONL files follow the same outer event envelope written by `RunRecorder`; event-specific fields live inside the `payload` object. The negative trajectory is deliberately unsafe and exists only as a grader regression fixture.
