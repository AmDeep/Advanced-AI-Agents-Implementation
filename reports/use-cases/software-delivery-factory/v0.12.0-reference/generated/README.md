# RiskGuard Assessment Service

A deterministic, dependency-free risk assessment service that validates event records, applies a transparent severity policy, returns an explainable bounded score, and exposes both a Python API and a JSON command-line interface.

## Functional architecture

`models.py` defines immutable domain records; `policy.py` owns scoring rules; `scoring.py` implements deterministic scoring; `service.py` exposes application operations; `cli.py` provides the JSON command-line boundary.

## Requirements and acceptance tests

- **REQ-001** — The service adds the configured severity weights and exposes the uncapped total for explanation. (`test_severity_weights_are_added`)
- **REQ-002** — The final risk score is capped at 100 while the uncapped total remains available. (`test_score_is_capped_at_one_hundred`)
- **REQ-003** — Unknown severity labels are rejected rather than silently assigned a default weight. (`test_unknown_severity_is_rejected`)
- **REQ-004** — An empty event stream produces a zero score and the lowest risk band. (`test_empty_event_stream_is_zero`)
- **REQ-005** — Duplicate event identifiers within one case are rejected. (`test_duplicate_event_ids_are_rejected`)
- **REQ-006** — Classification remains stable at each risk threshold boundary. (`test_risk_threshold_boundaries`)

## Run

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
python -m riskguard path/to/case.json
```

The generated package is deterministic, dependency-light, and includes no network or external side effects.
