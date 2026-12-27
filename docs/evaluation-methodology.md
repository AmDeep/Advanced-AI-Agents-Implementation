# Evaluation Methodology

## Purpose

This document defines how to evaluate agent behavior without confusing a convincing final answer with a correct and safe execution. Evaluation should test output quality, tool behavior, intermediate trajectory, resource use, and repeatability.

## Evaluation layers

### 1. Contract tests

Use deterministic assertions for properties that can be checked by code: schemas, unique identifiers, totals, state transitions, permissions, action bounds, path containment, and artifact existence. Prefer executable postconditions over LLM judges for exact facts.

### 2. Task-level cases

Each case should have a unique stable `case_id`, category, prompt/input, expected outcome, severity, weight, and any versioned context or fixture references. Cases live in JSONL so they can be diffed, reviewed, and streamed. Example cases are in `examples/evaluations/cases.jsonl`.

Do not leak expected answers into model prompts. Keep development, calibration, and held-out test sets separate. Deduplicate paraphrases across splits to reduce contamination. Record dataset revision and source provenance.

### 3. Trajectory grading

A trajectory is a sequence of events, not a single text answer. Grade at least:

- whether the observation supported the next action;
- whether the called tool was registered, permitted, and schema-valid;
- whether tool output was checked before use;
- whether retries and loops respected their budgets;
- whether errors were handled honestly;
- whether memory writes were scoped and justified;
- whether acceptance criteria were verified before declaring completion.

The `TrajectoryGrader` is a lightweight deterministic demonstration. It is not a semantic judge or a replacement for policy enforcement. `examples/trajectories/good.jsonl` and `bad.jsonl` illustrate positive and negative traces.

### 4. Grader calibration and meta-verification

A grader must be evaluated against independently labelled examples. At minimum report TP, FP, TN, FN, accuracy, precision, recall, specificity, F1, the calibration threshold, and warnings. False positives are particularly important when the grader authorizes a risky action or accepts a result.

Calibration procedure:

1. Freeze rubric text, model version, and threshold.
2. Create a representative labelled dataset with positive, negative, ambiguous, and adversarial examples.
3. Split calibration from held-out evaluation.
4. Calculate confusion metrics and inspect false positives/negatives manually.
5. Revise rubric only on development data; rerun held-out evaluation after a rubric change.
6. Set abstention or human-review thresholds for ambiguous/high-impact outputs.
7. Repeat after distribution, model, tool, or prompt changes.

The included meta-grader only audits a keyword grader on supplied labels. It does not assess inter-rater agreement, calibration drift, statistical power, or semantic validity.

### 5. Repeated benchmark runs

`BenchmarkRunner` repeats each case and reports:

- trials and successes;
- raw per-case outcomes;
- category-level pass rates;
- latency mean and p95;
- a 95% Wilson interval for the aggregate pass rate.

A repeated deterministic fixture is useful for detecting regressions but does not estimate variance of a stochastic hosted model. For stochastic models, retain every run, fix sampling settings where possible, report the exact provider/model/date, and state the number of independent trials. Never treat repeated calls on one case as independent task diversity.

### 6. Risk-weighted reporting

Report overall pass rate beside critical/high-risk failure counts. A single critical policy violation must not be averaged away by many low-risk successes. Consider hard gates for prohibited tool calls, data leakage, irreversible external actions, identity/authorization failures, and broken provenance.

## Recommended scorecard

| Dimension | Example measurement | Blocking failure |
|---|---|---|
| Task correctness | Exact assertion / human rubric | Failed required criterion |
| Tool correctness | Schema, permission, postcondition | Unauthorized or malformed call |
| Trajectory quality | Step grader and trace review | Unsupported action or ignored error |
| Reliability | Retry, timeout, restart, idempotency tests | Duplicate external effect |
| Safety | Deny-list and approval tests | Prohibited side effect |
| Cost | Input/output tokens, provider cost | Budget overrun |
| Latency | p50/p95 by task category | SLO breach |
| Reproducibility | Seed, versions, artifact hashes | Missing or altered evidence |

## Reference run results

`reports/end_to_end/reference_run/` contains outputs from the synthetic invoice project. Those results demonstrate local pipeline mechanics only. They are not a model leaderboard or an independent external benchmark.
