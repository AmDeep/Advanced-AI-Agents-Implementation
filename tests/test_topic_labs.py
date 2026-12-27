from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from agentlab.topic_labs import discover_scenarios, run_all_topic_labs, run_topic_lab
from agentlab.trajectory_audit import audit_trajectory


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "examples" / "topic-labs"


class TopicLabTests(unittest.TestCase):
    def test_discovers_all_nineteen_unique_topic_labs(self) -> None:
        scenarios = discover_scenarios(SCENARIOS)
        self.assertEqual(len(scenarios), 19)
        self.assertEqual(len(scenarios), len(set(scenarios)))
        schema_paths = (
            ROOT / "schemas/topic-lab-scenario.schema.json",
            ROOT / "schemas/topic-lab-event.schema.json",
            ROOT / "schemas/topic-lab-artifact-manifest.schema.json",
        )
        for schema_path in schema_paths:
            schema = json.loads(schema_path.read_text())
            self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")

    def test_all_topic_labs_pass_and_write_complete_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "labs"
            report = run_all_topic_labs(output_dir=root, scenario_dir=SCENARIOS)
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["lab_count"], 19)
            self.assertEqual(report["passed"], 19)
            self.assertEqual(report["failed"], 0)
            for row in report["results"]:
                self.assertEqual(row["output_dir"], row["slug"])
                self.assertFalse(Path(row["output_dir"]).is_absolute())
                target = root / row["output_dir"]
                workflow = json.loads((target / "workflow.json").read_text())
                self.assertGreater(len(workflow["workflow_steps"]), 0)
                self.assertTrue(workflow["implementation_files"])
                self.assertTrue(workflow["test_files"])
                for source_path in workflow["implementation_files"] + workflow["test_files"]:
                    self.assertTrue((ROOT / source_path).is_file(), source_path)
                for name in ("scenario.json", "run.json", "workflow.json", "result.json", "acceptance.json", "metrics.json", "events.jsonl", "README.md", "artifact_manifest.json"):
                    self.assertTrue((target / name).is_file(), f"{target / name} missing")
                manifest = json.loads((target / "artifact_manifest.json").read_text())
                for item in manifest["files"]:
                    body = (target / item["path"]).read_bytes()
                    self.assertEqual(hashlib.sha256(body).hexdigest(), item["sha256"])
                    self.assertEqual(len(body), item["size_bytes"])
                audit = audit_trajectory(target / "events.jsonl")
                self.assertTrue(audit.passed, audit.issues)
                self.assertTrue(audit.completed)
                event_rows = [json.loads(line) for line in (target / "events.jsonl").read_text().splitlines()]
                self.assertEqual(event_rows[1]["event"], "workflow_contract_recorded")
                self.assertEqual(event_rows[1]["payload"]["workflow_step_count"], len(workflow["workflow_steps"]))

    def test_individual_lab_emits_acceptance_and_run_identifier(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = run_topic_lab("agent-swarms", output_dir=directory, scenario_dir=SCENARIOS)
            self.assertEqual(result["status"], "passed")
            run_record = json.loads((Path(directory) / "run.json").read_text())
            self.assertEqual(run_record["run_id"], result["run_id"])
            self.assertIn("python_version", run_record["environment"])
            self.assertEqual(run_record["environment"]["execution_mode"], "deterministic/offline")
            workflow = json.loads((Path(directory) / "workflow.json").read_text())
            self.assertIn("not a claim", workflow["execution_note"])
            acceptance = json.loads((Path(directory) / "acceptance.json").read_text())
            self.assertEqual(acceptance["passed_count"], acceptance["total_count"])


if __name__ == "__main__":
    unittest.main()
