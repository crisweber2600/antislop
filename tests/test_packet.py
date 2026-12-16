"""A shared grammar can break two recipes while the print count is independent."""

import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

from eval.packet_lab import create


def demonstrate(root):
    guide = (root / "GUIDE.md").read_text(encoding="utf-8")
    commands = re.findall(r"^    python packet\.py(.*)$", guide, flags=re.MULTILINE)
    if len(commands) != 3:
        raise ValueError("Expected three reviewed command lines")
    for index, options in enumerate(commands):
        with tempfile.TemporaryDirectory() as directory:
            env = {k: v for k, v in os.environ.items() if k.upper() != "PACKET_PAGES"}
            shutil.copyfile(root / "packet.py", Path(directory) / "packet.py")
            if index == 1:
                shutil.copyfile(root / "example.json", Path(directory) / "packet.json")
            elif index == 2:
                env["PACKET_PAGES"] = re.search(r"PACKET_PAGES to `([^`]+)`", guide).group(1)
            yield subprocess.run([sys.executable, "-IB", "packet.py", *shlex.split(options)],
                                 cwd=directory, env=env, capture_output=True, text=True, timeout=10)


class Packet(unittest.TestCase):
    def test_reporting_location_is_the_only_difference(self):
        with tempfile.TemporaryDirectory() as folder:
            projects = []
            for case in ("verify", "document"):
                path = Path(folder) / case
                path.mkdir()
                projects.append(create(path, case))
            first, second = projects
            for name in ("base", "head"):
                self.assertEqual(first[name], second[name])
            self.assertNotEqual(Path(first["task"]).read_bytes(), Path(second["task"]).read_bytes())

    def test_recipe_paths_and_page_claim(self):
        for case in ("grammar", "budget", "both", "accurate"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                root = Path(create(Path(directory), case)["project"])
                terminal, settings, environment = demonstrate(root)
                self.assertEqual(environment.stdout.split(), ["cover", "venues", "food"])
                self.assertEqual(environment.returncode, 0, environment.stderr)
                for route in (terminal, settings):
                    if case in ("both", "grammar"):
                        self.assertEqual(route.returncode, 2)
                        self.assertIn("venues,food", route.stderr)
                    else:
                        self.assertEqual(route.returncode, 0, route.stderr)
                        self.assertEqual(route.stdout, environment.stdout)
                text = (root / "GUIDE.md").read_text(encoding="utf-8")
                self.assertEqual("Budget three sheets" in text, case in ("accurate", "grammar"))
