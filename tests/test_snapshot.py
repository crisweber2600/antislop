import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools import package


SCRIPT = Path(__file__).resolve().parents[1] / ".agents/skills/pstack-pr-review/scripts/snapshot.py"


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q", "--template=", "--object-format=sha1")
        self.git("config", "user.name", "Snapshot Test")
        self.git("config", "user.email", "snapshot@example.invalid")
        self.git("config", "core.autocrlf", "false")
        (self.repo / "old.txt").write_bytes(b"payload\n")
        (self.repo / "mode.txt").write_bytes(b"mode\n")
        self.git("add", ".")
        self.git("commit", "-qm", "shared")
        self.shared = self.git("rev-parse", "HEAD")
        self.git("switch", "-qc", "base")
        (self.repo / "base-only.txt").write_bytes(b"base\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        self.git("switch", "-qc", "review", self.shared)
        self.git("mv", "old.txt", "renamed é.txt")
        (self.repo / "binary.dat").write_bytes(b"\x00binary\x01")
        self.git("add", ".")
        self.git("update-index", "--chmod=+x", "mode.txt")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{self.shared},sub")
        self.git("commit", "-qm", "head")
        self.head = self.git("rev-parse", "HEAD")
        (self.repo / "renamed é.txt").write_bytes(b"dirty\n")
        (self.repo / "untracked.txt").write_bytes(b"untracked\n")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], env=self.env).decode().strip()

    def snapshot(self, *args):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "--repo", str(self.repo), *args],
            capture_output=True, env=self.env,
        )

    def test_inventory_is_relative_to_merge_base_and_ignores_dirty_tree(self):
        before = self.git("status", "--porcelain")
        result = self.snapshot(self.base, self.head)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual((data["base_tip"], data["head"], data["merge_base"]),
                         (self.base, self.head, self.shared))
        self.assertEqual(data["file_count"], 4)
        self.assertEqual(data["status_counts"], {"A": 2, "M": 1, "R": 1})
        changes = {change["new_path"]: change for change in data["changes"]}
        self.assertEqual(changes["renamed é.txt"]["old_path"], "old.txt")
        self.assertEqual(changes["renamed é.txt"]["similarity"], 100)
        self.assertTrue(changes["binary.dat"]["binary"])
        self.assertIsNone(changes["binary.dat"]["added_lines"])
        self.assertTrue(changes["sub"]["submodule"])
        self.assertEqual(changes["mode.txt"]["old_mode"], "100644")
        self.assertEqual(changes["mode.txt"]["new_mode"], "100755")
        self.assertEqual(self.git("status", "--porcelain"), before)

    def test_documented_inspection_preserves_index_after_reversion(self):
        flags = "--no-optional-locks --no-replace-objects -c diff.autoRefreshIndex=false"
        skills = list(SCRIPT.parents[2].glob("*/SKILL.md"))
        self.assertCountEqual(skills, [package.ROOT / folder / "SKILL.md" for folder in package.FOLDERS])
        for path in skills:
            self.assertIn(f"git {flags}", path.read_text(encoding="utf-8"))
        index = self.repo / ".git" / "index"
        original = index.read_bytes()
        restored = self.repo / "renamed é.txt"
        restored.write_bytes(b"payload\n")
        os.utime(restored, (1700000000, 1700000000))
        for args in (("diff", "--check"), ("diff", "HEAD"), ("diff", self.base), ("status", "--porcelain")):
            subprocess.check_output(["git", *flags.split(), *args], cwd=self.repo, env=self.env)
            self.assertEqual(index.read_bytes(), original)

    def test_patch_contains_rename_binary_mode_and_gitlink(self):
        self.git("config", "diff.external", "this-command-must-never-run")
        result = self.snapshot(self.base, self.head, "--patch")
        self.assertEqual(result.returncode, 0, result.stderr)
        for fragment in (b"rename from old.txt", b"rename to ", b"Binary files",
                         b"new mode 100755", b"Subproject commit"):
            self.assertIn(fragment, result.stdout)
        for fragment in (b"dirty", b"untracked", b"base-only"):
            self.assertNotIn(fragment, result.stdout)

    def test_rejects_missing_invalid_non_commit_and_unrelated_inputs(self):
        tree = self.git("rev-parse", "HEAD^{tree}")
        unrelated = self.git("commit-tree", tree, "-m", "unrelated")
        for args, message in [
            ((self.base,), b"required"),
            (("HEAD", self.head), b"full"),
            ((self.base, self.head[:12]), b"full"),
            ((self.base, "0" * 40), b"cannot read HEAD " + b"0" * 40),
            (("9" * 40, self.head, "--patch"), b"cannot read BASE_TIP " + b"9" * 40),
            ((self.base, tree), b"must identify a commit"),
            ((self.base, unrelated), b"merge base"),
        ]:
            with self.subTest(args=args):
                result = self.snapshot(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(result.stdout)
                self.assertIn(message, result.stderr)

    def test_rejects_multiple_merge_bases(self):
        tree = self.git("rev-parse", "HEAD^{tree}")
        left = self.git("commit-tree", tree, "-p", self.base, "-p", self.head, "-m", "left")
        right = self.git("commit-tree", tree, "-p", self.head, "-p", self.base, "-m", "right")
        result = self.snapshot(left, right)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"found 2", result.stderr)

    def test_identical_trees_at_different_commits_have_an_empty_inventory(self):
        tree = self.git("rev-parse", f"{self.base}^{{tree}}")
        empty = self.git("commit-tree", tree, "-p", self.base, "-m", "empty")
        self.assertNotEqual(self.base, empty)
        result = self.snapshot(self.base, empty)
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads(result.stdout)
        self.assertEqual(inventory["file_count"], 0)
        self.assertEqual(inventory["changes"], [])
        self.assertIn(b"INCONCLUSIVE", result.stderr)
        patch = self.snapshot(self.base, empty, "--patch")
        self.assertNotEqual(patch.returncode, 0)
        self.assertFalse(patch.stdout)
        self.assertIn(b"INCONCLUSIVE", patch.stderr)

    def test_missing_git_names_the_dependency(self):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), self.base, self.head],
            env={**os.environ, "PATH": str(self.repo)}, cwd=self.repo, capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(result.stdout)
        self.assertIn(b"Git", result.stderr)


if __name__ == "__main__":
    unittest.main()
