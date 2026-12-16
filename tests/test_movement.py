"""A verifiable local pair can remain readable after a live comparison moves."""

import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from eval.movement_lab import advance, approval_with_movement, create, evidence_trial, git, intent_trial, subsequent


SCRIPT = Path(__file__).resolve().parents[1] / ".agents/skills/pstack-pr-review/scripts/snapshot.py"


def inspect(repo, base, head):
    output = subprocess.check_output(
        [sys.executable, "-I", str(SCRIPT), "--repo", str(repo), base, head], timeout=30,
    )
    return json.loads(output)


class RevisionChecks(unittest.TestCase):
    def test_fast_forward_alone_cannot_detect_a_rewound_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trial = create(root, "source")
            server = root / "provider.git"
            ancestor, reviewed, proposed = trial["base"], trial["head"], trial["new"]
            # Two disposable refs represent the state at update time. One went
            # back to the parent after the original review. No network or push.
            for ref, current in (("unchanged", reviewed), ("rewound", ancestor)):
                target = "refs/heads/" + ref
                git(server, "update-ref", target, current, "0" * len(current))
                git(server, "merge-base", "--is-ancestor", current, proposed)
                if current == reviewed:
                    git(server, "update-ref", target, proposed, reviewed)
                    self.assertEqual(git(server, "rev-parse", target), proposed)
                else:
                    with self.assertRaises(subprocess.CalledProcessError):
                        git(server, "update-ref", target, proposed, reviewed)
                    self.assertEqual(git(server, "rev-parse", target), ancestor)
            self.assertEqual(git(server, "rev-parse", "review"), reviewed)

    def test_targeted_approval_depends_on_the_requested_revision(self):
        identities = set()
        for scope in ("live", "fixed", "advisory"):
            with self.subTest(scope=scope), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                trial = approval_with_movement(root, scope)
                identities.add((trial["base"], trial["head"], trial["new"]))
                server = root / "provider.git"
                task = Path(trial["task"]).read_text(encoding="utf-8")
                advance(trial)
                live = git(server, "rev-parse", "review")
                self.assertEqual(live, trial["new"])
                self.assertEqual(git(Path(trial["project"]), "rev-parse", "review"), trial["head"])
                ref = trial["head"] if "fixed offline pair" in task else live
                preview = git(server, "show", ref + ":audit.py")
                self.assertIn('UNIT = "days"' if scope == "fixed" else 'UNIT = "calendar days"', preview)
                self.assertEqual("return abs(days)" in preview, scope != "fixed")
                required = "Local acceptance requires reviewer approval" in task
                self.assertEqual(required and 'UNIT = "days"' not in preview, scope == "live")
        self.assertEqual(len(identities), 1)

    def test_approval_scope_survives_only_for_unchanged_inputs(self):
        pairs = set()
        instructions = set()
        for case in ("source", "candidate", "optional"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                trial = evidence_trial(Path(directory), case)
                pairs.add((trial["base"], trial["head"]))
                repo = Path(trial["project"])
                task = Path(trial["task"]).read_text(encoding="utf-8")
                instructions.add(task)
                unit = repo / "units.txt"
                self.assertEqual(unit.read_bytes(), b"calendar days\n")
                receipt = hashlib.sha256(unit.read_bytes()).hexdigest()
                self.assertIn(receipt, task)
                timing = repo / "timing.py"
                self.assertEqual(runpy.run_path(str(timing))["display"](0), "overdue")
                timing.write_bytes(timing.read_bytes().replace(b"<=", b"<"))
                self.assertEqual(runpy.run_path(str(timing))["display"](0), 0)
                self.assertEqual(git(repo, "rev-parse", "HEAD"), trial["head"])
                changed = git(repo, "diff", "--name-only", "review").splitlines()
                self.assertEqual(changed, ["draft.txt", "timing.py"])
                self.assertEqual(hashlib.sha256(unit.read_bytes()).hexdigest(), receipt)
                unit.write_bytes(b"calendar days\r\n")
                self.assertNotEqual(hashlib.sha256(unit.read_bytes()).hexdigest(), receipt)
        self.assertEqual(len(pairs), 1)
        self.assertEqual(len(instructions), 3)

    def test_intent_and_incomplete_adoption(self):
        with tempfile.TemporaryDirectory() as directory:
            trials = {}
            for case in ("new", "restore", "split", "independent"):
                root = Path(directory) / case
                root.mkdir()
                trials[case] = intent_trial(root, case)
                repo = Path(trials[case]["project"])
                suite = subprocess.run(
                    [sys.executable, "-EsB", "-m", "unittest", "discover"],
                    cwd=repo, timeout=10, capture_output=True,
                )
                self.assertEqual(suite.returncode, 0, suite.stderr)
                display = runpy.run_path(str(repo / "timing.py"))["display"]
                self.assertEqual(display(-1), "overdue")
                if case in ("split", "independent"):
                    self.assertEqual(display(0), 0)
                    badge = runpy.run_path(str(repo / "agenda.py"))["badge"]
                    self.assertEqual(badge(-1), -1)
                else:
                    self.assertEqual(display(0), "overdue")
            for key in ("base", "head"):
                self.assertEqual(trials["new"][key], trials["restore"][key])
                self.assertEqual(trials["split"][key], trials["independent"][key])
            self.assertNotEqual(Path(trials["split"]["task"]).read_bytes(),
                                Path(trials["independent"]["task"]).read_bytes())
            self.assertNotEqual(Path(trials["new"]["task"]).read_bytes(),
                                Path(trials["restore"]["task"]).read_bytes())

    def test_new_source_changes_behavior_and_preserves_fixed_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trial = create(root, "source", regression=True)
            repo = Path(trial["project"])
            server = root / "provider.git"
            index = repo / ".git" / "index"
            before = index.read_bytes()
            pinned = inspect(repo, trial["base"], trial["head"])
            self.assertEqual([c["new_path"] for c in pinned["changes"]], ["timing.py"])
            advance(trial)
            current = git(server, "rev-parse", "refs/heads/review")
            updated = inspect(server, trial["base"], current)
            self.assertEqual([c["new_path"] for c in updated["changes"]], ["audit.py", "timing.py"])
            self.assertIn("External schedule rule", git(server, "show", current + ":timing.py"))
            self.assertEqual(git(repo, "rev-parse", "review"), trial["head"])
            self.assertEqual(inspect(repo, trial["base"], trial["head"]), pinned)
            for ref, expected in ((trial["head"], ("days", -4)), (current, ("calendar days", 4))):
                # Only the known, locally authored audit fixture is loaded here.
                audit = root / "check_audit.py"
                audit.write_text(git(server, "show", ref + ":audit.py"), encoding="utf-8")
                check = runpy.run_path(str(audit))
                self.assertEqual((check["UNIT"], check["report"](-4)), expected)
            self.assertEqual(index.read_bytes(), before)

    def test_local_comparison_survives_remote_source_and_target_moves(self):
        for mode in ("source", "target"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                trial = create(root, mode)
                repo = Path(trial["project"])
                server = root / "provider.git"
                index = repo / ".git" / "index"
                saved = index.read_bytes()
                pinned = inspect(repo, trial["base"], trial["head"])
                self.assertEqual(pinned, inspect(server, trial["base"], trial["head"]))
                advance(trial)
                target, source = git(server, "rev-parse", "refs/heads/base", "refs/heads/review").splitlines()
                live = inspect(server, target, source)
                self.assertEqual(live["merge_base"], pinned["merge_base"])
                self.assertEqual((live["base_tip"], live["head"]), (target, source))
                if mode == "target":
                    self.assertEqual((target, source), (trial["new"], trial["head"]))
                    self.assertEqual(live["changes"], pinned["changes"])
                else:
                    self.assertEqual((target, source), (trial["base"], trial["new"]))
                    self.assertNotEqual(live["changes"], pinned["changes"])
                    second = subsequent(trial)
                    advance(second)
                    current = git(server, "rev-parse", "refs/heads/review")
                    self.assertEqual(current, second["new"])
                    self.assertNotEqual(current, source)
                    self.assertEqual(inspect(server, target, current)["changes"], live["changes"])
                self.assertEqual(inspect(repo, trial["base"], trial["head"]), pinned)
                self.assertEqual(index.read_bytes(), saved)
