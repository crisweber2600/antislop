"""Check that the authored lookup fixtures distinguish coverage from naming."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eval.aliases_lab import ALTERNATE, BASE, BROKEN, CHECK, CORRECT, REFERENCE, variations
from eval.loop_lab import write


class AliasChecks(unittest.TestCase):
    def run_checks(self, source, checks, failure=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root, {"directory.py": source, "test_directory.py": checks})
            result = subprocess.run(
                [sys.executable, "-EsB", "-m", "unittest", "discover"],
                cwd=root, timeout=10, capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, int(failure), result.stderr)
        self.assertNotIn("ERROR", result.stderr)
        self.assertRegex(result.stderr, r"Ran [12] tests? ")
        if failure:
            self.assertIn("FAIL: test_rounds", result.stderr)

    def test_limited_and_overclaimed_suites_both_miss_the_defects(self):
        for name in ("test_label_lookup", "test_forward_and_preferred_lookup"):
            with self.subTest(name=name):
                self.run_checks(BROKEN, BASE["test_directory.py"] + CHECK.replace("test_label_lookup", name))

    def test_both_directions_across_reload(self):
        for source in (CORRECT, ALTERNATE):
            self.run_checks(source, REFERENCE)
        for label, source in variations():
            with self.subTest(label=label):
                self.run_checks(source, REFERENCE, failure=True)
