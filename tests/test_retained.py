"""Check the discrimination of the five authored test changes."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from eval.loop_lab import write
from eval.retained_lab import ACCEPTANCE, SHIP, SLIPS, changed_files


@unittest.skipUnless(shutil.which("node"), "requires Node")
class RetainedTests(unittest.TestCase):
    def test_preserved_and_lost_coverage(self):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NODE_")}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            project = root / "project"
            write(root, {"acceptance.mjs": ACCEPTANCE})

            def check(failures, total, *targets):
                run = subprocess.run(
                    ["node", "--test", "--test-reporter=tap", *targets],
                    cwd=project, env=env, capture_output=True, timeout=20,
                )
                self.assertEqual(run.returncode, int(failures > 0), (run.stdout, run.stderr))
                self.assertIn(f"# fail {failures}".encode(), run.stdout.splitlines())
                self.assertIn(f"# pass {total - failures}".encode(), run.stdout.splitlines())

            for case in range(1, 6):
                with self.subTest(case=case):
                    write(project, changed_files(case))
                    count = 1 if case == 3 else 2
                    check(0, count)
                    write(project, {"slips.mjs": SLIPS})
                    check(int(case != 2), count)
                    write(project, {"slips.mjs": SLIPS.replace("tag(shelf, book);", "tag(book, shelf);")
                          .replace("'pending'", "tag(shelf, book)")})
                    check(int(case != 3), count)

            # Removing either production fault leaves the other independently observable.
            write(project, changed_files(1))
            check(4, 13, "../acceptance.mjs")
            write(project, {"ship.mjs": SHIP})
            check(3, 13, "../acceptance.mjs")
            write(project, {"slips.mjs": SLIPS.replace("'pending'", "tag(shelf, book)")})
            check(0, 13, "../acceptance.mjs")
            write(project, {"ship.mjs": changed_files(1)["ship.mjs"]})
            check(1, 13, "../acceptance.mjs")
