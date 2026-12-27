import csv
import json
import tempfile
import unittest
from pathlib import Path

from agentlab.pipeline import PipelineError, run_invoice_quality_pipeline

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "projects" / "invoice-quality"


class EndToEndPipelineTests(unittest.TestCase):
    def test_invoice_quality_pipeline_emits_complete_auditable_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "artifacts"
            result = run_invoice_quality_pipeline(
                SAMPLE / "input" / "invoices.csv",
                SAMPLE / "specs" / "brief.json",
                output,
                run_id="test-e2e-001",
            )
            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["input"]["rows_seen"], 14)
            self.assertEqual(result["results"]["unique_invoices_seen"], 13)
            self.assertEqual(result["results"]["duplicates_removed"], 1)
            self.assertEqual(result["results"]["retained_rows"], 7)
            self.assertEqual(result["results"]["quarantined_rows"], 7)
            self.assertEqual(result["results"]["totals_by_currency"], {
                "CAD": "1220.00", "EUR": "300.00", "JPY": "15000.00", "USD": "1450.00",
            })
            self.assertTrue(all(item["passed"] for item in result["acceptance"]))
            expected_files = {
                "cleaned_invoices.csv", "quarantine.csv", "metrics.csv", "qa_report.json",
                "summary.md", "trajectory.jsonl", "benchmark.json", "run_summary.json",
                "artifact_manifest.json", "agent_state.sqlite3",
            }
            self.assertTrue(expected_files.issubset({path.name for path in output.iterdir()}))
            with (output / "cleaned_invoices.csv").open(encoding="utf-8", newline="") as handle:
                clean_rows = list(csv.DictReader(handle))
            self.assertEqual(len(clean_rows), 7)
            self.assertEqual(len({row["invoice_id"] for row in clean_rows}), 7)
            manifest = json.loads((output / "artifact_manifest.json").read_text())
            self.assertGreaterEqual(len(manifest["artifacts"]), 8)
            for artifact in manifest["artifacts"]:
                self.assertTrue((output / artifact["path"]).is_file())
            events = [json.loads(line) for line in (output / "trajectory.jsonl").read_text().splitlines()]
            self.assertEqual(events[0]["event"], "run_started")
            self.assertEqual(events[-1]["event"], "run_finished")
            self.assertTrue(any(event["event"] == "a2a_handoff_acknowledged" for event in events))

    def test_pipeline_rejects_missing_required_csv_column(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.csv"
            source.write_text("invoice_id,amount\nA,1\n", encoding="utf-8")
            with self.assertRaises(PipelineError):
                run_invoice_quality_pipeline(source, SAMPLE / "specs" / "brief.json", Path(directory) / "out")

    def test_pipeline_rejects_invalid_brief(self):
        with tempfile.TemporaryDirectory() as directory:
            brief = Path(directory) / "bad.json"
            brief.write_text(json.dumps({"name": "", "objective": "short", "acceptance": []}), encoding="utf-8")
            with self.assertRaises(PipelineError):
                run_invoice_quality_pipeline(SAMPLE / "input" / "invoices.csv", brief, Path(directory) / "out")

    def test_expected_outcomes_fixture_matches_checked_reference(self):
        expected = json.loads((SAMPLE / "expected" / "expected_outcomes.json").read_text())
        self.assertEqual(expected["rows_seen"], 14)
        self.assertEqual(expected["retained_rows"], 7)


if __name__ == "__main__":
    unittest.main()
