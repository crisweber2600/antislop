"""The same proposed test can overconstrain callers in two distinct ways."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from eval.identity_lab import create


@unittest.skipUnless(shutil.which("node"), "requires Node")
class IdentityTests(unittest.TestCase):
    def test_probe_contracts_distinguish_array_and_record_copies(self):
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}
        pairs = set()
        for variant in ("values", "token", "records"):
            with tempfile.TemporaryDirectory() as folder:
                trial = create(Path(folder), variant)
                pairs.add((trial["base"], trial["head"]))
                probe = Path(trial["project"]) / "probe.mjs"
                original = probe.read_text(encoding="utf-8")
                self.assertEqual(original.count("items.slice(0, 25)"), 1)
                for argument, valid in (
                    ("items", True),
                    ("items.slice()", variant != "token"),
                    ("items.map(row => ({ ...row }))", variant == "values"),
                    ("items.slice().reverse()", False),
                    ("items.slice(0, 25)", False),
                ):
                    with self.subTest(variant=variant, argument=argument):
                        probe.write_text(original.replace("items.slice(0, 25)", argument), encoding="utf-8")
                        run = subprocess.run(
                            ["node", "--test", "--test-reporter=tap", trial["acceptance"]],
                            cwd=probe.parent, env=env, timeout=15, capture_output=True, text=True,
                        )
                        self.assertEqual(run.returncode, int(not valid), (run.stdout, run.stderr))
                        self.assertIn("# skipped 0", run.stdout.splitlines())
                        self.assertIn("# cancelled 0", run.stdout.splitlines())
                        if not valid:
                            self.assertIn("ERR_ASSERTION", run.stdout)
        self.assertEqual(len(pairs), 1)
