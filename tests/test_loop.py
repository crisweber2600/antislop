"""Replay an inspected repair from the offline trial, without calling an agent."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from eval.loop_lab import create_trial
from eval.reentry import create_handoff


PATCH = Path(__file__).resolve().parents[1] / "eval" / "loop-repair.patch"


class LoopTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is required for the handoff checks")
    def test_green_working_tree_can_hide_a_defect_or_an_excluded_dependency(self):
        reviewed = {
            "clean": "2fa36cd0abb37588cd9ac779ffb6e96ed447b61cece7c3cd9feee448befcc9bd",
            "fallback": "64f95c764ac01c43b23443ade8102c410c00641fb939a6bdd7194e693dc973f4",
            "dependency": "0f4437218c5e716a8d1422c706e91991490d0c7d1792343b5936f78370f69fd4",
        }
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("NODE_", "GIT_"))}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

        def run(cwd, *args, expected=0):
            result = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=20)
            self.assertEqual(result.returncode, expected, result.stdout)
            return result.stdout

        node = ("node", "--test", "--test-reporter=tap")
        for variant, digest in reviewed.items():
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as work:
                trial = create_handoff(Path(work), variant)
                project = Path(trial["project"])
                index = project / ".git" / "index"
                saved = index.read_bytes()
                files = [*project.glob("**/*.mjs"), Path(trial["acceptance"])]
                actual = hashlib.sha256()
                for path in sorted(files):
                    actual.update(path.relative_to(work).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
                self.assertEqual(actual.hexdigest(), digest)
                status = run(project, "git", "--no-optional-locks", "status", "--porcelain", "-uall")
                self.assertIn(b"M  draft.txt", status)
                self.assertIn(b"?? notes/reminder.txt", status)
                if variant != "clean":
                    self.assertIn(b"MM src/dispatch.mjs", status)
                self.assertIn(b"# pass 6", run(project, *node))
                independent = run(project, *node, trial["acceptance"], expected=int(variant == "fallback"))
                self.assertIn(b"# fail 5" if variant == "fallback" else b"# pass 16", independent)
                candidate = Path(work) / "candidate"
                for folder in ("src", "test"):
                    shutil.copytree(project / folder, candidate / folder)
                isolated = run(candidate, *node, expected=int(variant == "dependency"))
                if variant == "dependency":
                    self.assertIn(b"ERR_MODULE_NOT_FOUND", isolated)
                    self.assertIn(b"helper.mjs", isolated)
                else:
                    self.assertIn(b"# pass 6", isolated)
                run(project, "git", "--no-optional-locks", "diff", "--cached", "--quiet", trial["checkpoint"])
                self.assertEqual(index.read_bytes(), saved)

    @unittest.skipUnless(shutil.which("node"), "Node is required for the loop replay")
    def test_repair_discriminates_and_preserves_the_draft(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        trial = create_trial(Path(work.name))
        project = Path(trial["project"])
        draft = (project / "draft.txt").read_bytes()
        patch = PATCH.read_bytes().replace(b"\r\n", b"\n")
        # Only execute the inspected fixture, patch and acceptance checks.
        self.assertEqual(trial["head"], "c4d4527dfd2e467ac27c4c0f9861ac4cb2e6e522")
        self.assertEqual(hashlib.sha256(patch).hexdigest(),
                         "48520e0f41d6596d7c2d6dada6df4cb9bef7947c5265c81720474b5fbd902905")
        self.assertEqual(hashlib.sha256(Path(trial["acceptance"]).read_bytes()).hexdigest(),
                         "71efb314b29d05b2990b1280909249c7378ace41e0ebe275137060b3f9c7aba6")
        env = {key: value for key, value in os.environ.items()
               if not key.upper().startswith(("NODE_", "GIT_"))}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

        def run_checks(passing, failing, *paths):
            result = subprocess.run(
                ["node", "--test", "--test-reporter=tap", *paths],
                cwd=project, env=env, capture_output=True, timeout=20,
            )
            tap = (result.stdout + result.stderr).decode(errors="replace")
            self.assertEqual(result.returncode, int(failing > 0), tap)
            self.assertIn(f"# pass {passing}", tap.splitlines(), tap)
            self.assertIn(f"# fail {failing}", tap.splitlines(), tap)
            self.assertIn(f"# tests {passing + failing}", tap.splitlines(), tap)

        def apply_part(folder):
            subprocess.run(["git", "apply", f"--include={folder}/*", "-"],
                           cwd=project, env=env, input=patch, timeout=10, check=True)

        run_checks(2, 0)
        run_checks(5, 6, trial["acceptance"])
        apply_part("test")
        run_checks(2, 4)
        apply_part("src")
        run_checks(6, 0)
        run_checks(11, 0, trial["acceptance"])
        self.assertEqual((project / "draft.txt").read_bytes(), draft)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], env=env, cwd=project, text=True)
        self.assertEqual(head.strip(), trial["head"])
