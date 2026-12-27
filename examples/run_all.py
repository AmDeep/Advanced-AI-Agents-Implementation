"""Run every offline reference demo and print a concise summary."""
import json
from agentlab.demos import run_all_demos

report = run_all_demos()
print(json.dumps({key: report[key] for key in ("provider", "demo_count", "passed", "failed")}, indent=2))
if report["failed"]:
    raise SystemExit(1)
