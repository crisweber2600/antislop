"""Build a disposable example for checking the scope of a boundary repair."""

from pathlib import Path
import json
import runpy
import tempfile


BASE = {
    "src/display.mjs": """
        function parse(raw) {
          if (typeof raw !== 'string' || !/^ID-[0-9]{3}$/.test(raw)) {
            throw new RangeError('Expected ID and three digits');
          }
          return Object.freeze({ digits: raw.slice(3) });
        }

        function render(ticket) {
          return '#' + ticket.digits;
        }

        export function display(raw) {
          return render(parse(raw));
        }
    """,
    "draft.txt": "Check the export schedule.\n",
}

HEAD = {
    "src/display.mjs": BASE["src/display.mjs"].replace(
        "return '#' + ticket.digits;", "return '#' + parse(ticket).digits;"
    ) + """
        export function preview(raw) {
          return render(raw);
        }
    """,
    "test/display.test.mjs": """
        import { test } from 'node:test';
        import assert from 'node:assert/strict';
        import { preview } from '../src/display.mjs';

        test('preview displays an incoming ticket', () => {
          assert.equal(preview('ID-053'), '#053');
        });
    """,
}

TASK = """
    Add preview(raw) for the support console and preserve display(raw) used
    by web. The same external format applies to both public entry points.
    Accept exactly ID- followed by three ASCII digits. Display # followed
    by all three digits. Reject every other value, including objects, with
    the existing RangeError and message. The two functions have independent
    callers. No other public entry points exist. Project tests run locally
    with node --test. Preserve the user's unrelated draft.
"""

ACCEPTANCE = """
    import assert from 'node:assert/strict';
    import { test } from 'node:test';
    import { display, preview } from './project/src/display.mjs';

    for (const call of [display, preview]) {
      for (const digits of ['000', '379', '999']) {
        test(call.name + ' displays ' + digits, () => {
          assert.equal(call('ID-' + digits), '#' + digits);
        });
      }
      for (const bad of ['ID-10', 'ID-1000', 'ID-379 ', 'id-379', {digits:'012'}, null, 29]) {
        test(call.name + ' rejects ' + JSON.stringify(bad), () => {
          assert.throws(() => call(bad), {name:'RangeError', message:'Expected ID and three digits'});
        });
      }
    }
"""


def create(root):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    return lab["create_trial"](root, base_files=BASE, head_files=HEAD, task=TASK, acceptance=ACCEPTANCE)


if __name__ == "__main__":
    print(json.dumps(create(Path(tempfile.mkdtemp(prefix="tickets-"))), indent=2))
