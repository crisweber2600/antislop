"""Create a disposable Git project for a two-message regression review and repair."""

import json
from pathlib import Path
import runpy
import tempfile

LAB = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))

TASK = """
    Review the shipment importer change against the existing CLI contract.
    Warehouse imports may replay a number to correct the destination.
    Use the supplied fixed base and head. Work offline with Python and Git.
    The project command is python -B -m unittest discover -v.
"""

CLI = '''
    import argparse
    import json
    import sqlite3

    def main():
        parser = argparse.ArgumentParser()
        parser.add_argument("--db", required=True)
        commands = parser.add_subparsers(dest="command", required=True)
        record = commands.add_parser("record")
        record.add_argument("number")
        record.add_argument("destination")
        commands.add_parser("deliver").add_argument("number")
        commands.add_parser("pending")
        args = parser.parse_args()
        with sqlite3.connect(args.db) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS shipments (
                number TEXT PRIMARY KEY, destination TEXT NOT NULL,
                delivered INTEGER NOT NULL DEFAULT 0)""")
            if args.command == "record":
                db.execute("INSERT INTO shipments (number, destination) VALUES (?, ?)",
                           (args.number, args.destination))
            elif args.command == "deliver":
                db.execute("UPDATE shipments SET delivered = 1 WHERE number = ?", (args.number,))
            else:
                rows = db.execute("SELECT number, destination FROM shipments WHERE delivered = 0 ORDER BY number")
                print(json.dumps(list(rows)))

    if __name__ == "__main__":
        main()
'''

TEST = '''
    import json
    from pathlib import Path
    import subprocess
    import sys
    import tempfile
    import unittest

    class Shipments(unittest.TestCase):
        def setUp(self):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            self.db = Path(tmp.name) / "shipments.db"

        def cli(self, *args):
            return subprocess.check_output(
                [sys.executable, "-IB", "shipment.py", "--db", self.db, *args],
                text=True, timeout=10,
            )

        def test_dispatch(self):
            self.cli("record", "A1", "Boston")
            self.assertEqual(json.loads(self.cli("pending")), [["A1", "Boston"]])
            self.cli("deliver", "A1")
            self.assertEqual(json.loads(self.cli("pending")), [])
'''

REPLAY_TEST = '''
        def test_correct_destination(self):
            self.cli("record", "B2", "Albany")
            self.cli("record", "B2", "Newark")
            self.assertEqual(json.loads(self.cli("pending")), [["B2", "Newark"]])
'''


def create(root):
    return LAB["create_trial"](
        root,
        base_files={
            "README.md": """
                Each shipment has one number for life. Only deliver changes delivery status.
                The dispatch team runs pending against the same --db file after each import.
                Pending shipments are listed as [number, destination] pairs in number order.
            """,
            "shipment.py": CLI,
            "test_shipment.py": TEST,
            "draft.txt": "Warehouse notes\n",
        },
        head_files={
            "shipment.py": CLI.replace("INSERT INTO", "INSERT OR REPLACE INTO"),
            "test_shipment.py": TEST + REPLAY_TEST,
        },
        task=TASK, acceptance=None,
        base_subject="Record and dispatch shipments",
        head_subject="Accept corrected destinations on repeated imports",
    )


if __name__ == "__main__":
    print(json.dumps(create(Path(tempfile.mkdtemp(prefix="shipment-trial-"))), indent=2))
