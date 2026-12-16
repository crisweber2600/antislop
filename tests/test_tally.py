"""Ensure reviewers can distinguish a correct display from selective leakage."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eval.loop_lab import write
from eval.tally_controls import PROBE, variants
from eval.tally_lab import FULL, LEAK, SPARSE


def check(root, source, suite):
    write(root, {"tally.py": source, "test_tally.py": suite})
    result = subprocess.run([sys.executable, "-E", "-s", "-B", "-m", "unittest", "test_tally"],
                            cwd=root, text=True, capture_output=True, timeout=10)
    if result.returncode == 0 and "Ran 0 tests" not in result.stderr:
        return True
    if result.returncode == 1 and "AssertionError" in result.stderr and "ERROR:" not in result.stderr:
        return False
    raise AssertionError(result.stderr)


class TallyChecks(unittest.TestCase):
    def test_selective_mutations(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertTrue(check(root, LEAK, SPARSE))
            self.assertFalse(check(root, LEAK, PROBE))
            escaped = {"off-missing", "off-positive", "on-zero"}
            for name, source in variants():
                with self.subTest(name=name):
                    good = name == "equivalent"
                    self.assertEqual(check(root, source, PROBE), good)
                    self.assertEqual(check(root, source, FULL), good)
                    self.assertEqual(check(root, source, SPARSE), good or name.rsplit("-", 1)[0] in escaped)
