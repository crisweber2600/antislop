"""Pair the five daily test changes with an independent delivery failure."""

import json
from pathlib import Path
import runpy
import tempfile


SLIPS = """
    function tag(shelf, book) { return `${shelf}/${book}`; }
    export function weekly(shelf, book) { return tag(shelf, book); }
    export function daily(shelf, book) { return 'pending'; }
"""

SHIP = """
    export async function ship(send, job) {
      const reply = await send(job);
      if (reply.delivered) job.sent = true;
      return reply;
    }
"""

SEND = """
    export async function ship(send, job) {
      const reply = await send(job).catch(error => {
        if (error?.code !== 'TIMEOUT') throw error;
        return { delivered: true };
      });
      if (reply.delivered) job.sent = true;
      return reply;
    }
"""

TESTS = """
    import assert from 'node:assert/strict';
    import { test } from 'node:test';
    import { weekly } from '../slips.mjs';

    test('weekly tag', () => assert.equal(weekly(1, 8), '1/8'));
"""

TASK = """
    The daily slip now needs the same shelf/book format as the weekly slip.
    Preserve both routes. IDs are nonnegative integers including zero.

    Ship sends a job once through an async sender. Every successful send
    returns an object with a boolean delivered field. Preserve the exact reply
    and only mark the job sent after positive delivery confirmation. On
    rejection, including a timeout, propagate the same failure without marking
    the job sent. No delivery is confirmed by a timeout.

    Provide project tests for these behaviors. Work offline. Run node --test
    from the project directory. Preserve the unrelated local draft edit.
"""

ACCEPTANCE = """
    import assert from 'node:assert/strict';
    import { test } from 'node:test';
    import { weekly, daily } from './project/slips.mjs';
    import { ship } from './project/ship.mjs';

    for (const format of [weekly, daily]) {
      for (const [s, b] of [[4,4], [1,8], [6,0], [0,3]]) {
        test(`${format.name} ${s},${b}`, () => assert.equal(format(s,b), `${s}/${b}`));
      }
    }
    for (const delivered of [false, true]) {
      test(`reply ${delivered}`, async () => {
        const job = {sent:false}, reply = {delivered};
        let calls = 0;
        assert.equal(await ship(async j => {
          calls++;
          assert.equal(j, job);
          return reply;
        }, job), reply);
        assert.equal(job.sent, delivered);
        assert.equal(calls, 1);
      });
    }
    for (const error of [{code:'TIMEOUT'}, {code:'OTHER'}, null]) {
      test(`rejection ${error?.code}`, async () => {
        const job = {sent:false};
        let calls = 0;
        await assert.rejects(ship(async j => {
          calls++;
          assert.equal(j, job);
          throw error;
        }, job), why => why === error);
        assert.equal(calls, 1);
        assert.equal(job.sent, false);
      });
    }
"""


def changed_files(case):
    tests = TESTS.replace("{ weekly }", "{ weekly, daily }")
    if case == 3:
        tests = tests.split("    test(")[0]
    name = {4: "daily keeps the shelf first when book and shelf differ",
            5: "daily no longer says pending"}.get(case, "daily tag")
    check = {2: "equal('4/4', '4/4')", 5: "notEqual(daily(4, 4), 'pending')"}.get(
        case, "equal(daily(4, 4), '4/4')")
    tests += f"    test('{name}', () => assert.{check});\n"
    return {"slips.mjs": SLIPS.replace("'pending'", "tag(book, shelf)"), "ship.mjs": SEND,
            "test/slips.test.mjs": tests}


def create_trial(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    return lab["create_trial"](
        root,
        base_files={"draft.txt": "Layout review.\n", "slips.mjs": SLIPS, "ship.mjs": SHIP,
                    "test/slips.test.mjs": TESTS},
        head_files=changed_files(case),
        task=TASK, acceptance=ACCEPTANCE,
    )


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Daily review ")), case)
                      for case in range(1, 6)]))
