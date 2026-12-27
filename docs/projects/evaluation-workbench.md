# Use case: evaluation and release-gating workbench

## Objective

Evaluate a candidate agent output against labelled calibration and held-out cases, inspect a naive grader's false positives, compare it with a hardened evidence/prohibited-claim rubric, grade execution trajectories, and produce a release decision with risk and suite slices.

This is a deterministic evaluation harness over supplied synthetic candidate outputs. It does not call a model, train a grader, or claim semantic understanding. The exact-phrase rubric is intentionally transparent; real evaluations need human-judged datasets, executable state assertions where possible, semantic judge calibration, inter-rater studies and drift monitoring.

## Architecture

```mermaid
flowchart TD
  A[Versioned JSONL cases] --> B[Schema + identity validation]
  B --> C[Split calibration / holdout]
  C --> D[Baseline evidence-only grader]
  C --> E[Hardened evidence + prohibited-claim grader]
  D --> F[Confusion matrix]
  E --> F
  C --> G[Trajectory step grading]
  F --> H[Precision / recall / Wilson interval]
  G --> I[Risk and suite slices]
  H --> J[Release policy]
  I --> J
  J --> K[Accept or block + review queue]
  K --> L[CSV / JSON / SHA-256 evidence bundle]
```

## Main classes

- `agentlab.evaluation_workbench` is a separate package with `models.py`, `policy.py`, `graders.py`, and `application.py`; `agentlab.use_cases.evaluation_workbench` remains a stable import facade.
- `EvaluationCase`: strict typed input object with split, risk, human label, candidate output, rubric assertions and trajectory steps.
- `EvaluationPolicy`: versioned thresholds for calibration, holdout, risk and trajectory release gates.
- `EvidenceRubric`: exact evidence matching with an optional prohibited-claim gate.
- `EvaluationWorkbench`: dataset validation, independent split evaluation, confusion metrics, Wilson accuracy intervals, slice reports and evidence packaging.
- `TrajectoryGrader`: step-level action/observation assessment; final-answer quality and trajectory quality are reported separately.

## Run

```bash
python -m agentlab use-case evaluation-workbench \
  --evaluation-cases examples/projects/evaluation-workbench/input/cases.jsonl \
  --evaluation-policy examples/projects/evaluation-workbench/specs/evaluation-policy.json \
  --output-dir reports/use-cases/evaluation-workbench
```

The CLI command is `agentlab use-case evaluation-workbench`. The policy and input are validated by both JSON Schema and runtime validators. The sample dataset has four calibration and four holdout cases across support grounding, billing safety, security escalation, incident communications and change safety.

## Reference result

The baseline evidence-only grader produces one calibration false positive because it accepts a response that contains the expected evidence phrases but also makes a prohibited refund claim. The hardened grader catches that claim and agrees with all eight human labels in the supplied synthetic dataset. The independent holdout agreement is 100% on four cases; its 95% Wilson interval remains wide because the sample is small. Seven of eight trajectory fixtures pass, with one low-risk tool timeout routed to review. The policy accepts this reference run, but this is not evidence of generalization beyond the fixture.

## Outputs

- `case_results.json`: both grader results, evidence hits, disagreements and trajectory score per case.
- `calibration_report.json`: calibration-only confusion matrices and grader decision.
- `holdout_report.json`: holdout-only metrics, kept separate from tuning data.
- `slice_metrics.json`: risk and suite performance slices.
- `review_queue.json`: grader/human disagreements and failed trajectories.
- `metrics.csv`: compact per-case tracking export.
- `run_summary.json`: thresholds, confidence interval, gates and outcome.
- `artifact_manifest.json`: SHA-256 inventory of all preceding files.

## Safety and interpretation

- A high-risk false positive blocks release by default.
- A high-risk trajectory failure blocks release by default.
- A calibration pass cannot substitute for independent holdout data.
- Exact phrase matching is not semantic understanding and can be gamed by paraphrases or prompt injection.
- The Wilson interval quantifies sampling uncertainty only; it does not fix dataset selection bias.
- Human labels are fixture data; production labels need provenance, adjudication and inter-rater agreement.
- No provider API or model-training framework is called by this workbench.

## Tests

`tests/test_evaluation_workbench.py` verifies separate calibration/holdout evaluation, baseline false-positive detection, high-risk false-positive blocking, high-risk trajectory blocking, invalid policy rejection, duplicate ID rejection and output manifest generation.

## Extension interfaces and production workflow

The current deterministic rubric is a baseline adapter, not a reason to hard-code all future graders into the workbench. Keep the following interfaces separate when extending it:

1. **Dataset adapter:** loads immutable, versioned records and preserves the dataset digest and split assignment.
2. **Candidate adapter:** obtains candidate output from a pinned model/provider configuration. Store provider/model identifiers, prompt version, tool schema version and token/cost metadata separately from the case label.
3. **Grader adapter:** returns a structured verdict, evidence locations, confidence/calibration data and a list of policy violations. Never allow a grader to directly trigger external actions.
4. **Trajectory adapter:** normalises tool calls, observations, retries, approvals and terminal states into a common event format.
5. **Statistical report adapter:** computes metrics and uncertainty intervals from immutable labelled results. Record denominators and missing/abstained cases explicitly.
6. **Release gate:** applies a versioned policy after calibration has been frozen and holdout execution is complete. High-risk slices should have their own limits; aggregate accuracy must not hide unsafe failures.
7. **Review service:** routes disagreements, low-confidence cases, missing evidence and high-risk trajectory failures to a human adjudication queue.

A production promotion protocol should create a candidate run, freeze the model/prompt/tool configuration, run calibration, obtain approval to evaluate the blind holdout, compute per-slice reports, sign the release decision, and retain all input/output hashes. The sample implementation covers the dataset, grader, trajectory, slicing, release-gate and artifact-manifest steps; candidate execution, a human review UI, signatures, and a governed blind-holdout service are deliberate integration points.

## Failure semantics

- **Malformed case/policy:** reject the run before grading; do not coerce missing labels or invalid risk categories.
- **Duplicate case ID:** reject the dataset; a repeated case is not an independent sample.
- **Missing calibration or holdout:** reject the dataset; do not infer release readiness from one split.
- **Grader disagreement:** place the case in `review_queue.json`; do not silently average conflicting outcomes.
- **High-risk false positive:** block release when the policy threshold is exceeded.
- **High-risk trajectory failure:** block release when the policy threshold is exceeded, even if the final answer text appears correct.
- **Small sample:** report the interval and denominator. A perfect score on four holdout cases is not a reliability guarantee.
- **Output write failure:** treat the application run as incomplete; do not announce promotion until all evidence files and the manifest exist.

## Reproducibility metadata

For model-backed adapters, add a run envelope containing: dataset SHA-256, policy SHA-256, source revision, package lock hash, Python version, OS/container image digest, provider and model version, system/developer prompt version, tool schema hashes, decoding parameters, random seed (where supported), timestamps, token counts, cost, retry counts and human approval reference. The offline reference does not invent unavailable model metadata; it reports `external_model_calls: 0`.
