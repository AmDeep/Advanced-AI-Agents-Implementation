# Engineering fixes and regression history

This log records material defects found while moving the portfolio from small demonstrations toward reusable engineering components. Each fix has a corresponding regression test or validation gate.

| Area | Defect / risk | Change made | Regression evidence |
|---|---|---|---|
| SQLite stores | `sqlite3.Connection` context-manager use committed transactions but did not close the connection | Explicit connection ownership with commit/rollback and `finally: close()` | Resource warnings promoted to errors in test run |
| A2A enqueue | Reusing a message ID with a different payload could hide conflicting intent | Stable IDs are idempotent only for the same envelope; conflicting reuse raises | `test_message_id_cannot_be_reused_for_different_payload` |
| A2A lease expiry | A worker could die on its final allowed attempt and leave the item stuck leased | Expired exhausted leases are moved to dead-letter on the next claim pass | `test_expired_lease_after_retry_budget_moves_to_dead_letter` |
| A2A handlers | Payload-only handler signature hid the stable message ID required for idempotent side effects | Added envelope-aware receive API | `test_envelope_handler_receives_message_id_for_idempotency` |
| Persistent memory | Historical memory could be interpreted as trusted instruction | Memory is explicitly labelled as untrusted historical context in prompt composition | Persistent-memory safety tests and topic documentation |
| Data reconciliation | Offset-aware timestamp strings could be ordered lexicographically instead of chronologically | Timestamps are normalized to UTC instants for duplicate winner selection | Timezone regression in `test_deep_grading_and_data_quality.py` |
| Data quality | Quarantine could be misreported as a pipeline failure despite being the declared remediation outcome | Result invariant checks source-row accounting, uniqueness, required fields and reasoned quarantine | `test_deep_grading_and_data_quality.py` and invoice E2E acceptance gates |
| Tool registry | A forged string risk label could bypass the intended high-risk approval enum check | Registration validates enum, handler, properties, required fields and approval flag type | `tests/test_tools_observability.py` |
| Model routing | NaN prices or invalid providers could contaminate model selection | Finite price/cost checks, message/profile validation, and provider return contract | `tests/test_runtime.py` |
| Benchmark runner | A non-string system output could crash scoring or be treated as text | Invalid outputs become failed trials with an explicit type error; case and Wilson inputs are validated | `tests/test_benchmark_learning.py` |
| Trace recorder | Concurrent threads could reuse sequence values; restart reset the sequence to zero | Thread-safe append and sequence recovery from existing same-run trace events | `test_recorder_is_thread_safe_and_resumes_sequence` |
| Artifact manifest | Duplicate file references produced duplicated manifest entries; temp files could linger after failed replacement | Duplicate-path rejection, root containment, atomic write and temp cleanup | `tests/test_tools_observability.py` |
| Idempotency recovery | A crash after claiming a key could leave it permanently `running` | Added inspection and explicit operator-confirmed stale recovery; warns that external side effects must be reconciled first | `test_stale_running_idempotency_requires_operator_reconciliation` |
| Sandbox output | A noisy child process could fill memory or block while pipes were not drained | Concurrent bounded stdout/stderr draining with truncation metadata | `tests/test_runtime_sandbox_cua.py` |
| CUA actions | Unknown targets, schema drift, and replayed actions could reach the mock interface | Strict target/action contract, action ID bounds, idempotency and step caps | `tests/test_runtime_sandbox_cua.py` |
| Trajectory grading | Final-answer-only checks missed unsafe intermediate tool/memory actions | Added JSONL trajectory audit for tool allowlists, authorization, memory review, timestamps and completion claims | `tests/test_trajectory_audit.py`; positive/negative fixtures |

## Known non-fixes

Some properties cannot be repaired by this local teaching implementation alone. Arbitrary external side effects need destination idempotency or a transactional outbox/inbox. Hostile code needs OS/container/VM isolation and network controls. Real computer use needs explicit user authorization, scoped credentials, sensitive-action confirmation, and a hardened execution boundary. A local A2A queue is not a substitute for protocol conformance. These remain explicit limitations rather than hidden assumptions.


## 2026-12-27 — research-led topic workflows and stronger evidence

- Added 19 machine-readable scenario contracts with implementation and regression-test anchors; generated per-topic workflow manifests and run reports.
- Added explicit execution-boundary language so explanatory workflow steps are not misrepresented as separately scheduled runtime activities.
- Added manifest verification for all per-topic results, acceptance contracts and trajectory terminal events.
- Added a finite TLA+ leased-queue model and TLC config; added a static file-contract check that explicitly does not claim model-checker execution.
- Added A2A v1.0 study material that separates protocol interoperability from the local SQLite queue; fixture labelled non-conformant.
- Added an adversarial labelled grader calibration corpus; observed 3 false positives / 9 cases and rejected the lexical grader under configured thresholds.
- Added a research-to-implementation maturity playbook and expanded CI/release gates.
