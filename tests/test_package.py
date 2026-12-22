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

    def test_all_eight_skills_discoverable_with_relative_links(self):
        package.check_skills(self.root)
        installed = {p.parent.name for p in self.root.glob(".agents/skills/*/SKILL.md")}
        self.assertEqual(installed, {"pstack-pr-review", "pstack-slop", "pstack-fix-pr",
                                     "pstack-fix-slop", "pstack-verify-fix", "pstack-pr-loop",
                                     "pstack-regression", "pstack-fix-regression"})
        for page in self.root.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
                if "://" not in link:
                    self.assertTrue((page.parent / link).is_file(), f"unresolved link in {page}: {link}")

    def test_mermaid_workflows_ship_in_each_distribution(self):
        for files, pages in (
            (package.FILES, ("README.md", *(folder + "SKILL.md" for folder in package.FOLDERS))),
            (package.LOOP_FILES, (package.LOOP + "SKILL.md",)),
            (package.REGRESSION_FILES, (package.REGRESSION + "SKILL.md",
                                        package.FIX_REGRESSION + "SKILL.md")),
        ):
            with zipfile.ZipFile(io.BytesIO(package.build(files))) as archive:
                for page in pages:
                    with self.subTest(guide=files[0], page=page):
                        contents = archive.read(page)
                        self.assertEqual(contents, (self.root / page).read_bytes())
                        source = contents.decode("utf-8").replace("\r\n", "\n")
                        workflow = re.search(r"^```mermaid\n(.*?)^```$", source, re.M | re.S)
                        self.assertIsNotNone(workflow, "missing Mermaid workflow")
                        chart = workflow.group(1)
                        self.assertRegex(chart, r"(?m)^flowchart \w+")
                        for field in ("accTitle", "accDescr"):
                            self.assertRegex(chart, rf"(?m)^[ \t]*{field}:[ \t]*\S")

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
        for skill in (package.FIX_PR, package.FIX_SLOP, package.REGRESSION, package.FIX_REGRESSION, package.LOOP):
            path = self.root / skill / "SKILL.md"
            source = path.read_text(encoding="utf-8")
            path.write_text(source.replace('["user"]', '["user", "model"]'), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "explicit invocation"):
                package.check_skills(self.root)
            path.write_text(source, encoding="utf-8")

    def test_regression_pair_installs_and_shares_discovery_and_proof_with_loop(self):
        payload = package.build(package.REGRESSION_FILES)
        package.smoke_test(payload, package.REGRESSION_FILES)
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            self.assertCountEqual(archive.namelist(), [
                "REGRESSION.md", package.REGRESSION + "SKILL.md", package.REGRESSION + "LICENSE",
                package.FIX_REGRESSION + "SKILL.md", package.FIX_REGRESSION + "LICENSE",
            ])
            with zipfile.ZipFile(io.BytesIO(package.build())) as full:
                for name in archive.namelist():
                    self.assertEqual(archive.read(name), full.read(name))
            skill = archive.read(package.REGRESSION + "SKILL.md").decode("utf-8")
            discovery = compile_loop.section(skill, "## Blast radius")
            execution = compile_loop.section(skill, "## Run the affected behavior")
            proof = compile_loop.section(skill, "## Regression proof")
            with zipfile.ZipFile(io.BytesIO(package.build(package.LOOP_FILES))) as standalone:
                loop = standalone.read(package.LOOP + "SKILL.md").decode("utf-8")
            repair = archive.read(package.FIX_REGRESSION + "SKILL.md").decode("utf-8")
            correction = compile_loop.section(repair, "## Repair a reproduced regression")
            for entry in (skill, loop):
                for phase in (discovery, execution, proof):
                    self.assertEqual(entry.count(phase), 1)
                self.assertLess(entry.index(discovery), entry.index(execution))
                self.assertLess(entry.index(execution), entry.index(proof))
            self.assertEqual(loop.count(correction), 1)
            self.assertLess(loop.index(proof), loop.index(correction))
            self.assertNotIn(correction, skill)
            self.assertNotIn("--add-tests", loop)

    def test_incomplete_regression_pair_cannot_ship(self):
        for skill in (package.REGRESSION, package.FIX_REGRESSION):
            for name in ("SKILL.md", "LICENSE"):
                with self.subTest(skill=skill, name=name):
                    files = [file for file in package.REGRESSION_FILES if file != skill + name]
                    with self.assertRaisesRegex(ValueError, "incomplete regression skill pair"):
                        package.check_skills(self.root, files)

    def test_incomplete_discovery_cannot_ship_as_regression_proof(self):
        regression = compile_loop.skill("regression")
        discovery = compile_loop.section(regression, "## Blast radius")
        for step in discovery.splitlines():
            with self.subTest(step=step[:2]):
                self.root.joinpath(package.REGRESSION, "SKILL.md").write_text(
                    regression.replace(step + "\n", "", 1), encoding="utf-8"
                )
                with patch.object(compile_loop, "SKILLS", self.root / ".agents" / "skills"):
                    with self.assertRaisesRegex(ValueError, "Blast radius"):
                        compile_loop.render()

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
