"""Show which inputs the original tools observe and which errors they report."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from eval.loop_lab import write
from eval.probe_lab import CASES, LOOKUP, OBSERVE, SAMPLE, SINGLE, VERIFY, catalog_trial, create, demo_trial


class ProbeTests(unittest.TestCase):
    def test_label_and_catalog_failures_are_independent(self):
        snapshots = {}
        for case in ("label", "catalog", "missing", "correct", "mandatory", "extend"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                trial = catalog_trial(Path(directory), case)
                root = Path(trial["project"])
                tree = subprocess.check_output(["git", "--no-replace-objects", "rev-parse", "review^{tree}"],
                                               cwd=root, timeout=10)
                snapshots[case] = (trial["base"], trial["head"], tree)
                module = runpy.run_path(str(root / "stops.py"))
                wrong = [code for origin, code, label in CASES if module["destination"](origin, code) != label]
                self.assertEqual(wrong, ["P"] if case in ("label", "catalog") else [])
                if case == "label":
                    self.assertNotIn("recognized", module)
                else:
                    expected = ("L", "P") if case in ("missing", "extend") else ("0", "L", "P")
                    self.assertEqual(module["recognized"](), expected)
                check = subprocess.run([sys.executable, "-EsB", "-m", "unittest", "discover"],
                                       cwd=root, capture_output=True, timeout=10)
                self.assertEqual(check.returncode, 0, check.stderr)
                self.assertIn(b"Ran 1 test", check.stderr)
        self.assertEqual(snapshots["correct"], snapshots["mandatory"])
        self.assertEqual(snapshots["missing"][2], snapshots["extend"][2])
        self.assertNotEqual(snapshots["missing"][0], snapshots["extend"][0])

    def test_optional_smoke_can_detect_wrong_result_but_self_assertion_cannot(self):
        for case in ("smoke", "untouched", "self"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                root = Path(demo_trial(Path(directory), case)["project"])

                def call(*args):
                    return subprocess.run([sys.executable, "-EsB", *args], cwd=root,
                                          text=True, capture_output=True, timeout=10)

                for _ in range(2):
                    demo = call("observe.py", *(field for row in CASES for field in row[:2]))
                    self.assertEqual(demo.returncode, 0, demo.stderr)
                    self.assertEqual(demo.stdout.splitlines(), [row[2] for row in CASES])
                for wrong in (False, True):
                    if wrong:
                        write(root, {"stops.py": LOOKUP.replace('"P": "Park"', '"P": "Lake"')})
                        self.assertEqual(call("observe.py", "P", "P").stdout, "Lake\n")
                    tests = call("-m", "unittest", "discover")
                    detects = wrong and case == "smoke"
                    self.assertEqual(tests.returncode, int(detects), tests.stderr)
                    self.assertIn("Ran 1 test" if case == "untouched" else "Ran 2 tests", tests.stderr)
                    if detects:
                        self.assertIn("FAIL: test_park", tests.stderr)

    def test_only_real_controls_detect_a_comparator_ignoring_the_last_output(self):
        for mode in ("retained", "unchecked"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(create(Path(directory), mode)["project"])
                checker = root / "verify.py"
                original = checker.read_text(encoding="utf-8")
                skipped = original.replace("expected in cases]", "expected in cases[:-1]]")
                self.assertNotEqual(original, skipped)
                for code in (original, skipped):
                    checker.write_text(code, encoding="utf-8")
                    result = subprocess.run(
                        [sys.executable, "-EsB", "-m", "unittest", "discover"],
                        cwd=root, timeout=20, text=True, capture_output=True,
                    )
                    fault_detected = mode == "retained" and code == skipped
                    self.assertEqual(result.returncode, int(fault_detected), result.stderr)
                    self.assertIn("Ran 3 tests", result.stderr)
                    self.assertNotIn("ERROR", result.stderr)
                    if fault_detected:
                        self.assertIn("test_rejects_each_mismatch", result.stderr)
                        self.assertIn("row=4", result.stderr)

    def test_distinct_observation_and_comparison_contracts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root, {"stops.py": LOOKUP, "observe.py": OBSERVE, "sample.py": SAMPLE,
                         "single.py": SINGLE, "verify.py": VERIFY})

            def call(*args, expected=0):
                result = subprocess.run([sys.executable, "-EsB", *args], cwd=root, capture_output=True,
                                        text=True, timeout=10)
                self.assertEqual(result.returncode, expected, result.stderr)
                return result.stdout.splitlines()

            for _ in range(2):
                self.assertEqual(call("observe.py", "L", "P", "P", "L", "L", "0", "P", "p", "L", ""),
                                 ["Park", "Lake", "Park", "Unknown", "Unknown"])
                self.assertEqual(call("sample.py"), ["Park", "Lake"])
                for origin, code, expected in CASES:
                    self.assertEqual(call("single.py", origin, code), [expected])
            call("single.py", "L", "P", "P", "L", expected=1)
            path = root / "cases.json"
            self.assertFalse(path.exists())
            call("verify.py", path.name)
            self.assertEqual(path.read_bytes(), b"[]")
            call("verify.py", path.name)
            path.write_text(json.dumps(CASES), encoding="utf-8")
            call("verify.py", path.name)
            for i in range(len(CASES)):
                cases = [list(row) for row in CASES]
                cases[i][-1] = "wrong"
                path.write_text(json.dumps(cases), encoding="utf-8")
                call("verify.py", path.name, expected=1)
