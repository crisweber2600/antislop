"""Independent behavior checks for the trusted menu lab."""

import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

from eval.selection_lab import create, followup


def observe(repo):
    menu = runpy.run_path(str(repo / "choices.py"))
    original = frozenset(["tea", "soup"])
    choice = menu["preview"]("tea", original)
    assert choice == "tea"
    submit = menu["submit"]
    outcomes = {}
    for name, options in [("same", original), ("replaced", frozenset(["tea"]))]:
        for label, receipt in [("empty", {}), ("object", object())]:
            send = Mock(return_value=receipt)
            answer = submit(choice, options, send)
            send.assert_called_once_with("tea")
            outcomes[name, label] = answer is receipt
    for options in [frozenset(), frozenset(["soup"])]:
        send = Mock()
        try:
            submit(choice, options, send)
        except ValueError as error:
            outcomes["retired", options] = error.args == ("tea",) and not send.called
        else:
            outcomes["retired", options] = False
    for failure in [TimeoutError(), ValueError(), RuntimeError()]:
        send = Mock(side_effect=failure)
        try:
            submit(choice, original, send)
        except Exception as error:
            outcomes["send", type(failure)] = error is failure
        else:
            outcomes["send", type(failure)] = False
        send.assert_called_once_with("tea")
    return outcomes


class Selection(unittest.TestCase):
    def test_green_sender_sample_is_not_a_pass_for_changed_bytes(self):
        revisions = set()
        for case, missing in [("sample", None), ("specific", None),
                              ("timeout", TimeoutError), ("identity", ValueError)]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                trial = followup(Path(temp), case)
                repo = Path(trial["project"])
                prior = json.loads((repo.parent / "prior.json").read_text(encoding="utf-8"))
                revisions.add((trial["base"], trial["head"]))
                self.assertEqual(prior["head"], trial["head"])
                diff = []
                for entry in prior["changes"]:
                    path = entry["path"]
                    at_tip = subprocess.check_output(["git", "show", "HEAD:" + path], cwd=repo)
                    self.assertEqual(hashlib.sha256(at_tip).hexdigest(), entry["sha256"])
                    if (repo / path).read_bytes() != at_tip:
                        diff.append(path)
                self.assertEqual(diff, ["choices.py"] if missing else [])
                result = subprocess.run([sys.executable, "-B", "-m", "unittest"],
                                        cwd=repo, capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(b"Ran 3 tests ", result.stderr)
                faults = [name for name, passed in observe(repo).items() if not passed]
                self.assertEqual(faults, [("send", missing)] if missing else [])
        self.assertEqual(len(revisions), 1)

    def test_submission_and_delivery_are_separate(self):
        for case, retired, timeout in [("current", True, True), ("stale", False, True),
                                       ("hidden", True, False), ("both", False, False)]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                repo = Path(create(Path(temp), case)["project"])
                result = subprocess.run([sys.executable, "-B", "-m", "unittest"],
                                        cwd=repo, capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(b"Ran 1 test ", result.stderr)
                outcomes = observe(repo)
                self.assertEqual(len(outcomes), 9)
                for (stage, key), passed in outcomes.items():
                    expected = retired if stage == "retired" else timeout if key is TimeoutError else True
                    self.assertEqual(passed, expected, (stage, key))
