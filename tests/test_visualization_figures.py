from __future__ import annotations
import importlib.util
from pathlib import Path
import tempfile
import unittest

from agentlab.topic_projects.agent_swarms import build as build_swarm


@unittest.skipUnless(importlib.util.find_spec("matplotlib"), "install the optional viz extra")
class VisualizationFigureTests(unittest.TestCase):
    def test_workflow_dag_is_derived_from_definition(self):
        from agentlab.visualization.figures import _layout_dag
        definition = build_swarm()
        positions, edges, by_name = _layout_dag(definition.steps)
        self.assertEqual(set(positions), {step.name for step in definition.steps})
        self.assertEqual(len(edges), sum(len(step.depends_on) for step in definition.steps))
        self.assertEqual(len(by_name), len(definition.steps))

    def test_cycle_is_rejected_by_visual_topology_builder(self):
        from agentlab.engine.contracts import StepDefinition, WorkflowDefinition
        from agentlab.visualization.figures import _layout_dag
        definition = WorkflowDefinition("cycle", "1", (
            StepDefinition("a", lambda context: {}, depends_on=("b",)),
            StepDefinition("b", lambda context: {}, depends_on=("a",)),
        ))
        with self.assertRaises(ValueError):
            _layout_dag(definition.steps)

    def test_svg_png_and_dot_outputs_are_written(self):
        from agentlab.visualization.figures import draw_workflow_dag
        with tempfile.TemporaryDirectory() as temporary:
            output = draw_workflow_dag("swarm-test", build_swarm(), Path(temporary))
            for key in ("svg", "png", "dot"):
                self.assertTrue(Path(output[key]).is_file())
            self.assertIn("digraph workflow", Path(output["dot"]).read_text(encoding="utf-8"))

    def test_evidence_charts_render_browser_outcomes_and_test_timing(self):
        import json
        from agentlab.visualization.figures import draw_browser_cua_evidence, draw_test_timing, draw_topic_complexity
        from agentlab.topic_projects.runner import PROJECTS
        from importlib import import_module
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            success = root / "success.json"
            failure = root / "failure.json"
            tests = root / "tests.json"
            success.write_text(json.dumps({"status": "completed", "action_count": 2, "observation_count": 3,
                "artifact_count": 9, "runtime": {"context_is_ephemeral": True, "external_network_enabled": False}}))
            failure.write_text(json.dumps({"status": "failed", "action_count": 0, "observation_count": 1,
                "artifact_count": 8, "runtime": {"context_is_ephemeral": True, "external_network_enabled": False}}))
            tests.write_text(json.dumps({"tests": [{"id": "tests.test_a.TestA.test_fast", "duration_ms": 2.0},
                                                     {"id": "tests.test_b.TestB.test_slow", "duration_ms": 20.0}]}))
            browser = draw_browser_cua_evidence(success, root, failure)
            timing = draw_test_timing(tests, root)
            items = []
            for slug, module_name in PROJECTS.items():
                definition = import_module(f"agentlab.topic_projects.{module_name}").build()
                items.append({"slug": slug, "steps": len(definition.steps),
                              "dependency_edges": sum(len(step.depends_on) for step in definition.steps)})
            complexity = draw_topic_complexity(items, root)
            self.assertEqual(browser["rejected_action_count"], 0)
            self.assertEqual(browser["negative_run_status"], "failed")
            self.assertTrue(Path(timing["distribution"]["svg"]).is_file())
            self.assertTrue(Path(timing["slowest"]["png"]).is_file())
            self.assertTrue(Path(complexity["svg"]).is_file())

    def test_figure_manifest_lists_19_topics(self):
        from agentlab.topic_projects.runner import PROJECTS
        self.assertEqual(len(PROJECTS), 19)

    def test_generated_figure_manifest_uses_portable_relative_paths(self):
        from agentlab.visualization.figures import _portable_manifest_paths
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            gallery = root / "gallery"
            gallery.mkdir()
            source = {
                "platform": {"svg": str(gallery / "system.svg")},
                "topics": [{"dot": str(gallery / "topics" / "swarm.dot")}],
            }
            result = _portable_manifest_paths(source, gallery)
            self.assertEqual(result["platform"]["svg"], "system.svg")
            self.assertEqual(result["topics"][0]["dot"], "topics/swarm.dot")
            with self.assertRaises(ValueError):
                _portable_manifest_paths({"bad": str(root / "outside.png")}, gallery)



if __name__ == "__main__":
    unittest.main()
