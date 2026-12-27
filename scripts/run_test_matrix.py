#!/usr/bin/env python3
"""Run unittest discovery and emit structured, machine-readable test evidence."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class RecordingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started: dict[str, float] = {}
        self.records: list[dict[str, object]] = []
        self.status_by_id: dict[str, tuple[str, str | None]] = {}

    def startTest(self, test):
        self.started[test.id()] = time.perf_counter()
        super().startTest(test)

    def _mark(self, test, status: str, detail: str | None = None):
        self.status_by_id[test.id()] = (status, detail)

    def addSuccess(self, test):
        self._mark(test, "passed")
        super().addSuccess(test)

    def addFailure(self, test, err):
        self._mark(test, "failed", self._exc_info_to_string(err, test)[-2000:])
        super().addFailure(test, err)

    def addError(self, test, err):
        self._mark(test, "error", self._exc_info_to_string(err, test)[-2000:])
        super().addError(test, err)

    def addSkip(self, test, reason):
        self._mark(test, "skipped", reason)
        super().addSkip(test, reason)

    def stopTest(self, test):
        test_id = test.id()
        status, detail = self.status_by_id.get(test_id, ("unknown", None))
        duration = time.perf_counter() - self.started.get(test_id, time.perf_counter())
        self.records.append({"id": test_id, "module": test_id.split(".")[0],
                             "status": status, "duration_ms": round(duration * 1000, 3), "detail": detail})
        super().stopTest(test)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports/test-results/v0.12.0",
                        help="directory for JSON and Markdown test evidence")
    args = parser.parse_args()
    target = args.output_dir.resolve()
    target.mkdir(parents=True, exist_ok=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    runner = unittest.TextTestRunner(stream=sys.stdout, verbosity=2, resultclass=RecordingResult)
    started = time.perf_counter()
    result = runner.run(suite)
    duration_ms = round((time.perf_counter() - started) * 1000, 3)

    failures = sum(item["status"] == "failed" for item in result.records)
    errors = sum(item["status"] == "error" for item in result.records)
    skipped = sum(item["status"] == "skipped" for item in result.records)
    passed = sum(item["status"] == "passed" for item in result.records)
    groups: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "failed": 0, "errors": 0, "skipped": 0})
    for record in result.records:
        status = str(record["status"])
        group_key = str(record["module"])
        bucket = "errors" if status == "error" else status
        groups[group_key][bucket] += 1
    payload = {
        "schema_version": "1.0", "generated_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version, "duration_ms": duration_ms, "test_count": result.testsRun,
        "passed": passed, "failed": failures, "errors": errors, "skipped": skipped,
        "status": "passed" if result.wasSuccessful() else "failed",
        "groups": dict(sorted(groups.items())), "tests": result.records,
    }
    (target / "test_matrix.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [f"# Test matrix v0.12.0", "", f"Generated: {payload['generated_at']}", "",
             f"**{passed} passed · {failures} failed · {errors} errors · {skipped} skipped**",
             f"Duration: {duration_ms / 1000:.2f} seconds", "", "| Test module | Passed | Failed | Errors | Skipped |",
             "|---|---:|---:|---:|---:|"]
    for name, stats in payload["groups"].items():
        lines.append(f"| `{name}` | {stats['passed']} | {stats['failed']} | {stats['errors']} | {stats['skipped']} |")
    (target / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in ("status", "test_count", "passed", "failed", "errors", "skipped", "duration_ms")}, indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
