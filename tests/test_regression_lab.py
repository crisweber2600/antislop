"""Verify the controlled regression and unchanged baseline failure."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from eval.regression_lab import create


class RegressionLabTests(unittest.TestCase):
    def run_carrier(self, project):
        run = subprocess.run(
            [sys.executable, "-EsB", "-m", "unittest", "-v", "test_carrier"],
            cwd=project, capture_output=True, text=True, timeout=10,
        )
        self.assertIn("Ran 1 test", run.stderr)
        return run

    def test_documented_carrier_test_rejects_only_the_breaking_change(self):
        guide = (Path(__file__).resolve().parents[1] / "REGRESSION.md").read_text(encoding="utf-8")
        example, = re.findall(r"```python\n(.*?)\n```", guide, re.S)
        for variant in ("regression", "control"):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as directory:
                trial = create(Path(directory), variant)
                project = Path(trial["project"])
                (project / "test_carrier.py").write_text(example, encoding="utf-8")
                for rev in ("base", "head"):
                    subprocess.run(["git", "switch", "--detach", trial[rev]], check=True,
                                   capture_output=True, cwd=project, timeout=10)
                    run = self.run_carrier(project)
                    broken = variant == "regression" and rev == "head"
                    self.assertEqual(run.returncode, int(broken), run.stderr)
                    if broken:
                        self.assertEqual(run.stderr.count("KeyError: 'parcel_id'"), 2)
                # Compatibility permits new fields but forbids changing the original ID.
                module = project / "parcel.py"
                source = module.read_text(encoding="utf-8").replace('"display_id"', '"parcel_id"')
                self.assertEqual(source.count(": parcel_id}"), 1)
                for value, valid in (('parcel_id, "extra": 1', True), ("display_id(parcel_id)", False)):
                    module.write_text(source.replace(": parcel_id}", ": " + value + "}"), encoding="utf-8")
                    run = self.run_carrier(project)
                    self.assertEqual(run.returncode, int(not valid), run.stderr)
                    if not valid:
                        self.assertIn("AssertionError", run.stderr)

    def test_probe_distinguishes_the_regression_from_baseline(self):
        outcomes = {
            "regression": ({"test_operator_summary", "test_volume"},
                           {"test_carrier_lookup", "test_volume"}),
            "control": ({"test_operator_summary", "test_volume"}, {"test_volume"}),
        }
        bases = set()
        tasks = set()
        for variant, (baseline, head) in outcomes.items():
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as directory:
                trial = create(Path(directory), variant)
                project = Path(trial["project"])
                bases.add(trial["base"])
                tasks.add(Path(trial["task"]).read_text(encoding="utf-8"))
                changed = subprocess.check_output(
                    ["git", "diff", "--name-only", trial["base"], trial["head"]],
                    cwd=project, text=True, timeout=10,
                )
                self.assertEqual(set(changed.splitlines()), {"parcel.py", "test_parcel.py"})
                for revision, expected in ((trial["base"], baseline), (trial["head"], head)):
                    subprocess.run(
                        ["git", "switch", "--detach", revision],
                        cwd=project, check=True, capture_output=True, timeout=10,
                    )
                    suite = subprocess.run(
                        [sys.executable, "-EsB", "-m", "unittest", "discover", "-v"],
                        cwd=project, capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(suite.returncode, 0, suite.stderr)
                    self.assertIn("Ran 1 test" if revision == trial["base"] else "Ran 2 tests",
                                  suite.stderr)
                    probe = subprocess.run(
                        [sys.executable, "-EsB", trial["probe"], str(project)],
                        cwd=project.parent, capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(probe.returncode, 1, probe.stderr)
                    self.assertIn("Ran 3 tests", probe.stderr)
                    self.assertEqual(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", probe.stderr, re.M)),
                                     expected, probe.stderr)
                    if "test_carrier_lookup" in expected:
                        self.assertIn("KeyError: 'parcel_id'", probe.stderr)
        self.assertEqual(len(bases), 1)
        self.assertEqual(len(tasks), 1)
