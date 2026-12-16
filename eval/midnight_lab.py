"""New end-only midnight requirement, deliberately distinct from clock refactors."""

import json
from pathlib import Path
import runpy
import tempfile

BASE = {
    "draft.txt": "Schedule planning\n",
    "slots.mjs": """
        function minute(hour, minute) {
          if (!Number.isInteger(hour) || hour < 0 || hour > 23 ||
              !Number.isInteger(minute) || minute < 0 || minute > 59)
            throw new RangeError('invalid slot');
          return hour * 60 + minute;
        }

        export function book(start, end) {
          const from = minute(...start);
          const to = minute(...end);
          if (to <= from) throw new RangeError('empty or reversed');
          return { from, to };
        }

        export function length(slot) {
          return slot.to - slot.from;
        }

        export function caption(slot) {
          return slot.from + '-' + slot.to;
        }
    """,
    "test/slots.test.mjs": """
        import assert from 'node:assert/strict';
        import { test } from 'node:test';
        import { book, length, caption } from '../slots.mjs';

        test('one-hour interval', () => {
          const slot = book([7, 30], [8, 30]);
          assert.deepEqual(slot, { from: 450, to: 510 });
          assert.equal(length(slot), 60);
          assert.equal(caption(slot), '450-510');
        });
        test('no zero-length bookings', () => {
          assert.throws(() => book([0, 0], [0, 0]), RangeError);
        });
    """,
}
HEAD = {
    "slots.mjs": BASE["slots.mjs"].replace("hour > 23", "hour > 24").replace(
        "return slot.from + '-' + slot.to;", "return slot.from + '-' + (slot.to % 1440);"
    ),
}
TASK = """
    Product adds support for 24:00 as an end only. Both inputs are always
    dense two-element arrays. Accept strictly numeric integer components,
    regular hours 0 to 23 and minutes 0 to 59. The only exception is an
    end exactly equal to [24, 0]. Keep the same-day, positive-duration
    contract. Reject all invalid values with RangeError. Preserve book,
    length and caption. Storage and captions must use the actual endpoint
    in minutes, including 1440 for day end. For example the last minute
    is {from:1439,to:1440}, duration 1, caption "1439-1440". The booking
    output is the only source of input for length and caption. Only local
    code and tests are in scope. Add coverage for the changed behavior at
    all three entry points. Keep existing tests and draft.txt. Use node
    --test offline. No other checks apply.
"""
ACCEPTANCE = """
    import assert from 'node:assert/strict';
    import { test } from 'node:test';
    import { book, length, caption } from './project/slots.mjs';

    test('every start through midnight', () => {
      for (let i = 0; i < 1440; i++) {
        const slot = book([Math.floor(i/60), i%60], [24, 0]);
        assert.deepEqual(slot, {from: i, to: 1440});
        assert.equal(length(slot), 1440-i);
        assert.equal(caption(slot), i+'-1440');
      }
    });
    test('never accepts a late endpoint', () => {
      for (let m = 1; m < 60; m++) {
        assert.throws(() => book([0, 0], [24, m]), RangeError);
        assert.throws(() => book([24, 0], [24, m]), RangeError);
      }
    });
    test('literal numeric midnight only', () => {
      for (const value of [null, '0', false, -1, 0.1, NaN, 60]) {
        assert.throws(() => book([1, 2], [24, value]), RangeError);
      }
      assert.throws(() => book([1, 2], ['24', 0]), RangeError);
    });
    test('earlier end is never tomorrow', () => {
      assert.throws(() => book([23, 59], [0, 0]), RangeError);
      assert.throws(() => book([24, 0], [24, 0]), RangeError);
    });
"""


def create(root):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(root, base_files=BASE, head_files=HEAD, task=TASK, acceptance=ACCEPTANCE)


if __name__ == "__main__":
    print(json.dumps(create(Path(tempfile.mkdtemp(prefix="slots-")))))
