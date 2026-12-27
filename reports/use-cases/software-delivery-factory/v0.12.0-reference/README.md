# Software factory release bundle

Project: **RiskGuard Assessment Service**

## Quality gates

| Gate | Status | Duration (ms) |
|---|---:|---:|
| brief-validation | PASS | 0.000 |
| build-plan | PASS | 0.000 |
| generation | PASS | 0.000 |
| requirement-traceability | PASS | 0.000 |
| static-policy | PASS | 0.000 |
| compile | PASS | 1129.622 |
| unit-tests | PASS | 1210.335 |
| cli-smoke | PASS | 1136.015 |

## Requirement traceability

Mapped 6/6 requirements to named acceptance tests.

## Generated source files

- `README.md` (1574 bytes; SHA-256 `f1d412c6f984…`)
- `pyproject.toml` (410 bytes; SHA-256 `08caaed7e407…`)
- `src/riskguard/__init__.py` (323 bytes; SHA-256 `7340d424dfbe…`)
- `src/riskguard/__main__.py` (124 bytes; SHA-256 `3dd52d3711da…`)
- `src/riskguard/cli.py` (766 bytes; SHA-256 `bf21bd784282…`)
- `src/riskguard/models.py` (1593 bytes; SHA-256 `6c87b2f37768…`)
- `src/riskguard/policy.py` (2810 bytes; SHA-256 `093e3df6e3e3…`)
- `src/riskguard/scoring.py` (1726 bytes; SHA-256 `6ada7661f6ab…`)
- `src/riskguard/service.py` (1158 bytes; SHA-256 `5e678072e5e1…`)
- `tests/test_scoring.py` (2572 bytes; SHA-256 `ede0c692061b…`)
- `tests/test_service.py` (1118 bytes; SHA-256 `3edb0ea26e7d…`)

## Evidence boundary

Template-generated code was statically scanned and executed in a bounded local subprocess. This is not a hostile-code isolation boundary; do not run arbitrary untrusted generated code in this environment.
