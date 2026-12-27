# Evaluation Workbench sample project

This directory is the complete, versioned input package for the evaluation/release-gating application.

## Contents

- `input/cases.jsonl`: eight synthetic, human-labelled evaluation cases with explicit calibration/holdout partitions, risk categories, evidence requirements, prohibited claims and trajectory events.
- `specs/evaluation-policy.json`: release thresholds. The parser rejects unknown fields, non-finite values, invalid ranges and negative count limits.

## Reproduce

From the repository root:

```bash
python -m agentlab use-case evaluation-workbench \
  --evaluation-cases examples/projects/evaluation-workbench/input/cases.jsonl \
  --evaluation-policy examples/projects/evaluation-workbench/specs/evaluation-policy.json \
  --output-dir reports/use-cases/evaluation-workbench
```

The output directory must not already exist or contain files. Review `run_summary.json` first, then inspect calibration/holdout metrics, case-level evidence, trajectory grades, risk slices and the review queue. Verify `artifact_manifest.json` before sharing results.

## Dataset governance contract

The fixture is synthetic and small by design. Calibration cases are not silently merged with holdout cases. A release decision is only a decision against the supplied policy and sample; it is not a claim of statistical power or generalisation. For real systems, keep immutable dataset versions, label provenance, reviewer identity, adjudication history, inter-rater agreement, demographic/domain slices where lawful and relevant, and a separately governed blind holdout. Never tune a rubric on the holdout split.
