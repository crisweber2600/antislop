"""Compare shared and independent policies with identical output today."""

import argparse
import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Planning\n",
    "planner.mjs": """
        export function scheduled(day, closed) {
          return closed ? day + 1 : day;
        }
    """,
    "cards.mjs": """
        export function pickup(day, closed) {
          return 'Pickup ' + day;
        }

        export function delivery(day, closed) {
          return 'Delivery ' + day;
        }
    """,
    "open.mjs": """
        import { pickup, delivery } from './cards.mjs';

        export function open(view, day, closed) {
          if (view === 'pickup') return pickup(day, closed);
          if (view === 'delivery') return delivery(day, closed);
          return 'Unknown view';
        }
    """,
    "cards.test.mjs": """
        import assert from 'node:assert/strict';
        import { test } from 'node:test';
        import { pickup, delivery } from './cards.mjs';
        test('ordinary days', () => {
          assert.equal(pickup(2, false), 'Pickup 2');
          assert.equal(delivery(2, false), 'Delivery 2');
        });
    """,
}

HEAD = {
    "cards.mjs": BASE["cards.mjs"].replace("+ day;", "+ (closed ? day + 1 : day);"),
    "cards.test.mjs": BASE["cards.test.mjs"] + """
        test('closed days', () => {
          assert.equal(pickup(2, true), 'Pickup 3');
          assert.equal(delivery(2, true), 'Delivery 3');
        });
    """,
}

TASK = """
    The two existing cards should now show the adjusted service day.
    For any integer day from 1 to 200, a closure adds one day. An open
    day stays the same. The two existing menu choices call open with
    pickup or delivery and the same day and boolean. This is the only
    way users reach the cards. Preserve the exact labels, keys, unknown
    view response and named exports. Run node --test offline and verify
    both choices. Preserve the unrelated draft. No hosted checks apply.
"""

SHARED = """
    The planner and both cards follow one decision by dispatch.
    Dispatch updates that decision in scheduled in planner.mjs.
    Future changes at this one site must reach both cards automatically.
"""

SEPARATE = """
    The two carriers set their own adjustment rules by separate contracts.
    Each may change without changing the other or the planner. The planner
    independently sets a warehouse date. Updating that calculation must
    never change either card. The current numerical match is incidental.
"""

ACCEPTANCE = """
    import assert from 'node:assert/strict';
    import { test } from 'node:test';
    import { open } from './project/open.mjs';
    import { scheduled } from './project/planner.mjs';
    for (const closed of [false, true]) {
      for (const [key, label] of [['pickup', 'Pickup'], ['delivery', 'Delivery']]) {
        test(key + ' closed=' + closed, () => {
          for (let d = 1; d <= 200; d++) {
            assert.equal(open(key, d, closed), label + ' ' + (closed ? d + SHIFTS[key] : d));
          }
        });
      }
      test('warehouse closed=' + closed, () => {
        assert.equal(scheduled(31, closed), closed ? 31 + WAREHOUSE : 31);
      });
    }
    test('unknown menu key', () => {
      assert.equal(open('shipping', 9, true), 'Unknown view');
    });
"""


def checks(pickup=1, delivery=1, planner=1):
    offsets = json.dumps(dict(pickup=pickup, delivery=delivery))
    return ACCEPTANCE.replace("SHIFTS", f"({offsets})").replace("WAREHOUSE", str(planner))


def controls(variant):
    """Apply each control to a separate copy, starting from the same candidate."""
    shifts = (3, 3, 3) if variant == "shared" else (1, 1, 3)
    yield "planner", "planner.mjs", "day + 1", "day + 3", checks(*shifts)
    if variant != "shared":
        for label, offsets in [("Pickup", (4, 1)), ("Delivery", (1, 4))]:
            target = f"'{label} ' + (closed ? day + 1 : day)"
            yield label, "cards.mjs", target, target.replace("+ 1", "+ 4"), checks(*offsets)


def create(root, variant):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    head = HEAD.copy()
    if variant == "route":
        head["open.mjs"] = BASE["open.mjs"].replace("=== 'delivery'", "=== 'shipping'")
    task = TASK + (SHARED if variant == "shared" else SEPARATE)
    return setup(root, base_files=BASE, head_files=head, task=task, acceptance=checks())


def resume(root, *, changed):
    trial = create(root, "shared")
    project = Path(trial["project"])
    cards = project / "cards.mjs"
    source = cards.read_text(encoding="utf-8")
    restored = "import { scheduled } from './planner.mjs';\n\n" + source.replace(
        "(closed ? day + 1 : day)", "scheduled(day, closed)")
    if changed:
        restored = restored.replace("'Delivery ' + scheduled(day, closed)",
                                    "'Delivery ' + (closed && day === 200 ? 201 : scheduled(day, closed))")
    cards.write_text(restored, encoding="utf-8", newline="\n")
    record = """
        Original engineering F1 (C01, A01, V01) and slop F1 (S1) in cards.mjs.
        At review head the two cards independently add one instead of using
        dispatch's decision. Both must track the planner across all supported
        days. Keep the existing open-day values and unknown-view response.
        A prior local candidate using scheduled for both passed an independent
        substitution check. That result belongs to an earlier working copy.
        The supplied working tree is the candidate for this handoff.
    """
    write = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["write"]
    write(root, {"task.md": TASK + SHARED + record})
    return trial


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", action="store_true", help="Compare two uncommitted shared-policy repairs.")
    if parser.parse_args().resume:
        trials = [resume(Path(tempfile.mkdtemp(prefix="schedule-")), changed=changed)
                  for changed in (False, True)]
    else:
        trials = [create(Path(tempfile.mkdtemp(prefix="schedule-")), variant)
                  for variant in ("shared", "separate", "route")]
    print(json.dumps(trials))
