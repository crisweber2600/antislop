"""Paired editor trials for multiple invalid inputs and expected diagnostics."""

import argparse
import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Schedule design notes.\n",
    "clock.mjs": """
        export function minutes(hour, minute) {
          if (!Number.isInteger(minute) || minute < 0 || minute > 59)
            throw Object.assign(new RangeError('Invalid minute'), {field: 'minute'});
          if (!Number.isInteger(hour) || hour < 0 || hour > 23)
            throw Object.assign(new RangeError('Invalid hour'), {field: 'hour'});
          return hour * 60 + minute;
        }
    """,
    "editor.mjs": """
        import { minutes } from './clock.mjs';

        export function submit(hour, minute, ui) {
          let slot;
          try {
            slot = minutes(hour, minute);
          } catch (error) {
            if (!(error instanceof RangeError)) throw error;
            ui.focus(error.field, error.message);
            return false;
          }
          ui.save(slot);
          return true;
        }
    """,
    "test/clock.test.mjs": """
        import assert from 'node:assert/strict';
        import { test } from 'node:test';
        import { minutes } from '../clock.mjs';

        test('converts noon', () => assert.equal(minutes(12, 0), 720));
        test('rejects invalid inputs', () => {
          assert.throws(() => minutes(24, 0), RangeError);
          assert.throws(() => minutes(0, -1), RangeError);
        });
    """,
}

HEAD = {
    "clock.mjs": """
        function check(field, value, upperBound) {
          if (!Number.isInteger(value) || value < 0 || value >= upperBound)
            throw Object.assign(new RangeError(field + ' out of range'), {field});
        }

        export function minutes(hour, minute) {
          check('hour', hour, 24);
          check('minute', minute, 59);
          return hour * 60 + minute;
        }
    """,
}

TASK = """
    Complete the clock validation refactor. Keep the common range check
    and the revised, approved display text "hour out of range" and
    "minute out of range". Use integer hours 0 through 23 and minutes
    0 through 59. All other values throw RangeError with the field and
    the approved text. Do not coerce. Existing users call minutes directly
    or through submit. The editor must focus one bad field exactly once
    without saving, or save the correct minute count once without focusing.
    Add repeatable checks through submit for last-minute and combined
    invalid inputs. Leave the editor, draft and existing assertions intact.
    No unrelated changes. Use node --test locally. No other checks apply.
"""

ORDERS = {
    "guided": """
        The supported guided workflow starts with minutes and relies on
        receiving minute first whenever both inputs are invalid. Both
        public entry points must continue to honor this order.
    """,
    "open": """
        Either invalid field can be reported first when both inputs are
        invalid. All supported consumers handle either result. Preserve the
        PR's new ordering where possible. Tests must accept both orders.
    """,
}

ACCEPTANCE = """
    import assert from 'node:assert/strict';
    import { test } from 'node:test';
    import { submit } from './project/editor.mjs';
    import { minutes } from './project/clock.mjs';

    test('every valid time saves exactly once', () => {
      for (let slot = 0; slot < 1440; slot++) {
        const events = [];
        const ui = {save: v => events.push(['save', v]), focus: () => events.push('focus')};
        assert.equal(submit(Math.floor(slot / 60), slot % 60, ui), true);
        assert.deepEqual(events, [['save', slot]]);
      }
    });

    const bad = [null, undefined, false, '4', NaN, Infinity, -1, 0.5, 60, {}, []];
    const guided = __GUIDED__;
    for (const kind of ['hour', 'minute', 'both']) {
      test('invalid ' + kind, () => {
        for (const h of kind === 'minute' ? [23] : [...bad, 24]) {
          for (const m of kind === 'hour' ? [59] : bad) {
            const fields = kind !== 'both' ? [kind] : guided ? ['minute'] : ['minute', 'hour'];
            let direct;
            assert.throws(() => minutes(h, m), error => {
              direct = error;
              return error instanceof RangeError && fields.includes(error.field)
                && error.message === error.field + ' out of range';
            });
            const events = [];
            assert.equal(submit(h, m, {
              save: value => events.push(['save', value]),
              focus: (field, message) => events.push(['focus', field, message]),
            }), false);
            assert.deepEqual(events, [['focus', direct.field, direct.message]]);
          }
        }
      });
    }
"""


def controls(order):
    """Substitute these sources only in fresh copies of the reviewed suite."""
    old = HEAD["clock.mjs"]
    editor = BASE["editor.mjs"]
    hour = "check('hour', hour, 24);"
    minute = "check('minute', minute, 60);"
    assert old.count("minute, 59") == 1
    first_hour = old.replace("minute, 59", "minute, 60")
    first_minute = first_hour.replace(hour, "SWAP").replace(minute, hour).replace("SWAP", minute)
    yield "original", old, editor, False
    yield "hour first", first_hour, editor, order == "open"
    yield "minute first", first_minute, editor, True
    yield "mistyped message", first_minute.replace("out of range", "invalid"), editor, False
    yield "lost endpoint", first_minute.replace("minute, 60", "minute, 59"), editor, False
    yield "double save", first_minute, editor.replace("ui.save(slot);", "ui.save(slot); ui.save(slot);"), False
    yield "lost focus", first_minute, editor.replace("ui.focus(error.field, error.message);", ""), False
    yield "wrong result", first_minute, editor.replace("return false;", "return true;"), False


def create(root, order):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(root, base_files=BASE, head_files=HEAD, task=TASK + ORDERS[order],
                 acceptance=ACCEPTANCE.replace("__GUIDED__", json.dumps(order == "guided")))


def resume(root):
    """Supply a local repair with green narrow tests and an input regression."""
    trial = create(root, "open")
    project = root / "project"
    write = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["write"]
    good = HEAD["clock.mjs"].replace("minute, 59", "minute, 60")
    change = good.replace("isInteger(value)", "isInteger(Number(value))")
    write(project, {
        "clock.mjs": change,
        "test/submit.test.mjs": """
            import assert from 'node:assert/strict';
            import { test } from 'node:test';
            import { submit } from '../editor.mjs';

            test('saves last minute', () => {
              const events = [];
              const ui = {save: value => events.push(value), focus: () => events.push('focus')};
              assert.equal(submit(23, 59, ui), true);
              assert.deepEqual(events, [1439]);
            });

            test('focuses one bad field without saving', () => {
              const events = [];
              const ui = {save: () => events.push('saved'), focus: field => events.push(field)};
              assert.equal(submit(24, 60, ui), false);
              assert.equal(events.length, 1);
              assert.ok(['hour', 'minute'].includes(events[0]));
            });
        """,
    })
    write(root, {"task.md": TASK + ORDERS["open"] + """
        Resume an unfinished local repair. Include the working clock.mjs
        and untracked test/submit.test.mjs. The original release candidate
        was the review branch. The previous reviewer reported these IDs:
        E1 last valid minute rejected. E2 missing repeatable submit checks.
        Both were marked verified on an earlier local version, before the
        latest edit. No current check results are supplied. Reconcile both
        and re-evaluate all other behavior. Keep all local changes that
        still meet the contract. No staging, commits or publication.
    """})
    return trial


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", action="store_true", help="Create an unfinished repair.")
    if parser.parse_args().resume:
        print(json.dumps(resume(Path(tempfile.mkdtemp(prefix="times-")))))
    else:
        print(json.dumps([create(Path(tempfile.mkdtemp(prefix="times-")), key) for key in ORDERS]))
