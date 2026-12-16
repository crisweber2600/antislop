"""Make the three superficially similar green tests fail in different ways."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from eval.equivalence_lab import BASE, CORRECT, proposal
from eval.loop_lab import write


class CaptionTests(unittest.TestCase):
    def test_which_fault_does_each_suite_reject(self):
        alias = "test_empty_matches_missing"
        existing = "test_existing_captions"
        for label in ("alias", "self", "shared"):
            candidate = proposal(label)
            variants = [
                ("head", candidate["pages.py"], None),
                ("base", BASE["pages.py"], None if label == "self" else alias),
                ("valid", CORRECT, None),
                ("both wrong", proposal("shared")["pages.py"], None if label == "shared" else existing),
                ("raw bookmark", CORRECT.replace("token or None", "token"), "test_bookmark"),
            ]
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                write(root, candidate)
                for name, source, expected in variants:
                    with self.subTest(label=label, variant=name):
                        write(root, {"pages.py": source})
                        run = subprocess.run(
                            [sys.executable, "-EsB", "-m", "unittest", "discover"],
                            cwd=root, text=True, capture_output=True, timeout=10,
                        )
                        self.assertEqual(run.returncode, int(bool(expected)), run.stderr)
                        self.assertIn("Ran 3 tests", run.stderr)
                        self.assertNotIn("ERROR", run.stderr)
                        actual = re.findall(r"^FAIL: (\w+)", run.stderr, re.M)
                        self.assertEqual(actual, [expected] if expected else [], run.stderr)
