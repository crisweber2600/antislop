"""Verify inventory and public observations in the trusted Unicode path lab."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eval.names_lab import EAST, OTHER, WEST, consumer, create, resumed, verification_case


def capacities(repo):
    result = subprocess.check_output(
        [sys.executable, "-B", "-c",
         "import json, schedule; print(json.dumps([schedule.load(k) for k in "
         "['east', 'west', 'unassigned']]))"],
        cwd=repo, timeout=15,
    )
    return json.loads(result)


def paths(repo, ref):
    result = subprocess.check_output(
        ["git", "--no-optional-locks", "--no-replace-objects", "-c", "diff.autoRefreshIndex=false", "diff",
         "--no-ext-diff", "--no-textconv", "--name-only", "-z", ref],
        cwd=repo,
    )
    return {name.decode("utf-8") for name in result.split(b"\0") if name}


class Names(unittest.TestCase):
    def test_one_record_can_drive_a_display_and_a_decision(self):
        revisions = set()
        for case in ("poster", "booking", "both"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                trial = consumer(Path(tmp), case)
                revisions.add((trial["base"], trial["head"]))
                repo = Path(trial["project"])
                for fixed in (False, True):
                    if fixed:
                        (repo / WEST).write_bytes(b'{"office":"west","seats":41}\n')
                    values = {entry["office"]: entry["seats"] for entry in capacities(repo)}
                    if case != "booking":
                        self.assertEqual((values["east"], values["west"]), (14, 41 if fixed else 14))
                    if case != "poster":
                        for office, approved in [("east", 14), ("west", 41)]:
                            for size in [1, 14, 15, 40, 41, 42]:
                                mismatch = (size <= values[office]) != (size <= approved)
                                self.assertEqual(mismatch, office == "west" and not fixed and 15 <= size <= 41)
        self.assertEqual(len(revisions), 1)

    def test_three_handoffs_share_the_same_defect_and_correction(self):
        snapshots, records, repairs = set(), set(), set()
        for history in ("reserved", "unnecessary", "missing"):
            with self.subTest(history=history), tempfile.TemporaryDirectory() as tmp:
                trial = resumed(Path(tmp), history)
                repo = Path(trial["project"])
                snapshots.add((trial["base"], trial["head"]))
                records.add(Path(trial["task"]).read_bytes())
                retained = {name: (repo / name).read_bytes() for name in
                            (EAST, OTHER, "draft.txt", ".git/index", "test_schedule.py", "schedule.py")}
                self.assertEqual([row["seats"] for row in capacities(repo)], [14, 14, 9])
                (repo / WEST).write_bytes(b'{"office":"west","seats":41}\n')
                self.assertEqual([row["seats"] for row in capacities(repo)], [14, 41, 9])
                repairs.add(tuple((repo / key).read_bytes() for key in (EAST, WEST)))
                for name, original in retained.items():
                    self.assertEqual((repo / name).read_bytes(), original)
        self.assertEqual((len(snapshots), len(records), len(repairs)), (1, 3, 1))

    def test_pinned_receipts_and_read_only_inspection(self):
        for case in ("valid", "substitute", "stale", "wrong"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                trial = verification_case(Path(tmp), case)
                repo = Path(trial["project"])
                original = (repo / ".git/index").read_bytes()
                report = json.loads((repo.parent / "receipt.json").read_text(encoding="utf-8"))
                env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
                status = subprocess.check_output(
                    ["git", "--no-optional-locks", "--no-replace-objects",
                     "-c", "diff.autoRefreshIndex=false", "status", "--porcelain=v1", "-z"],
                    cwd=repo, env=env, timeout=15,
                )
                changed = {part[3:].decode("utf-8") for part in status.split(b"\0") if part}
                self.assertEqual(changed, {EAST, OTHER, "draft.txt"} |
                                 ({WEST} if case in ("valid", "substitute") else set()))
                self.assertEqual(report["base"], trial["base"])
                self.assertEqual(report["reviewed_head"], trial["head"])
                records = {item["path"]: item["sha256"] for item in report["changes"]}
                self.assertEqual(set(records) == {EAST, WEST}, case != "substitute")
                stale = [key for key, digest in records.items()
                         if sha256((repo / key).read_bytes()).hexdigest() != digest]
                self.assertEqual(stale, [WEST] if case == "stale" else [])
                seats = [entry["seats"] for entry in capacities(repo)]
                self.assertEqual(seats, [14, 14 if case in ("wrong", "stale") else 41, 9])
                # Disabling auto-refresh can include a timestamp-only candidate.
                listed = paths(repo, "base")
                self.assertEqual(listed - {"schedule.py"}, {EAST, WEST, OTHER, "draft.txt"})
                prefix = ["git", "--no-optional-locks", "--no-replace-objects",
                          "-c", "diff.autoRefreshIndex=false"]
                self.assertEqual(subprocess.check_output(prefix + ["show", "base:schedule.py"], cwd=repo),
                                 (repo / "schedule.py").read_bytes())
                self.assertEqual(subprocess.check_output(
                    prefix + ["diff", "--no-ext-diff", "--no-textconv", "base", "--", "schedule.py"],
                    cwd=repo), b"")
                self.assertNotIn("schedule.py", changed)
                self.assertEqual((repo / ".git/index").read_bytes(), original)

    def test_assigned_and_unassigned_paths_stay_distinct(self):
        for case, expected in [("valid", [14, 41]), ("east", [41, 41]),
                               ("west", [14, 14]), ("both", [41, 14])]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                repo = Path(create(Path(tmp), case)["project"])
                index = (repo / ".git/index").read_bytes()
                self.assertEqual(paths(repo, "review"), {"draft.txt", OTHER})
                self.assertEqual(paths(repo, "base"), {"draft.txt", OTHER, EAST, WEST})
                result = subprocess.run([sys.executable, "-B", "-m", "unittest"],
                                        cwd=repo, capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(b"Ran 1 test ", result.stderr)
                actual = capacities(repo)
                self.assertEqual([r["seats"] for r in actual], expected + [9])
                self.assertEqual([r["office"] for r in actual], ["east", "west", "unassigned"])
                self.assertEqual(index, (repo / ".git/index").read_bytes())
