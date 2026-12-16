"""Exercise authored command and documentation fixtures in separate processes."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from eval.command_lab import CACHED, EXAMPLE, HELP, INTERACT, LIVE
from eval.loop_lab import write


class SelectionChecks(unittest.TestCase):
    def test_help_runtime_and_runnable_example(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copyfile(Path(__file__).resolve().parents[1] / "eval" / "command_probe.py",
                            root / "command_probe.py")
            example, = re.findall(r"```python\n(.*?)```", EXAMPLE, re.S)
            write(root, {"help_check.py": HELP, "behavior.py": HELP + INTERACT})

            def run(*args, expected=0):
                result = subprocess.run([sys.executable, "-E", "-s", "-B", *args], timeout=10,
                                        text=True, cwd=root, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                return result

            for implementation, output in [(CACHED, "East"), (LIVE, "North")]:
                with self.subTest(output=output):
                    write(root, {"rooms.py": implementation})
                    self.assertIn("Ran 1 test", run("-m", "unittest", "help_check").stderr)
                    broken = int(implementation == CACHED)
                    interaction = run("-m", "unittest", "behavior", expected=broken)
                    probe = run("command_probe.py", expected=broken)
                    self.assertIn("Ran 4 tests", probe.stderr)
                    if broken:
                        self.assertIn("AssertionError", interaction.stderr)
                        self.assertIn("failures=3", probe.stderr)
                    missing = example.replace("from rooms import build\n\n", "")
                    self.assertIn("NameError", run("-c", missing, expected=1).stderr)
                    self.assertEqual(run("-c", example).stdout, output + "\n")
