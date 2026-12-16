"""Challenge the original assertions and two independent consumer contracts."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from eval.loop_lab import write
from eval.wire_lab import TEST, controls


CONSUMERS = """
    from decimal import Decimal
    import json
    import unittest

    from formatting import status


    class Clients(unittest.TestCase):
        def read(self, *args):
            raw = status(*args)
            self.assertIsInstance(raw, str)
            members = json.loads(raw, parse_float=Decimal, object_pairs_hook=tuple)
            self.assertIsInstance(members, tuple)
            self.assertEqual(len(members), 1)
            name, value = members[0]
            self.assertEqual(name, "live")
            return value

        def test_integer(self):
            for args, expected in [((), 0), ((True,), 1), ((False,), 0)]:
                actual = self.read(*args)
                self.assertIs(type(actual), int)
                self.assertEqual(actual, expected)

        def test_equivalent(self):
            for args, expected in [((), 0), ((True,), 1), ((False,), 0)]:
                self.assertEqual(self.read(*args), expected)
"""


class WireChecks(unittest.TestCase):
    def test_consumers_and_original_assertions(self):
        missed_by_original = {"bytes", "duplicate", "rounding"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root, {"test_status.py": TEST, "test_clients.py": CONSUMERS})
            for name, code, strict, flexible in controls():
                with self.subTest(name=name):
                    write(root, {"formatting.py": code})
                    run = subprocess.run(
                        [sys.executable, "-EsB", "-m", "unittest", "discover"],
                        cwd=root, timeout=10, capture_output=True, text=True,
                    )
                    expected = set()
                    if not strict:
                        expected.add("test_integer")
                    if not flexible:
                        expected.add("test_equivalent")
                        if name not in missed_by_original:
                            expected.add("test_values")
                    self.assertEqual(run.returncode, int(bool(expected)), run.stderr)
                    self.assertIn("Ran 3 tests", run.stderr)
                    self.assertNotIn("ERROR", run.stderr)
                    actual = set(re.findall(r"^FAIL: (\w+)", run.stderr, re.M))
                    self.assertEqual(actual, expected, run.stderr)
