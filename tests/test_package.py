import io
import re
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from tools import compile_loop, package


class DistributionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in package.FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(package.ROOT / name, target)

    def test_all_six_skills_discoverable_with_relative_links(self):
        package.check_skills(self.root)
        installed = {p.parent.name for p in self.root.glob(".agents/skills/*/SKILL.md")}
        self.assertEqual(installed, {"pstack-pr-review", "pstack-slop", "pstack-fix-pr",
                                     "pstack-fix-slop", "pstack-verify-fix", "pstack-pr-loop"})
        for page in self.root.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
                if "://" not in link:
                    self.assertTrue((page.parent / link).is_file(), f"unresolved link in {page}: {link}")

    def test_missing_or_duplicate_repair_cannot_ship(self):
        for skill, original, duplicate in ((package.FIX_PR, "A05", "A04"), (package.FIX_SLOP, "S7", "S6")):
            path = self.root / skill / "SKILL.md"
            source = path.read_text(encoding="utf-8")
            for replacement in ("", duplicate):
                with self.subTest(skill=skill, replacement=replacement):
                    path.write_text(source.replace(f"| {original} |", f"| {replacement} |"), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "repair routes"):
                        package.check_skills(self.root)
            path.write_text(source, encoding="utf-8")

    def test_automatic_repair_cannot_ship(self):
        for skill in (package.FIX_PR, package.FIX_SLOP, package.LOOP):
            path = self.root / skill / "SKILL.md"
            source = path.read_text(encoding="utf-8")
            path.write_text(source.replace('["user"]', '["user", "model"]'), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "explicit invocation"):
                package.check_skills(self.root)
            path.write_text(source, encoding="utf-8")

    def test_standalone_contains_canonical_judgments_and_repairs(self):
        payload = package.build(package.LOOP_FILES)
        package.smoke_test(payload, package.LOOP_FILES)
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            self.assertCountEqual(archive.namelist(), ["START-HERE.md", *(
                package.LOOP + file for file in ("LICENSE", "LICENSE-cursor-team-kit", "SKILL.md")
            )])
            guide = archive.read("START-HERE.md").decode("utf-8")
            self.assertIn(package.LOOP + "SKILL.md", guide)
            self.assertIn("@skills:pstack-pr-loop https://", guide)
            source = archive.read(package.LOOP + "SKILL.md").decode("utf-8").replace("\r\n", "\n")
            self.assertEqual(source, compile_loop.render())
            self.assertNotIn("{{", source)
            for path, expected in ((package.MAIN, 24), (package.SLOP, 7),
                                   (package.FIX_PR, 24), (package.FIX_SLOP, 7)):
                skill = (self.root / path / "SKILL.md").read_text(encoding="utf-8")
                rows = re.findall(r"^\| [A-Z]\d+ .+$", skill, re.M)
                self.assertEqual(len(rows), expected)
                for row in rows:
                    self.assertEqual(source.count(row), 1)
            for outcome in ("VERIFIED", "OPEN", "UNVERIFIED", "SUPERSEDED"):
                self.assertIn(f"- **{outcome}**", source)
            for name, upstream in (("LICENSE", package.MAIN), ("LICENSE-cursor-team-kit", package.SLOP)):
                self.assertEqual(archive.read(package.LOOP + name), (self.root / upstream / "LICENSE").read_bytes())

    def test_reject_stale_loop_and_omitted_procedure(self):
        with patch.object(compile_loop, "OUTPUT", self.root / package.LOOP / "SKILL.md"):
            compile_loop.check()
            compile_loop.OUTPUT.write_text("outdated", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs"):
                compile_loop.check()
        template = self.root / "loop.md"
        template.write_text(compile_loop.read(compile_loop.TEMPLATE).replace("{{verify}}", ""), encoding="utf-8")
        with patch.object(compile_loop, "TEMPLATE", template):
            with self.assertRaisesRegex(ValueError, "placeholder"):
                compile_loop.render()
