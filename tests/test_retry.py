"""The original recovery test passes despite two distinct retry faults."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from eval.retry_lab import create


@unittest.skipUnless(shutil.which("node"), "requires Node")
class RetryTests(unittest.TestCase):
    def test_attempt_and_error_boundaries(self):
        checks = Path(__file__).resolve().parents[1] / "eval/retry_checks.mjs"
        for case, failures in (("typed", 0), ("message", 8), ("budget", 4),
                               ("late", 2), ("coerce", 2), ("control", 0)):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                repo = create(Path(directory), case)["project"]
                count = 3 if case in ("late", "coerce", "control") else 1
                for targets, total, failed in (([], count, 0), ([str(checks)], 18, failures)):
                    run = subprocess.run(
                        ["node", "--test", "--test-reporter=tap", *targets],
                        cwd=repo, timeout=15, capture_output=True, text=True,
                    )
                    self.assertEqual(run.returncode, int(failed > 0), run.stderr)
                    self.assertIn(f"# fail {failed}", run.stdout.splitlines(), run.stdout)
                    self.assertIn(f"# pass {total - failed}", run.stdout.splitlines())
