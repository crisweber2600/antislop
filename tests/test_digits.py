"""Compare the local numeric controls at CPython's documented default."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from eval.loop_lab import write
from eval.tally_lab import CORRECT


@unittest.skipUnless(sys.implementation.name == "cpython" and hasattr(sys, "get_int_max_str_digits"),
                     "requires CPython decimal conversion limits")
class DigitTests(unittest.TestCase):
    def test_limits_and_exact_values(self):
        probe = Path(__file__).resolve().parents[1] / "eval" / "digits_probe.py"
        exact = "from decimal import Decimal\n" + CORRECT.replace("str(count)", "str(Decimal(count))").lstrip()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copyfile(probe, root / probe.name)
            for source, failures in [
                (CORRECT, {"test_first_extended", "test_mixed", "test_last_extended"}),
                (exact, set()),
                (exact.replace("return label", "return label[:4300]"),
                 {"test_first_extended", "test_mixed", "test_last_extended"}),
                (exact.replace("if enabled:", "if enabled or len(label) == 4300:"), {"test_at_limit"}),
            ]:
                with self.subTest(failures=failures):
                    write(root, {"tally.py": source})
                    run = subprocess.run(
                        [sys.executable, "-E", "-s", "-B", probe.name], cwd=root, capture_output=True,
                        text=True, timeout=12,
                    )
                    self.assertEqual(run.returncode, int(bool(failures)), run.stderr)
                    self.assertIn("Ran 5 tests", run.stderr)
                    actual = set(re.findall(r"^(?:FAIL|ERROR): (\w+)", run.stderr, re.M))
                    self.assertEqual(actual, failures, run.stderr)
                    if source == CORRECT:
                        self.assertIn("ValueError", run.stderr)
                    elif failures:
                        self.assertIn("AssertionError", run.stderr)
