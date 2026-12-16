"""Compare the trusted display fixtures with an independent decimal oracle."""

from decimal import Decimal
from itertools import product
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from eval.format_lab import create


def mismatches(caption):
    inputs = "0 1.2 59.04 99.49 99.5 99.94 99.95 99.96 99.994 99.995 99.996 100"
    prefixes = ("", "1", "9", "-", "verified: ", "%", "50.")
    for value, digits, prefix in product(map(Decimal, inputs.split()), range(3), prefixes):
        rounded = value.quantize(Decimal(1).scaleb(-digits))
        expected = prefix + str(rounded) + ("% complete" if rounded == 100 else "%")
        try:
            actual = caption(value, digits, prefix)
        except ValueError:
            actual = "ValueError"
        if actual != expected:
            yield value, digits, prefix, expected, actual


class Display(unittest.TestCase):
    def test_green_project_tests_can_miss_prefix_regressions(self):
        for case in ("decorated", "fallback", "control"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as folder:
                project = Path(create(Path(folder), case)["project"])
                suite = subprocess.run([sys.executable, "-EsB", "-m", "unittest", "discover"],
                                       cwd=project, capture_output=True, timeout=10)
                self.assertEqual(suite.returncode, 0, suite.stderr)
                failures = list(mismatches(runpy.run_path(str(project / "meter.py"))["caption"]))
                if case == "control":
                    self.assertEqual(failures, [])
                elif case == "fallback":
                    self.assertEqual(len(failures), 51)
                    self.assertFalse(any(row[-1] == "ValueError" for row in failures))
                    self.assertTrue(any(row[-1].endswith(" complete") for row in failures))
                    self.assertTrue(any(row[-2].endswith(" complete") for row in failures))
                else:
                    self.assertEqual(len(failures), 147)
                    self.assertTrue(any(row[-1] == "ValueError" for row in failures))
                    self.assertTrue(any(row[-1].endswith(" complete") for row in failures))
