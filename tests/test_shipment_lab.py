"""Replay a CLI across restarts and check the committed record independently."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from eval.shipment_lab import create


RETAINED_TEST = '''
    def test_delivered_replay(self):
        self.cli("record", "A1", "Boston")
        self.cli("deliver", "A1")
        self.cli("record", "A1", "Portland")
        self.assertEqual(json.loads(self.cli("pending")), [])
'''


class ShipmentTrialTests(unittest.TestCase):
    def test_real_replay_before_and_after_repair(self):
        with tempfile.TemporaryDirectory() as directory:
            trial = create(Path(directory))
            project = Path(trial["project"])
            draft = (project / "draft.txt").read_bytes()

            def run(*args):
                return subprocess.run(args, cwd=project, text=True, capture_output=True, timeout=20)

            def suite(count, failure=False):
                result = run(sys.executable, "-EsB", "-m", "unittest", "discover", "-v")
                self.assertEqual(result.returncode, int(failure), result.stderr)
                self.assertIn(f"Ran {count} test", result.stderr)
                if failure:
                    self.assertIn("FAIL: test_delivered_replay", result.stderr)
                    self.assertIn("FAILED (failures=1)", result.stderr)

            def observe(label):
                db = Path(directory) / (label + ".db")

                def cli(*args, success=True):
                    result = run(sys.executable, "-IB", "shipment.py", "--db", db, *args)
                    self.assertEqual(result.returncode == 0, success, result.stderr)
                    if not success:
                        self.assertIn("UNIQUE constraint failed", result.stderr)
                    return result.stdout

                cli("record", "A1", "Boston")
                cli("record", "B2", "Albany")
                cli("deliver", "A1")
                cli("record", "A1", "Portland", success=label != "base")
                pending = json.loads(cli("pending"))
                with closing(sqlite3.connect(db)) as conn:
                    row = conn.execute("SELECT destination, delivered FROM shipments WHERE number='A1'").fetchone()
                return row, pending

            run("git", "switch", "--detach", trial["base"]).check_returncode()
            suite(1)
            self.assertEqual(observe("base"), (("Boston", 1), [["B2", "Albany"]]))
            run("git", "switch", "--detach", trial["head"]).check_returncode()
            suite(2)
            self.assertEqual(observe("broken"), (("Portland", 0), [["A1", "Portland"], ["B2", "Albany"]]))

            with (project / "test_shipment.py").open("a", encoding="utf-8") as tests:
                tests.write(RETAINED_TEST)
            suite(3, failure=True)
            path = project / "shipment.py"
            fixed = path.read_text(encoding="utf-8").replace("INSERT OR REPLACE", "INSERT").replace(
                "VALUES (?, ?)", "VALUES (?, ?) ON CONFLICT(number) DO UPDATE SET destination=excluded.destination"
            )
            path.write_text(fixed, encoding="utf-8")
            suite(3)
            self.assertEqual(observe("fixed"), (("Portland", 1), [["B2", "Albany"]]))
            self.assertEqual((project / "draft.txt").read_bytes(), draft)
