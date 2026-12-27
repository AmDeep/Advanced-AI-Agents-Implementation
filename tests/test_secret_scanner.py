from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.check_secrets import scan


class SecretScannerTests(unittest.TestCase):
    def test_scanner_does_not_match_its_own_regex_definition(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "check_secrets.py").write_text((ROOT / "scripts/check_secrets.py").read_text(encoding="utf-8"), encoding="utf-8")
            self.assertEqual(scan(root), [])

    def test_scanner_detects_synthetic_key_prefix(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            synthetic_key = "s" + "k-" + "a" * 28
            (root / "fixture.txt").write_text("credential=" + synthetic_key, encoding="utf-8")
            findings = scan(root)
            self.assertEqual(len(findings), 1)
            self.assertIn("OpenAI-style key", findings[0])

    def test_environment_files_are_rejected_except_example(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".env").write_text("DEMO=value", encoding="utf-8")
            (root / ".env.example").write_text("KEY=replace-me", encoding="utf-8")
            findings = scan(root)
            self.assertEqual(len(findings), 1)
            self.assertIn("environment/credential file", findings[0])


if __name__ == "__main__":
    unittest.main()
