# T04. Graders and meta-verification

## Why this pattern exists

Score a candidate with transparent rubric checks, then independently audit the grader against labelled calibration cases and inspect its confusion matrix.

## End-to-end workflow

1. Define rubric dimensions and explicit pass thresholds.
2. Build a human-labelled calibration set with both positive and negative examples.
3. Run deterministic checks and calculate confusion matrix, precision, recall, specificity and F1.
4. Reject or revise a grader that misses its calibration thresholds.
5. Re-run calibration on held-out and adversarially phrased examples before deployment.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Define rubric dimensions and explicit pass thresholds.]
  S1 --> S2[Build a human-labelled calibration set with both positive and ne]
  S2 --> S3[Run deterministic checks and calculate confusion matrix, precisi]
  S3 --> S4[Reject or revise a grader that misses its calibration thresholds]
  S4 --> S5[Re-run calibration on held-out and adversarially phrased example]
  S5 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/grading.py`

## Regression tests

- `tests/test_deep_grading_and_data_quality.py`
- `tests/test_verification_grading.py`

## Inputs and outputs

Input: `examples/grading/grader-config.json` and `examples/grading/rule-grader-calibration.jsonl` (mirrored as package data for installed execution). The lexical candidate grader is intentionally expected to fail calibration. The topic lab passes only when it detects and rejects that unreliable grader.

The reference demo uses the same packaged, nine-case labelled calibration dataset as `scripts/run_grader_calibration.py`, ensuring the CLI and topic lab cannot silently disagree about the grader behavior. The exact scenario and acceptance criteria are stored in `scenario.json`. Each execution writes:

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
| `meta_audit.reliable` | `false` | `""` |
| `meta_audit.confusion_matrix.false_positive` | `eq` | `3` |
| `deployment_decision` | `eq` | `"reject"` |
| `meta_audit.accuracy` | `lte` | `0.7` |

## Failure modes

- Keyword match is not semantic correctness.
- High accuracy can hide false positives on imbalanced sets.
- A model grader can agree with itself while being systematically wrong.

## Controls and operating guidance

- Use executable assertions for objective facts.
- Keep human-labelled calibration and holdout sets separate.
- Track grader version, threshold, prompt, examples and drift.

## Primary references

- https://developers.openai.com/api/docs/guides/graders
- https://inspect.aisi.org.uk/
- https://www.promptfoo.dev/docs/configuration/expected-outputs/

## Run

From the repository root:

```bash
python -m agentlab topic-lab graders-meta-verification --output-dir reports/topic-labs/graders-meta-verification
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Keyword graders can be fooled by negation and paraphrase; only independent labelled calibration and executable assertions should gate consequential outcomes.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
