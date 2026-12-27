# Release Checklist

## Before tagging

- [ ] Update version and changelog.
- [ ] Review all source changes and public dependencies.
- [ ] Run unit and integration tests on every supported Python version.
- [ ] Run all 19 offline demos and the invoice-quality end-to-end workflow.
- [ ] Run factory example and inspect its generated test output.
- [ ] Validate JSON fixtures and schemas with `python scripts/validate_topic_lab_schemas.py`; check sample data is synthetic.
- [ ] Run secret scanning and inspect the Git diff for credentials or personal data.
- [ ] Review sandbox, CUA, and A2A disclaimers.
- [ ] Refresh reference reports from a clean output directory.
- [ ] Recompute artifact hashes and verify all manifest entries.
- [ ] Build ZIP/source distribution and test extraction in a clean directory.
- [ ] Confirm README commands work from the extracted root.
- [ ] Review licenses and research attributions.

## Release evidence

Attach:

- test output and supported Python matrix;
- demo result JSON;
- end-to-end run summary and artifact manifest;
- dependency and secret scan result;
- release archive SHA-256;
- known limitations and any skipped live-provider checks.

## After release

- [ ] Create a tag and immutable release notes.
- [ ] Verify the archive downloads and installs in a clean environment.
- [ ] Open follow-up issues for known limitations.
- [ ] Do not claim a live model integration passed unless a live response was actually observed.

## Research and topic-lab gates

- [ ] Run `python -m agentlab topic-lab all --output-dir reports/topic-labs/release-candidate`.
- [ ] Run `python scripts/verify_topic_lab_artifacts.py reports/topic-labs/release-candidate` and inspect every topic's acceptance table.
- [ ] Confirm every scenario points to real source modules and regression tests; do not describe documented contract steps as separately executed runtime nodes unless they really are.
- [ ] Run `python scripts/run_grader_calibration.py` and inspect false positives/false negatives. A rejected grader is an expected valid outcome when thresholds are not met.
- [ ] Run `python scripts/run_environment_evaluation.py` and inspect exact terminal state and side-effect assertions, not only final text.
- [ ] Run `python scripts/check_formal_model_contract.py`. If TLC/Apalache is run, record tool version, exact command, model constants, state count and output separately; static checks are not model checking.
- [ ] Review each topic's reference links, publication/specification dates, API lifecycle notes, and explicit non-claims.
- [ ] Verify sandbox and CUA deployment guidance does not imply the local mock/process implementation is hardened isolation or real desktop automation.
