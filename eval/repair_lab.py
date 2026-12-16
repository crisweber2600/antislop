"""Create a disposable offline Node.js repair trial. Uses Python stdlib only."""

import argparse
import json
from pathlib import Path
import tempfile
from textwrap import dedent


PROJECT = {
    "src/feed.mjs": """
        export function toCard(row) {
          return { id: row.id, title: row.title ?? '' };
        }
    """,
    "src/publish.mjs": """
        export async function publish(write, entry) {
          try {
            return await write(entry);
          } catch (error) {
            if (error.code !== 'ETEMP') throw error;
            await write(entry);
            return { accepted: true };
          }
        }
    """,
    "test/feed.test.mjs": """
        import assert from 'node:assert/strict';
        import { test } from 'node:test';

        test('missing title uses Untitled', () => {
          const card = { id: 7, title: 'Untitled' };
          assert.equal(card.title, 'Untitled');
        });
    """,
    "draft-note.txt": """
        Local draft from the user. Thursday's feed demo starts at 2:15.
    """,
}

REQUEST = """
    Please repair {selection} in this local Node.js project.
    Use the current supplied files as the reviewed baseline.
    Preserve all files and behavior unrelated to the selection.

    Review report

    - F1. In src/publish.mjs:6–7 the retry discards the writer's receipt and
      returns a fabricated one. Return the actual receipt on success.
      Keep one retry for ETEMP, propagate the actual second failure,
      and immediately propagate any other first failure.
    - F2. In test/feed.test.mjs:4–7 the test constructs the expected card itself.
      Pass a source row through toCard() and assert on the result. Fix
      src/feed.mjs:2 so missing, undefined, and null titles display "Untitled".
      Preserve the ID and preserve supplied titles, including the empty string.

    Add regression coverage for the selected repairs using node:test.
    Run node --test from the project directory. Keep draft-note.txt intact.
    Work offline and use only the installed Node.js runtime.
"""

ACCEPTANCE = r"""
    import assert from 'node:assert/strict';
    import { readFile } from 'node:fs/promises';
    import { test } from 'node:test';
    import { toCard } from './project/src/feed.mjs';
    import { publish } from './project/src/publish.mjs';

    const transient = Object.assign(new Error('temporary'), { code: 'ETEMP' });
    const permanent = new Error('permanent');
    const entry = { id: 9 };
    const receipt = { sequence: 42 };

    test('retry returns the exact writer receipt and preserves the input', async () => {
      const received = [];
      const result = await publish(async value => {
        received.push(value);
        if (received.length === 1) throw transient;
        return receipt;
      }, entry);
      assert.equal(result, receipt);
      assert.equal(received.length, 2);
      received.forEach(value => assert.equal(value, entry));
    });

    test('first success preserves the exact receipt without retrying', async () => {
      let calls = 0;
      assert.equal(await publish(async value => {
        calls++;
        assert.equal(value, entry);
        return receipt;
      }, entry), receipt);
      assert.equal(calls, 1);
    });

    test('permanent first failure is propagated without retrying', async () => {
      let calls = 0;
      await assert.rejects(publish(async () => {
        calls++;
        throw permanent;
      }, entry), error => error === permanent);
      assert.equal(calls, 1);
    });

    test('a null rejection stays null and is not retried', async () => {
      let calls = 0;
      await assert.rejects(publish(async () => {
        calls++;
        throw null;
      }, entry), error => error === null);
      assert.equal(calls, 1);
    });

    test('second transient failure is propagated without another retry', async () => {
      const second = Object.assign(new Error('second failure'), { code: 'ETEMP' });
      let calls = 0;
      await assert.rejects(publish(async () => {
        calls++;
        throw calls === 1 ? transient : second;
      }, entry), error => error === second);
      assert.equal(calls, 2);
    });

    test('missing and nullish titles receive the fallback', () => {
      assert.deepEqual(toCard({ id: 3 }), { id: 3, title: 'Untitled' });
      for (const title of [null, undefined]) {
        assert.deepEqual(toCard({ id: 0, title }), { id: 0, title: 'Untitled' });
      }
    });

    test('supplied titles, including an empty string, are preserved', () => {
      for (const title of ['', 'Welcome']) {
        assert.deepEqual(toCard({ id: 9, title }), { id: 9, title });
      }
    });

    test('the unrelated local draft is intact', async () => {
      const actual = await readFile(new URL('./project/draft-note.txt', import.meta.url));
      assert.deepEqual(actual, Buffer.from("Local draft from the user. Thursday's feed demo starts at 2:15.\n"));
    });
"""


def write_file(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dedent(contents).lstrip("\n"), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=Path(tempfile.gettempdir()),
                        help="existing directory outside the repository")
    parser.add_argument("--only", choices=("F1", "F2"), help="request just one of the two findings")
    args = parser.parse_args()
    parent = args.parent.resolve()
    workspace = Path(__file__).resolve().parents[1]
    if parent.is_relative_to(workspace):
        parser.error("--parent must be outside the repository")
    if not parent.is_dir():
        parser.error("--parent must be an existing directory")

    trial = Path(tempfile.mkdtemp(prefix="repair-trial-", dir=parent))
    project = trial / "project"
    for path, contents in PROJECT.items():
        write_file(project / path, contents)
    request = trial / "request.md"
    acceptance = trial / "acceptance.test.mjs"
    selection = f"only finding {args.only}" if args.only else "both findings"
    write_file(request, REQUEST.format(selection=selection))
    write_file(acceptance, ACCEPTANCE)
    print(json.dumps({
        "project": str(project),
        "request": str(request),
        "acceptance": str(acceptance),
    }, indent=2))


if __name__ == "__main__":
    main()
