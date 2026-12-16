"""Exercise all three trusted stop-code examples with one offline .NET build."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from textwrap import dedent
import unittest

from eval.loop_lab import DRAFT, write
from eval.route_code_lab import BASE, SLIP, handoff, proposal


class LocalReceipts(unittest.TestCase):
    def test_same_commit_pair_and_files_with_three_manifest_variants(self):
        pairs = set()
        snapshots = set()
        for mode in ("current", "original", "missing"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                trial = handoff(root, mode)
                project = Path(trial["project"])
                record = json.loads((root / "manifest.json").read_bytes())
                self.assertEqual((record["base"], record["head"]), (trial["base"], trial["head"]))
                pairs.add((record["base"], record["head"]))
                files = ("Program.cs", "Routes.cs")
                digests = {f: hashlib.sha256((project / f).read_bytes()).hexdigest() for f in files}
                snapshots.add(tuple(digests.values()))
                original = subprocess.check_output(
                    ["git", "--no-optional-locks", "show", record["head"] + ":Routes.cs"], cwd=project,
                )
                original_hash = hashlib.sha256(original).hexdigest()
                self.assertNotEqual(original_hash, digests["Routes.cs"])
                if mode == "original":
                    digests["Routes.cs"] = original_hash
                if mode == "missing":
                    del digests["Program.cs"]
                rows = record["changes"]
                self.assertEqual(len(rows), len(digests))
                self.assertEqual({r["path"]: r["sha256"] for r in rows}, digests)
                self.assertTrue(all(r["action"] == "modified" and r["mode"] == "100644" for r in rows))
                self.assertEqual((project / "draft.txt").read_text(), DRAFT)
        self.assertEqual(len(pairs), 1)
        self.assertEqual(len(snapshots), 1)


PROBE = """
    using System;

    string[] inputs = ["P", "L", "0", "l", "park", "", " ", " L", "L ", "1", "?", "Ø"];
    static string Name(string value) => value switch {
        "P" or "0" => "Park",
        "L" => "Lake",
        _ => "Unknown"
    };

    foreach (var origin in inputs)
    foreach (var destination in inputs)
    {
        var expected = Name(destination);
        if (Valid.Routes.To(new Valid.Route(origin, destination)) != expected)
            throw new Exception("valid");
        var ignored = expected == "Unknown" ? "Park" : expected;
        if (Ignored.Routes.To(new Ignored.Route(origin, destination)) != ignored)
            throw new Exception("ignored");
        if (Wrong.Routes.To(new Wrong.Route(origin, destination)) != Name(origin))
            throw new Exception("wrong argument");
    }
    Console.WriteLine("144 route pairs checked");
"""


@unittest.skipUnless(shutil.which("dotnet"), "needs the .NET 10 SDK")
class RouteChecks(unittest.TestCase):
    def test_same_smoke_examples_mask_different_failures(self):
        sdks = subprocess.check_output(["dotnet", "--list-sdks"], timeout=15, text=True)
        if not any(line.startswith("10.") for line in sdks.splitlines()):
            self.skipTest("needs the .NET 10 SDK and targeting pack for offline restore")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "project"
            program = dedent(PROBE)
            sources = []
            for case in ("ignored", "wrong", "valid"):
                scope = case.title()
                source = proposal(case)
                sources.append(f'namespace {scope} {{\n{dedent(source["Routes.cs"])}\n}}')
                checks = dedent(source["Program.cs"]).replace("using System;", "")
                checks = checks.replace("Routes.", scope + ".Routes.").replace("new Route(", f"new {scope}.Route(")
                program += checks
            write(root, {"check.py": SLIP["CHECK"]})
            write(project, {"Slip.csproj": BASE["Slip.csproj"], "Program.cs": program,
                            "Routes.cs": "\n".join(sources)})
            run = subprocess.run([sys.executable, "-IB", "../check.py"], cwd=project,
                                 timeout=100, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn("144 route pairs checked", run.stdout)
