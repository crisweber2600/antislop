"""Compile the standalone PStack PR loop from its canonical skill sources."""

import argparse
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents" / "skills"
TEMPLATE = ROOT / "tools" / "loop.md"
OUTPUT = SKILLS / "pstack-pr-loop" / "SKILL.md"
PRINCIPLES = [
    f"{group}{number:02}"
    for group, count in [("C", 10), ("A", 6), ("V", 5), ("D", 2), ("M", 1)]
    for number in range(1, count + 1)
]
FAMILIES = [f"S{number}" for number in range(1, 8)]
PLACEHOLDER = re.compile(r"\{\{([^{}\n]*)\}\}")


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc


def skill(name: str) -> str:
    return read(SKILLS / f"pstack-{name}" / "SKILL.md")


def section(source: str, heading: str) -> str:
    matches = list(re.finditer(rf"^{re.escape(heading)}$", source, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one source heading {heading}")
    body = source[matches[0].end():]
    next_heading = re.search(r"^#{1,6} ", body, re.MULTILINE)
    return (body[:next_heading.start()] if next_heading else body).strip("\n")


def table(source: str, heading: str, headers: list[str], ids: list[str]) -> str:
    body = section(source, heading)
    matches = re.findall(r"(?:^\|[^\n]*\n?)+", body, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one table under {heading}")
    rows = matches[0].splitlines()
    cells = [[cell.strip() for cell in row.split("|")[1:-1]] for row in rows]
    if (
        len(rows) != len(ids) + 2
        or any(not row.endswith("|") for row in rows)
        or any(len(row) != len(headers) or not all(row) for row in cells)
        or cells[0] != headers
        or any(not re.fullmatch(r":?-{3,}:?", cell) for cell in cells[1])
        or [row[0].split(" · ", 1)[0] for row in cells[2:]] != ids
    ):
        raise ValueError(f"Unexpected table structure under {heading}")
    return "\n".join(rows)


def verification(source: str) -> str:
    step_blocks = [
        block for block in section(source, "# Recheck a repair").split("\n\n")
        if re.search(r"^\d+\. ", block, re.MULTILINE)
    ]
    outcome_blocks = [
        block for block in section(source, "## Return evidence per finding").split("\n\n")
        if re.search(r"^- ", block, re.MULTILINE)
    ]
    if len(step_blocks) != 1 or not all(
        line.startswith(f"{number}. ") and len(line) > 3
        for number, line in enumerate(step_blocks[0].splitlines(), 1)
    ) or len(step_blocks[0].splitlines()) != 5:
        raise ValueError("Expected verification steps 1 through 5")
    names = ["VERIFIED", "OPEN", "UNVERIFIED", "SUPERSEDED"]
    if len(outcome_blocks) != 1 or not re.fullmatch(
        "\n".join(rf"- \*\*{name}\*\* .+" for name in names), outcome_blocks[0]
    ):
        raise ValueError("Unexpected verification outcomes")
    return step_blocks[0] + "\n\n" + outcome_blocks[0]


def procedure(source: str, heading: str, count: int) -> str:
    body = section(source, heading)
    steps = body.splitlines()
    if len(steps) != count or any(
        not re.fullmatch(rf"{number}\. \S.*", step)
        for number, step in enumerate(steps, 1)
    ):
        raise ValueError(f"Expected steps 1 through {count} under {heading}")
    return body


def render() -> str:
    """Return the generated entry with LF line endings."""
    template = read(TEMPLATE)
    review = skill("pr-review")
    slop = skill("slop")
    scoring = section(review, "## Decide")
    if len(scoring.splitlines()) != 4 or any(
        not line.startswith("- ") for line in scoring.splitlines()
    ):
        raise ValueError("Expected four scoring bullets under ## Decide")
    slop_decision = section(slop, "## Decide independently")
    paragraphs = slop_decision.split("\n\n")
    if len(paragraphs) != 3 or re.findall(
        r"^- \*\*([A-Z]+)\*\*", paragraphs[1], re.MULTILINE
    ) != ["YES", "NO", "INCONCLUSIVE"]:
        raise ValueError("Unexpected structure under ## Decide independently")
    regression = skill("regression")
    blocks = {
        "blast_radius": procedure(regression, "## Blast radius", 4),
        "execution": procedure(regression, "## Run the affected behavior", 4),
        "regression": procedure(regression, "## Regression proof", 5),
        "fix_regression": procedure(skill("fix-regression"), "## Repair a reproduced regression", 3),
        "engineering": table(review, "## Weigh every principle",
                             ["ID", "PStack principle", "Weight", "When it applies and what to check"],
                             PRINCIPLES),
        "scoring": scoring,
        "slop": table(slop, "## Test possible findings",
                      ["Family", "Evidence worth checking", "What could justify it"], FAMILIES),
        "slop_decision": slop_decision,
        "fix_pr": table(skill("fix-pr"), "## Make the smallest complete correction",
                        ["ID", "Correction", "Evidence to obtain"], PRINCIPLES),
        "fix_slop": table(skill("fix-slop"), "## Apply the corresponding correction",
                          ["ID", "Make this change where supported", "Check both the defect and a legitimate case"],
                          FAMILIES),
        "verify": verification(skill("verify-fix")),
    }
    placeholders = PLACEHOLDER.findall(template)
    if sorted(placeholders) != sorted(blocks):
        raise ValueError("Expected each loop template placeholder exactly once")
    for name, block in blocks.items():
        marker = "{{" + name + "}}"
        if marker not in template.splitlines():
            raise ValueError(f"Expected {marker} on its own line")
        template = template.replace(marker, block)
    return template.rstrip("\n") + "\n"


def check() -> None:
    """Raise ValueError if the template or generated entry is out of date."""
    expected = render()
    if read(OUTPUT) != expected:
        raise ValueError(f"{OUTPUT} differs from the compiled entry. Run python tools/compile_loop.py --write.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the standalone entry")
    args = parser.parse_args()
    try:
        if args.write:
            compiled = render()
            OUTPUT.parent.mkdir(parents=True, exist_ok=True)
            OUTPUT.write_text(compiled, encoding="utf-8", newline="\n")
        else:
            check()
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
