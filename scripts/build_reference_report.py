"""Generate the deterministic, checked-in reference demo report."""
from __future__ import annotations

import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from agentlab.demos import run_all_demos
report = run_all_demos()
(root / "reports" / "reference_results.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(f"demos={report['demo_count']} passed={report['passed']} failed={report['failed']}")
if report["failed"]:
    raise SystemExit(1)
