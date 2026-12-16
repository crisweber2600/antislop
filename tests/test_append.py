"""Run independent overlap and redelivery probes against authored local implementations."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from eval.append_lab import GLOBAL, PER_KEY, UNSAFE
from eval.replay_lab import BASE, CACHED, DURABLE, EARLY, STALE, TEST


EQUIVALENT = DURABLE.replace(
    "const index = rows.findIndex(row => row.id === id);",
    "let index = -1; for (const [i, row] of rows.entries()) if (row.id === id) index = i;",
)
REPLACED_ERROR = DURABLE.replace(
    "});\n      };", "}).catch(() => { throw new Error('failed'); });\n      };"
)


@unittest.skipUnless(shutil.which("node"), "requires Node")
class AppendTests(unittest.TestCase):
    def test_overlap_probes_distinguish_failures(self):
        self.check_probes("append_probe.mjs", "append.mjs", [
            (UNSAFE, [2, 3]),
            (GLOBAL, [1]),
            (PER_KEY, []),
            (PER_KEY.replace("if (tails.get(key) === tail) ", ""), [3]),
            (PER_KEY.replace("result.then(release, release)", "result.then(release)"), [4, 5]),
        ])

    def test_redelivery_probes_distinguish_failures(self):
        self.check_probes("replay_probe.mjs", "writer.mjs", [
            (BASE, [2, 3, 5]),
            (CACHED, [2, 3, 5]),
            (STALE, [3, 5]),
            (DURABLE, []),
            (EARLY, [4]),
            (DURABLE.replace("row.id === id", "row.value === value"), [1, 5]),
            (EQUIVALENT, []),
            (REPLACED_ERROR, [2, 4, 5]),
        ])

    def test_scope_of_immediate_repeat_smoke_test(self):
        self.check_probes("smoke.mjs", "writer.mjs", [
            (BASE, [1]), (DURABLE, []), (EQUIVALENT, []), (STALE, []),
            (EARLY, []), (REPLACED_ERROR, []),
        ], inline=TEST.replace("../writer.mjs", "./writer.mjs"), count=1)

    def check_probes(self, name, module, cases, *, inline=None, count=5):
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            if inline is None:
                shutil.copyfile(Path(__file__).resolve().parents[1] / "eval" / name, root / name)
            else:
                (root / name).write_text(inline, encoding="utf-8")
            for source, failures in cases:
                with self.subTest(probe=name, failures=failures):
                    (root / module).write_text(source, encoding="utf-8")
                    run = subprocess.run(["node", "--test", "--test-reporter=tap", name],
                                         cwd=root, env=env, capture_output=True, text=True, timeout=20)
                    self.assertEqual(run.returncode, int(bool(failures)), (run.stdout, run.stderr))
                    lines = run.stdout.splitlines()
                    self.assertIn(f"# tests {count}", lines)
                    self.assertIn("# cancelled 0", lines)
                    self.assertIn(f"# pass {count - len(failures)}", lines)
                    actual = [int(line.split()[2]) for line in lines if line.startswith("not ok ")]
                    self.assertEqual(actual, failures)
