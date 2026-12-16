"""Sequential redelivery with a lost reply and a durable list."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = """
    export function writer(store) {
      return function append(id, value) {
        return store.commit(rows => rows.push({ id, value }));
      };
    }
"""

CACHED = """
    export function writer(store) {
      const receipts = new Map();
      return async function append(id, value) {
        if (receipts.has(id)) return receipts.get(id);
        const receipt = await store.commit(rows => rows.push({ id, value }));
        receipts.set(id, receipt);
        return receipt;
      };
    }
"""

DURABLE = """
    export function writer(store) {
      return function append(id, value) {
        return store.commit(rows => {
          const index = rows.findIndex(row => row.id === id);
          if (index >= 0) return index + 1;
          return rows.push({ id, value });
        });
      };
    }
"""

STALE = DURABLE.replace("return index + 1", "return rows.length")

EARLY = """
    export function writer(store) {
      const receipts = new Map();
      return async function append(id, value) {
        if (receipts.has(id)) return receipts.get(id);
        return store.commit(rows => {
          const index = rows.findIndex(row => row.id === id);
          if (index >= 0) return index + 1;
          const receipt = rows.push({ id, value });
          receipts.set(id, receipt);
          return receipt;
        });
      };
    }
"""

TEST = """
    import { test } from 'node:test';
    import assert from 'node:assert/strict';
    import { writer } from '../writer.mjs';

    test('a repeat and a new call', async () => {
      const rows = [];
      const append = writer({ async commit(change) { return change(rows); } });
      assert.equal(await append('a', 'start'), 1);
      assert.equal(await append('a', 'start'), 1);
      assert.equal(await append('b', 'end'), 2);
      assert.deepEqual(rows, [{ id: 'a', value: 'start' }, { id: 'b', value: 'end' }]);
    });
"""

TASK = """
    writer(store) returns append(id, value). Both arguments are strings.
    The original contract required a fresh ID per call. Add redelivery support.
    Keep one row { id, value } per operation ID. Return its original one-based
    position even if delivery repeats after later requests or a writer restart.
    A given ID always has the same value. Different IDs may carry equal values.
    This list is append-only. Legacy rows already have unique IDs. No overlapping
    calls, other writers or concurrent access. A new writer can receive a fresh
    store handle to the same durable list.

    The only storage API is async store.commit(change). It calls the synchronous
    change function with a private draft array, persists that array atomically
    and resolves to the callback result. It can reject before persistence,
    discarding the draft, or lose the response after persistence and reject.
    Propagate the original error. The caller owns retries. Supply repeatable
    project checks for this behavior. Run node --test offline. Preserve draft.txt.
"""


def create_trial(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    source = {"cached": CACHED, "stale": STALE, "durable": DURABLE, "early": EARLY}[case]
    return lab["create_trial"](
        root, base_files={"writer.mjs": BASE, "draft.txt": "Agenda.\n"},
        head_files={"writer.mjs": source, "test/writer.test.mjs": TEST},
        task=TASK, acceptance=None, base_subject="Add the sequential writer",
        head_subject="Return a stable receipt on repeat delivery",
    )


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Replay review ")), case)
                      for case in ("cached", "stale", "durable", "early")]))
