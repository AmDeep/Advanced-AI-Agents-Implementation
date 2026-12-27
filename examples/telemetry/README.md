# Telemetry sink example

Demonstrates one workflow journal feeding a JSONL export and a memory sink. It also forces a collector error to prove that optional telemetry failure is fail-open while the SQLite journal remains verifiable.

```bash
python examples/telemetry/telemetry_sink_demo.py --output-dir reports/telemetry-demo
```

Expected outputs: `journal.sqlite3`, `events.jsonl`, `run_summary.json`, `telemetry_failures.json`, and `artifact_manifest.json`. No remote collector or provider is contacted.
