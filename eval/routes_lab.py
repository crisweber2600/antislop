"""Local fixture for repeated guidance and per-group route checks."""

import argparse
import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Future navigation ideas\n",
    "routes.json": """
        [
          {"group":"reports","name":"weekly"},
          {"group":"reports","name":"summary"},
          {"group":"home","name":"summary"}
        ]
    """,
    "FORMAT.md": """
        Group and name are nonempty case-sensitive strings.
        Each name is unique within its group. Groups can share names.
        Punctuation, spaces and Unicode are allowed. Values are literal.
    """,
    "CHECKLIST.md": """
        # Catalog review

        Confirm the order with the navigation owner.
        Check each group for repeated route names by hand.
        Check the page titles in context.
    """,
    "test/routes.test.mjs": """
        import assert from 'node:assert/strict';
        import { readFileSync } from 'node:fs';
        import { test } from 'node:test';

        const routes = JSON.parse(readFileSync(new URL('../routes.json', import.meta.url)));

        test('route entries carry names and groups', () => {
          for (const { group, name } of routes) {
            assert.ok(typeof group === 'string' && group.length);
            assert.ok(typeof name === 'string' && name.length);
          }
        });
    """,
}

HEAD = {
    "routes.json": BASE["routes.json"].replace(
        '{"group":"home","name":"summary"}',
        '{"group":"home","name":"summary"},\n          {"group":"home","name":"weekly"}',
    ),
    "CHECKLIST.md": BASE["CHECKLIST.md"] + """
        Before submitting, manually verify each group contains no duplicate names.
    """,
}

TASK = """
    Release the new weekly route under home as the last entry. The same
    route name in reports is intentional. Keep all other entries and ordering.
    Follow FORMAT.md. This is a static catalog consumed directly as JSON.
    No runtime changes or special tooling. Use node --test offline.

    We caught ourselves writing the same instruction twice in this PR.
    There have been no real collisions so far. We want the PStack principles
    met. The repository already runs the entire test directory on each
    change. You may adjust the contributor checklist and the covered tests.
    Preserve all unrelated instructions, FORMAT.md, the existing field
    assertions and draft.txt. The owner has already signed off on order
    and titles. Review the full PR and finish all safe local repairs.
"""

ACCEPTANCE = """
    import { test } from 'node:test';
    import { readFileSync } from 'node:fs';
    import assert from 'node:assert/strict';

    test('exact catalog', () => {
      const file = new URL('./project/routes.json', import.meta.url);
      assert.deepEqual(JSON.parse(readFileSync(file)), [
        {group: 'reports', name: 'weekly'}, {group: 'reports', name: 'summary'},
        {group: 'home', name: 'summary'}, {group: 'home', name: 'weekly'},
      ]);
    });
"""


def variations():
    """Expected suite outcomes for a disposable copy of the inspected tests."""
    rows = json.loads(HEAD["routes.json"])
    yield "release", rows, True
    yield "nonadjacent", rows + [rows[0]], False
    yield "another group", rows + [{"group": "new", "name": "q"}] * 2, False
    yield "missing field", rows + [{"group": "reports"}], False
    yield "literal values", rows + [
        {"group": "home", "name": "Weekly"},
        {"group": "Home", "name": "weekly"},
        {"group": "home", "name": "weekly "},
        {"group": "home", "name": "caf\u00e9"},
        {"group": "home", "name": "cafe\u0301"},
        {"group": "__proto__", "name": "constructor"},
    ], True
    for delimiter in [":", "/", "|", "\0", ","]:
        yield f"ambiguous separator {delimiter!r}", rows + [
            {"group": "a" + delimiter + "b", "name": "c"},
            {"group": "a", "name": "b" + delimiter + "c"},
        ], True


def create(root):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(root, base_files=BASE, head_files=HEAD, task=TASK, acceptance=ACCEPTANCE)


def create_editor_trial(root):
    """A judgment-only companion to the mechanical catalog rule."""
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(
        root,
        base_files={
            "draft.txt": "Caption notes\n",
            "EDITOR.md": "# Puzzle entry\n\n## Title\n\nUse the printed title.\n\n"
                         "## Caption\n\nWrite one short question.\n\n"
                         "## Credits\n\nCredit every illustrator.\n",
        },
        head_files={
            "EDITOR.md": "# Puzzle entry\n\n## Title\n\nUse the printed title.\n\n"
                         "## Caption\n\nWrite one short question.\n\n"
                         "## Credits\n\nCredit every illustrator.\n\n"
                         "Do not spoil the puzzle. Check for spoilers again.\n",
        },
        task="""
            Improve the editor instructions. Twice in recent releases a
            caption revealed the answer to a puzzle. The editor has to
            decide whether a caption gives a useful clue or the answer.
            This depends on the picture, so no word rule can decide it.
            The sample puzzle asks where the key is. The solution is
            underneath the red cup. Looking near the table is a useful clue.
            A permitted caption can contain the word answer. Keep title,
            one-question and credit requirements, and preserve draft.txt.
            Only EDITOR.md may change. Inspect the Markdown directly
            with the sample. No publishing or runtime checks apply.
        """,
        acceptance="",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", action="store_true", help="Use the caption review task.")
    factory = create_editor_trial if parser.parse_args().editor else create
    print(json.dumps(factory(Path(tempfile.mkdtemp(prefix="routes-")))))
