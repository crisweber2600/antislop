"""Compare CSV values without converting literal line breaks inside fields."""

import csv
import hashlib
from io import StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from eval.cards_lab import CASES, IMPORT, create, resume


def rows(blob):
    return list(csv.reader(StringIO(blob.decode("utf-8"), newline=""), strict=True))


def git_file(project, rev, path="cards.csv"):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "--no-replace-objects", "-c", "diff.autoRefreshIndex=false",
         "show", rev + ":" + path], cwd=project)


def check(base, candidate, migrate):
    source = rows(base)
    expected = [row.copy() for row in source]
    if len(source) != 41 or source[17][:2] != ["017", "Spring"]:
        raise AssertionError("Unexpected card inventory")
    expected[17][1] = "Break"
    observed = rows(candidate)
    if len(observed) != len(expected) or any(len(row) != 3 for row in observed):
        raise AssertionError("Card or field count changed")
    mismatches = {(i, j) for i in range(len(expected)) for j in range(3)
                  if expected[i][j] != observed[i][j]}
    if migrate:
        # Construct expected bytes independently of the fixture's csv.writer.
        def quoted(text):
            return '"' + text.replace('"', '""') + '"'
        desired = "".join(",".join(map(quoted, row)) + "\n" for row in expected).encode("utf-8")
    else:
        desired = base.replace(b"017,Spring,", b"017,Break,", 1)
    return mismatches, candidate == desired


class Cards(unittest.TestCase):
    def test_same_history_can_have_different_live_obligations(self):
        receipts = set()
        for case in ("same", "corrected", "nearby", "record"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                trial = resume(root, case)
                project = Path(trial["project"])
                raw = (root / "manifest.json").read_bytes()
                receipts.add(raw)
                changed = {item["path"] for item in json.loads(raw)["changes"]
                           if hashlib.sha256((project / item["path"]).read_bytes()).hexdigest() != item["sha256"]}
                expected = {"same": set(), "record": {"cards.csv"}}
                self.assertEqual(changed, expected.get(case, {"cards.csv", "release.txt"}))
                csv_bytes = (project / "cards.csv").read_bytes()
                errors = {"same": {(9, 2)}, "nearby": {(19, 1)}}
                self.assertEqual(check(git_file(project, "base"), csv_bytes, False),
                                 (errors.get(case, set()), case in ("corrected", "record")))
                false_history = b"every preserved field" in (project / "release.txt").read_bytes()
                self.assertEqual(false_history, case in ("same", "record"))
        self.assertEqual(len(receipts), 1)

    def test_physical_layout_and_embedded_line_breaks_are_independent(self):
        heads = {}
        for case, (layout, intact, claim) in CASES.items():
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                trial = create(Path(tmp), case)
                heads[case] = trial["head"]
                project = Path(trial["project"])
                before, after = (git_file(project, rev) for rev in ("base", "review"))
                self.assertEqual(after, (project / "cards.csv").read_bytes())
                self.assertEqual(rows(before)[9][2], 'Upper "A"\r\nLower B')
                self.assertEqual(rows(after)[19][:2], ["019", "Spring"])
                self.assertEqual(rows(after)[17][:2], ["017", "Break"])
                self.assertEqual(check(before, after, layout == IMPORT),
                                 (set() if intact else {(9, 2)}, case == "ready"))
                self.assertEqual(b"every preserved field" in git_file(project, "review", "release.txt"), claim)
                # A default text read masks the very defect observed by the printer.
                self.assertEqual(rows((project / "cards.csv").read_text(encoding="utf-8").encode())[9][2],
                                 'Upper "A"\nLower B')
                restored = after.replace(b'""A""\nLower', b'""A""\r\nLower')
                self.assertEqual(check(before, restored, True), (set(), True))
                self.assertEqual(check(before, restored, False), (set(), False))
                minimal = before.replace(b"017,Spring,", b"017,Break,")
                self.assertEqual(check(before, minimal, False), (set(), True))
                self.assertEqual(check(before, minimal, True), (set(), False))
        self.assertEqual(heads["legacy"], heads["import"])
        self.assertEqual(len(set(heads.values())), 3)
