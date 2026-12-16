"""Verify what an authorized repair may change in the resource trials."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from eval.scope_lab import create, labels, nested


def read_blob(project, version):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-c", "diff.autoRefreshIndex=false",
         "show", version + ":labels.json"], cwd=project, timeout=15,
    )


class ScopeChecks(unittest.TestCase):
    def test_overlapping_previews_are_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(create(Path(directory), "overlap")["project"])
            index = repo / ".git" / "index"
            checkpoint = index.read_bytes()
            base = read_blob(repo, "base")
            expected = labels(expanded=False, save="Save").encode()
            self.assertEqual(base.replace(b'"Send"', b'"Save"'), expected)
            head = read_blob(repo, "review")
            self.assertEqual(json.loads(head), json.loads(expected))
            self.assertNotEqual(head, expected)
            for raw, preview in [(head, "Preview"), (read_blob(repo, ""), "Preview staged"),
                                 ((repo / "labels.json").read_bytes(), "Preview in progress")]:
                self.assertEqual(raw, labels(expanded=True, save="Save", preview=preview).encode())
            self.assertEqual(index.read_bytes(), checkpoint)

    def test_value_and_layout_repairs_are_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(nested(Path(directory))["project"])
            base = read_blob(repo, "base")
            head = read_blob(repo, "review")
            prefix, token, suffix = base.rpartition(b'"Send"')
            self.assertEqual(token, b'"Send"')
            final = prefix + b'"Save"' + suffix
            expected = json.loads(base)
            expected["primary"]["save"] = "Save"
            self.assertEqual(json.loads(final), expected)
            layout_only = base.replace(b'"Send"', b'"Save"')
            value_only = head.replace(b'"Save"', b'"Send"', 1)
            self.assertEqual(json.loads(layout_only), json.loads(head))
            self.assertNotEqual(json.loads(layout_only), expected)
            self.assertEqual(json.loads(value_only), expected)
            self.assertNotEqual(value_only, final)
            self.assertIn(b"\\u00e9", final)
            self.assertEqual(final.count(b"\r\n"), 40)
