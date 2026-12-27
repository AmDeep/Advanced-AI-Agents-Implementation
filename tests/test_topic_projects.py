from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from agentlab.topic_projects.runner import PROJECTS, run_all_projects, run_project


class TopicProjectTests(unittest.TestCase):
    def test_all_nineteen_independent_workflows_emit_valid_bundles(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "projects"
            report = run_all_projects(output_dir=root)
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["project_count"], 19)
            self.assertEqual(report["passed"], 19)
            for slug in PROJECTS:
                run_dir = root / slug
                summary = json.loads((run_dir / "run_summary.json").read_text())
                manifest = json.loads((run_dir / "artifact_manifest.json").read_text())
                self.assertEqual(summary["status"], "passed", slug)
                self.assertTrue(summary["event_chain"]["valid"], slug)
                self.assertGreater(summary["event_chain"]["event_count"], 0, slug)
                self.assertEqual(summary["output_dir"], ".", slug)
                # Runtime filesystem roots must not leak into portable evidence.
                for evidence_file in (run_dir / "run_summary.json", run_dir / "events.jsonl", run_dir / "result.json"):
                    self.assertNotIn(temp, evidence_file.read_text(encoding="utf-8"), (slug, evidence_file.name))
                self.assertTrue((run_dir / "workflow.json").is_file())
                self.assertTrue((run_dir / "README.md").is_file())
                for entry in manifest["artifacts"]:
                    artifact = run_dir / entry["path"]
                    self.assertTrue(artifact.is_file(), (slug, entry["path"]))
                    self.assertEqual(hashlib.sha256(artifact.read_bytes()).hexdigest(), entry["sha256"])

    def test_single_project_run_id_is_preserved_for_control_plane_correlation(self):
        with tempfile.TemporaryDirectory() as temp:
            run_id = "correlation-test-001"
            result = run_project("agent-swarms", output_dir=Path(temp) / "project", run_id=run_id)
            summary = json.loads((Path(temp) / "project/run_summary.json").read_text())
            self.assertEqual(result["run_id"], run_id)
            self.assertEqual(summary["run_id"], run_id)

    def test_workspace_artifact_references_are_relative_and_reject_traversal(self):
        from agentlab.engine import SQLiteEventJournal, StepDefinition, WorkflowDefinition, WorkflowEngine
        from agentlab.topic_projects.common import work_dir, workspace_file, workspace_reference
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp) / "portable-run"
            journal = SQLiteEventJournal(run_dir / "engine.sqlite3")
            def exercise(context):
                output = work_dir(context) / "sample.json"
                output.write_text("{}", encoding="utf-8")
                with self.assertRaises(ValueError):
                    workspace_file(context, "../../outside.json")
                return {"reference": workspace_reference(context, output)}
            workflow = WorkflowDefinition("workspace-contract", "1", (StepDefinition("exercise", exercise),))
            result = WorkflowEngine(journal).run(workflow, {}, workflow_id="workspace-contract-1")
            self.assertEqual(result.status, "completed")
            self.assertEqual(result.outputs["exercise"]["reference"], "sample.json")
            self.assertTrue((run_dir / "workspace" / "sample.json").is_file())

    def test_unknown_slug_fails_without_writing_artifacts(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "project"
            target.mkdir()
            with self.assertRaises(KeyError):
                run_project("not-a-project", output_dir=target)
            self.assertEqual(list(target.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
