"""Build and smoke test a portable Devin package. Run from a trusted source tree."""

import hashlib
import io
import json
import re
import runpy
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "dist" / "pstack-devin.zip"
LOOP_DEST = DEST.with_name("pstack-pr-loop.zip")
REGRESSION_DEST = DEST.with_name("pstack-regression.zip")
SKILLS = ".agents/skills/"
MAIN = SKILLS + "pstack-pr-review/"
SLOP = SKILLS + "pstack-slop/"
FIX_PR = SKILLS + "pstack-fix-pr/"
FIX_SLOP = SKILLS + "pstack-fix-slop/"
VERIFY = SKILLS + "pstack-verify-fix/"
LOOP = SKILLS + "pstack-pr-loop/"
REGRESSION = SKILLS + "pstack-regression/"
FIX_REGRESSION = SKILLS + "pstack-fix-regression/"
FOLDERS = (MAIN, SLOP, FIX_PR, FIX_SLOP, VERIFY, REGRESSION, FIX_REGRESSION, LOOP)
EXAMPLE = "examples/flask-5650.json"
CODE_EXAMPLE = "examples/click-3021.json"
FILES = [
    "README.md", "RESEARCH.md", "REGRESSION.md", EXAMPLE, CODE_EXAMPLE,
    *(folder + name for folder in FOLDERS for name in ("LICENSE", "SKILL.md")),
    MAIN + "scripts/grade.py", MAIN + "scripts/snapshot.py",
    LOOP + "LICENSE-cursor-team-kit",
]
LOOP_FILES = ["START-HERE.md", *(name for name in FILES if name.startswith(LOOP))]
REGRESSION_FILES = ["REGRESSION.md", *(name for name in FILES if name.startswith((REGRESSION, FIX_REGRESSION)))]


def build(files=FILES):
    runpy.run_path(str(ROOT / "tools" / "compile_loop.py"))["check"]()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name in files:
            source = ROOT / name
            if source.resolve() != source or not source.is_file():
                raise ValueError(f"expected regular package file {name}")
            item = zipfile.ZipInfo(name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    return output.getvalue()


def check_skills(base, files=FILES):
    guide = (base / files[0]).read_text(encoding="utf-8")
    bodies = {}
    for path in FOLDERS:
        if path + "SKILL.md" not in files:
            continue
        skill = base / path / "SKILL.md"
        name = skill.parent.name
        header = skill.read_text(encoding="utf-8").split("---\n", 2)
        if len(header) != 3 or header[0] or f"name: {name}\n" not in header[1]:
            raise ValueError(f"invalid skill name or header for {path}")
        if f"@skills:{name} " not in guide:
            raise ValueError(f"missing invocation for {name}")
        triggers = [line for line in header[1].splitlines() if line.lstrip().startswith("triggers:")]
        if path in (FIX_PR, FIX_SLOP, REGRESSION, FIX_REGRESSION, LOOP) and triggers != ['triggers: ["user"]']:
            raise ValueError(f"missing explicit invocation for {name}")
        bodies[path] = header[2]
    if not bodies:
        raise ValueError("missing skills in package")
    if REGRESSION in bodies or FIX_REGRESSION in bodies:
        for path in (REGRESSION, FIX_REGRESSION):
            if path not in bodies or path + "LICENSE" not in files:
                raise ValueError("incomplete regression skill pair")
    if files != FILES:
        return
    for review, repair, count in ((MAIN, FIX_PR, 24), (SLOP, FIX_SLOP, 7)):
        def ids(path):
            return re.findall(r"^\| ([A-Z]\d+) ", bodies[path], re.M)
        if len(set(ids(review))) != count or len(ids(review)) != count or ids(review) != ids(repair):
            raise ValueError(f"missing, duplicate or unmatched repair routes in {repair}")


def smoke_test(payload, files=FILES):
    with tempfile.TemporaryDirectory(prefix="Devin kit ") as folder:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            if archive.namelist() != files or archive.testzip() is not None:
                raise ValueError("unexpected archive contents")
            archive.extractall(folder)
        base = Path(folder)
        for name in files:
            if (base / name).read_bytes() != (ROOT / name).read_bytes():
                raise ValueError(f"mismatched file {name}")
        check_skills(base, files)
        if files != FILES:
            return
        grade = [sys.executable, "-I", MAIN + "scripts/grade.py"]
        report = json.loads(subprocess.check_output([*grade, EXAMPLE], cwd=folder))
        expected = sum(row["weight"] for row in report["ledger"] if row["id"] in {"C01", "C06", "C08", "V01", "V02"})
        if report["verdict"] != "MEETS" or len(report["ledger"]) != 24 or report["score"]["applicable"] != expected:
            raise ValueError("unexpected sample grade")
        if report["counts"] != {"applicable": 5, "by_status": {
                "pass": 5, "partial": 0, "fail": 0, "unknown": 0, "na": 19}}:
            raise ValueError("unexpected principle counts")
        stale = json.loads((base / EXAMPLE).read_text(encoding="utf-8"))
        stale["revision"] = "stale"
        unverified = json.loads(subprocess.check_output(
            [*grade, "-"], cwd=folder, input=json.dumps(stale).encode("utf-8")))
        if (unverified["verdict"] != "INCONCLUSIVE" or unverified["score"] is not None
                or unverified["counts"] is not None):
            raise ValueError("stale evidence must withhold scores and counts")
        case = json.loads(subprocess.check_output([*grade, CODE_EXAMPLE], cwd=folder))
        if case["verdict"] != "CHANGES REQUIRED" or case["meets_all_applicable"] != "no":
            raise ValueError("unexpected code sample grade")
        blank = json.loads(subprocess.check_output([*grade, "--template"], cwd=folder))
        if len(blank["principles"]) != 24:
            raise ValueError("unexpected template")
        subprocess.run([sys.executable, "-I", MAIN + "scripts/snapshot.py", "--help"],
                       cwd=folder, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    packages = ((DEST, FILES), (LOOP_DEST, LOOP_FILES), (REGRESSION_DEST, REGRESSION_FILES))
    releases = [(dest, files, build(files)) for dest, files in packages]
    for dest, files, payload in releases:
        smoke_test(payload, files)
    DEST.parent.mkdir(exist_ok=True)
    for dest, files, payload in releases:
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as staged:
            staged.write(payload)
        Path(staged.name).replace(dest)
        print(f"{dest.name} | {len(files)} files | SHA256 {hashlib.sha256(payload).hexdigest()}")
