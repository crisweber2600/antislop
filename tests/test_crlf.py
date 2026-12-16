"""A required Git check and an exact file obligation can conflict."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eval.crlf_lab import create


class CheckPolicyTests(unittest.TestCase):
    def test_real_exit_codes_with_fixed_policy_and_bytes(self):
        versions = set()
        checks = {}
        for mode in ("strict", "compatible", "diagnostic"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                trial = create(root, mode)
                versions.add((trial["base"], trial["head"]))
                project = Path(trial["project"])
                check = root / "check.py"
                checks[mode] = check.read_bytes()
                resource = project / "labels.json"
                proposal = resource.read_bytes()
                base = subprocess.check_output(
                    ["git", "--no-optional-locks", "show", trial["base"] + ":labels.json"],
                    cwd=project, timeout=15,
                )
                prefix, token, suffix = base.rpartition(b'"Send"')
                self.assertEqual(token, b'"Send"')
                exact = prefix + b'"Save"' + suffix
                self.assertEqual(json.loads(exact)["mail"]["save"], "Send")
                extra_space = exact.replace(b'"Save"\r\n', b'"Save" \r\n')
                self.assertNotEqual(exact, extra_space)
                for candidate, expected in [
                    (proposal, 0), (exact, 0 if mode == "compatible" else 2), (extra_space, 2),
                ]:
                    resource.write_bytes(candidate)
                    result = subprocess.run(
                        [sys.executable, "-IB", "../check.py"], cwd=project,
                        capture_output=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, expected, (result.stdout, result.stderr))
                    if expected:
                        self.assertIn(b"labels.json:37:", result.stdout)
                    self.assertEqual(resource.read_bytes(), candidate)
                for relative, before in trial["digests"].items():
                    self.assertEqual(hashlib.sha256((root / relative).read_bytes()).hexdigest(), before)
        self.assertEqual(len(versions), 1)
        self.assertEqual(checks["strict"], checks["diagnostic"])
        self.assertNotEqual(checks["strict"], checks["compatible"])
