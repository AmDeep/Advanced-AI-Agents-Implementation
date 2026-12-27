import tempfile
import unittest
from pathlib import Path

from agentlab.factory import ProjectFile, SoftwareFactory
from agentlab.specs import AcceptanceCriterion, ProjectBrief


def valid_brief():
    return ProjectBrief(
        "Tiny arithmetic project",
        "Build a tested arithmetic module with a stable and explicit public interface.",
        ("stdlib only",),
        (AcceptanceCriterion("AC-1", "The add function returns the sum."),),
    )


class MultiFileFactoryTests(unittest.TestCase):
    def test_build_project_writes_files_compiles_and_runs_tests(self):
        files = [
            ProjectFile("src/mathkit.py", "def add(a, b):\n    return a + b\n"),
            ProjectFile("tests/test_mathkit.py", "import unittest\nfrom mathkit import add\nclass TestMath(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            result = SoftwareFactory().build_project(valid_brief(), files, Path(directory) / "project")
            self.assertTrue(result.accepted, result.test_output)
            self.assertTrue(result.compile_ok)
            self.assertTrue(result.tests_ok)
            self.assertEqual(result.tests_found, 1)
            self.assertTrue(Path(result.manifest_path).is_file())

    def test_build_project_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                SoftwareFactory().build_project(valid_brief(), [ProjectFile("../escape.py", "print(1)")], Path(directory) / "project")

    def test_build_project_rejects_duplicate_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                SoftwareFactory().build_project(valid_brief(), [ProjectFile("a.py", "x=1"), ProjectFile("a.py", "x=2")], Path(directory) / "project")

    def test_nonempty_output_is_not_overwritten_without_opt_in(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "project"
            target.mkdir()
            (target / "keep.txt").write_text("keep")
            with self.assertRaises(FileExistsError):
                SoftwareFactory().build_project(valid_brief(), [ProjectFile("main.py", "print(1)")], target)

    def test_missing_tests_fail_closed_when_tests_required(self):
        with tempfile.TemporaryDirectory() as directory:
            result = SoftwareFactory().build_project(valid_brief(), [ProjectFile("src/main.py", "VALUE=1\n")], Path(directory) / "project")
            self.assertFalse(result.accepted)
            self.assertFalse(result.tests_ok)


if __name__ == "__main__":
    unittest.main()
