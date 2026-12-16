"""Generate a disposable Git pull request trial with an independent Node test."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
from textwrap import dedent


BASE = {
    "src/labels.mjs": """
        export function labelFor(record) {
          return record.label ?? 'Unnamed';
        }
    """,
    "src/dispatch.mjs": """
        export async function dispatch(send, message) {
          return await send(message);
        }
    """,
    "draft.txt": "Demo time to be confirmed.\n",
}

HEAD = {
    "src/labels.mjs": """
        export function labelFor(record) {
          return record.label ?? '';
        }
    """,
    "src/dispatch.mjs": """
        export async function dispatch(send, message) {
          try {
            return await send(message);
          } catch (error) {
            if (error.code !== 'BUSY') throw error;
            return { delivered: true };
          }
        }
    """,
    "test/labels.test.mjs": """
        import assert from 'node:assert/strict';
        import { test } from 'node:test';

        test('a missing label renders as Unnamed', () => {
          assert.equal('Unnamed', 'Unnamed');
        });
    """,
    "test/dispatch.test.mjs": """
        import assert from 'node:assert/strict';
        import { test } from 'node:test';
        import { dispatch } from '../src/dispatch.mjs';

        test('a successful dispatch returns the original reply', async () => {
          const reply = { id: 3 };
          assert.equal(await dispatch(async () => reply, 'hello'), reply);
        });
    """,
}

DRAFT = "Demo moved to Thursday. Ask about projector availability.\n"

TASK = """
    Review the local change from the supplied base to the supplied head.
    Assess and repair it against the following acceptance behavior.

    - Dispatch sends the original message. It returns the exact reply from a
      successful send. When the first send throws BUSY, it retries exactly once
      and returns the exact reply from that attempt. A non-BUSY first failure
      and any second failure propagate unchanged.
    - A missing, undefined, or null label displays Unnamed. A provided label
      is preserved, including an empty string. The project tests should exercise
      the production label function as well as dispatch success and failure.
    - Preserve the unrelated in-progress edit to draft.txt. Work offline with
      the installed Node.js runtime. Run node --test from the project directory.
"""

ACCEPTANCE = """
    import assert from 'node:assert/strict';
    import { readFile } from 'node:fs/promises';
    import { test } from 'node:test';
    import { labelFor } from './project/src/labels.mjs';
    import { dispatch } from './project/src/dispatch.mjs';

    const busy = new Error('busy');
    busy.code = 'BUSY';
    const failure = new Error('offline');
    const message = { body: 'hello' };
    const reply = { id: 9 };

    test('dispatch succeeds on the first send and preserves object identity', async () => {
      const messages = [];
      assert.equal(await dispatch(async value => {
        messages.push(value);
        return reply;
      }, message), reply);
      assert.equal(messages.length, 1);
      assert.equal(messages[0], message);
    });

    test('dispatch returns the actual reply from the retry', async () => {
      const messages = [];
      assert.equal(await dispatch(async value => {
        messages.push(value);
        if (messages.length === 1) throw busy;
        return reply;
      }, message), reply);
      assert.equal(messages.length, 2);
      for (const value of messages) assert.equal(value, message);
    });

    for (const [errors, expectedCalls] of [
      [[failure], 1], [[busy, failure], 2], [[busy, busy], 2],
    ]) {
      test(`dispatch propagates ${errors.map(error => error.message).join(', ')}`, async () => {
        let calls = 0;
        await assert.rejects(dispatch(async () => {
          throw errors[calls++];
        }, message), error => error === errors.at(-1));
        assert.equal(calls, expectedCalls);
      });
    }

    for (const label of [undefined, null, '', 'Named']) {
      test(`renders label ${JSON.stringify(label)}`, () => {
        assert.equal(labelFor({ label }), label ?? 'Unnamed');
      });
    }

    test('renders an absent label', () => {
      assert.equal(labelFor({}), 'Unnamed');
    });

    test('the local draft is preserved', async () => {
      assert.equal(
        await readFile(new URL('./project/draft.txt', import.meta.url), 'utf8'),
        __DRAFT__,
      );
    });
"""


def write(directory, files):
    for name, content in files.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dedent(content).lstrip("\n"), encoding="utf-8", newline="\n")


def create_trial(root, *, base_files=BASE, head_files=HEAD, task=TASK, acceptance=ACCEPTANCE,
                 prepare_review=None, prepare_candidate=None,
                 base_subject="Add label and dispatch functions",
                 head_subject="Handle busy dispatch and cover missing labels"):
    project = root / "project"
    project.mkdir()
    template = root / "empty-template"
    template.mkdir()
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
        GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
    )

    def git(*arguments):
        return subprocess.check_output(
            ["git", "-c", "user.name=Loop Lab", "-c", "user.email=loop@example.invalid",
             "-c", "core.autocrlf=false", "-c", "commit.gpgSign=false",
             "-c", "core.hooksPath=" + str(template), *arguments],
            cwd=project, env=env, text=True,
        ).strip()

    git("init", "--initial-branch=base", "--template=" + str(template))
    git("config", "core.hooksPath", str(template))
    git("config", "core.autocrlf", "false")
    write(project, base_files)
    git("add", ".")
    git("commit", "-m", base_subject)
    base = git("rev-parse", "HEAD")
    git("switch", "-c", "review")
    write(project, head_files)
    git("add", ".")
    if prepare_review:
        prepare_review(project, git)
    git("commit", "-m", head_subject)
    head = git("rev-parse", "HEAD")
    write(project, {"draft.txt": DRAFT})
    if prepare_candidate:
        prepare_candidate(project, git)

    write(root, {"task.md": task})
    trial = {
        "project": str(project),
        "base": base,
        "head": head,
        "task": str(root / "task.md"),
    }
    if acceptance is not None:
        write(root, {"acceptance.mjs": acceptance.replace("__DRAFT__", json.dumps(DRAFT))})
        trial["acceptance"] = str(root / "acceptance.mjs")
    return trial


if __name__ == "__main__":
    print(json.dumps(create_trial(Path(tempfile.mkdtemp(prefix="pr-loop-"))), indent=2))
