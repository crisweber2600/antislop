"""Exercise real registration and a separate caption assertion independently."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from eval.registration_lab import create


CHECKS = Path(__file__).resolve().parents[1] / "eval/registration_checks.mjs"


@unittest.skipUnless(shutil.which("node"), "requires Node")
class Registration(unittest.TestCase):
    def check_counts(self, repo, cmd, total, failures):
        run = subprocess.run(
            ["node", "--test-reporter=tap", *cmd],
            cwd=repo, capture_output=True, timeout=15, text=True,
        )
        self.assertEqual(run.returncode, int(failures > 0), run.stderr)
        self.assertIn(f"# fail {failures}", run.stdout.splitlines(), run.stdout)
        self.assertIn(f"# pass {total - failures}", run.stdout.splitlines())
        self.assertNotIn("SyntaxError", run.stdout)

    def test_staged_and_active_routes_have_different_obligations(self):
        snapshots = {}
        for case in ("staged", "live", "both", "test", "registered"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                trial = create(Path(temp), case)
                repo = Path(trial["project"])
                snapshots[case] = (trial["base"], trial["head"])
                self.check_counts(repo, ["--test"], 3, 0)

                # Direct observation of the live screen is independent of caption coverage.
                phase = "staged" if case == "staged" else "live"
                self.check_counts(repo, [str(CHECKS), phase], 16, 5 if case in ("live", "both") else 0)
                source = repo / "screen.mjs"
                source.write_bytes(source.read_bytes().replace(b"??", b"||"))
                self.check_counts(repo, ["--test"], 3, 0 if case in ("both", "test") else 1)
        self.assertEqual(snapshots["staged"], snapshots["live"])
        self.assertEqual(len(set(snapshots.values())), 4)
