# 04. Graders and meta-verification

![Executable workflow DAG](../figures/topics/graders-meta-verification.png)

[Open SVG](../figures/topics/graders-meta-verification.svg) · [Editable Graphviz source](../figures/topics/graders-meta-verification.dot)

## Problem
A grader can be wrong, biased, brittle, or exploitable. Using one uncalibrated grader as the only release gate creates false confidence. Meta-verification evaluates the evaluator itself.

## Implementation
`RuleBasedGrader` checks explicit required terms and emits a score, pass/fail decision, and missing-term reasons. `MetaGrader` compares grader decisions with labelled calibration cases and reports agreement. `TrajectoryGrader` scores each action/observation step, detects tool failures, missing expected evidence, and empty actions, and returns a per-step breakdown.

These are transparent reference graders, not general semantic judges. The CLI and topic lab load the same packaged nine-case fixture. It contains adversarial negation and generic-citation examples; the rule grader produces three false positives and is explicitly rejected by the meta-grader. That failed calibration is the desired result of the safety exercise, not a successful candidate grader.

## Run

```bash
python -m agentlab demo graders
python -m agentlab demo trajectory-grading
```

The checked-in reference result is intentionally negative for the candidate grader:

| Metric | Reference result | Decision threshold |
|---|---:|---:|
| Labelled cases | 9 | Sample is illustrative only |
| True positives / false positives | 4 / 3 | Minimize false positives |
| True negatives / false negatives | 2 / 0 | Inspect both error classes |
| Accuracy | 0.666667 | 0.80 minimum |
| Precision | 0.571429 | 0.90 minimum |
| Recall | 1.000000 | 0.90 minimum |
| Deployment decision | **Reject** | Must not gate consequential outcomes |

This means the **meta-grading workflow passed** because it correctly detected and rejected a bad grader; it does not mean the lexical grader itself passed.

## Evaluation practice
Keep calibration, development, and holdout sets separate. Include positive examples, hard negatives, ambiguous examples, adversarial prompt injection, tool errors, malformed output, and distribution-shift cases. Report precision, recall, false-positive and false-negative rates, category slices, inter-rater agreement, and confidence intervals where sample size permits.

## Failure modes
- **Keyword gaming:** a response can mention terms without actually satisfying a requirement.
- **Evaluator leakage:** prompt or answer patterns from the evaluation set may be memorized.
- **Threshold instability:** small data shifts can flip pass/fail decisions.
- **Correlated graders:** two model graders may share the same blind spots.
- **Outcome-only scoring:** a lucky final answer may hide an unsafe trajectory.

## Production extension
Use independent validators for objective requirements, human review for subjective or consequential decisions, blind holdouts, counterfactual/adversarial test generation, grader versioning, change-point monitoring, and audit logs. A model-based evaluator should be calibrated against humans and tested for position, verbosity, style, and model-family bias.

## Research
- [Let's Verify Step by Step (Lightman et al., 2023)](https://arxiv.org/abs/2305.20050) compares process supervision and outcome supervision.
- [AgentBench (Liu et al., 2023)](https://arxiv.org/abs/2308.03688) provides multi-environment agent evaluation motivation.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`04-graders-meta-verification/README.md`](../../examples/topic-labs/04-graders-meta-verification/README.md). Its [`scenario.json`](../../examples/topic-labs/04-graders-meta-verification/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab graders-meta-verification --output-dir reports/topic-labs/graders-meta-verification
```

Primary references:
- [1](https://developers.openai.com/api/docs/guides/graders)
- [2](https://inspect.aisi.org.uk/)
- [3](https://www.promptfoo.dev/docs/configuration/expected-outputs/)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.


## Adversarial calibration exercise

Run `python scripts/run_grader_calibration.py`. The checked-in labelled set contains several deliberately adversarial negation/generic-reference cases: a keyword-only grader can pass sentences saying not to perform the required actions or referring to generic citations. The reference run records 3 false positives in 9 examples, and the meta-audit rejects the grader because accuracy and precision fail their configured thresholds. This is intentional evidence that a grader should fail closed when its calibration data demonstrates a false-positive path. The set is a teaching fixture, not a representative benchmark.
