from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_portable_artifacts import scan


class PortableArtifactTests(unittest.TestCase):
    def test_relative_paths_are_accepted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "report.json").write_text('{"artifact": "reports/run/output.json"}', encoding="utf-8")
            self.assertEqual(scan(root), [])

    def test_machine_absolute_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "report.json").write_text('{"output": "/mnt/data/workspace/result.json"}', encoding="utf-8")
            issues = scan(root)
            self.assertEqual(len(issues), 1)
            self.assertIn("report.json:1", issues[0])

    def test_current_repository_has_no_machine_paths(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(scan(root), [])


if __name__ == "__main__":
    unittest.main()
