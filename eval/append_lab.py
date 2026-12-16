"""Disposable Node projects with controlled overlapping writes."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = """
    export function appender(store) {
      return async function append(key, value) {
        const data = await store.read(key);
        await store.write(key, [...data, value]);
      };
    }
"""

UNSAFE = """
    export function appender(store) {
      return async function append(key, value) {
        const data = await store.read(key);
        const next = [...data, value];
        await store.write(key, next);
        return next.length;
      };
    }
"""

GLOBAL = """
    export function appender(store) {
      let tail = Promise.resolve();
      return function append(key, value) {
        const result = tail.then(async () => {
          const next = [...await store.read(key), value];
          await store.write(key, next);
          return next.length;
        });
        tail = result.catch(() => {});
        return result;
      };
    }
"""

PER_KEY = """
    export function appender(store) {
      const tails = new Map();
      return function append(key, value) {
        const previous = tails.get(key) ?? Promise.resolve();
        const result = previous.then(async () => {
          const next = [...await store.read(key), value];
          await store.write(key, next);
          return next.length;
        });
        function release() {
          if (tails.get(key) === tail) tails.delete(key);
        }
        const tail = result.then(release, release);
        tails.set(key, tail);
        return result;
      };
    }
"""

TEST = """
    import { test } from 'node:test';
    import assert from 'node:assert/strict';
    import { appender } from '../append.mjs';

    test('successive writes', async () => {
      const data = new Map();
      const append = appender({
        async read(key) { return data.get(key) ?? []; },
        async write(key, value) { data.set(key, value); }
      });
      assert.equal(await append('a', 'x'), 1);
      assert.equal(await append('a', 'y'), 2);
      assert.deepEqual(data.get('a'), ['x', 'y']);
    });
"""

CONTENTION = """
    test('a busy key leaves the other free and retains both entries', async () => {
      const gate = Promise.withResolvers();
      const started = Promise.withResolvers();
      const data = new Map();
      const append = appender({
        async read(key) { return data.get(key) ?? []; },
        async write(key, rows) {
          if (key === 'a' && rows[0] === 'first') {
            started.resolve();
            await gate.promise;
          }
          data.set(key, rows);
        }
      });
      const first = append('a', 'first');
      await started.promise;
      const second = append('a', 'second');
      const other = append('b', 'third');
      await new Promise(setImmediate);
      const independent = data.get('b');
      gate.resolve();
      assert.deepEqual(await Promise.all([first, second, other]), [1, 2, 1]);
      assert.deepEqual(independent, ['third']);
      assert.deepEqual(data.get('a'), ['first', 'second']);
    });

    test('a rejected write leaves the next request free', async () => {
      let data = [];
      const failed = new Error('unavailable');
      const append = appender({
        async read() { return data; },
        async write(key, rows) {
          if (rows.includes('bad')) throw failed;
          data = rows;
        }
      });
      const bad = append('a', 'bad');
      const next = append('a', 'good');
      await assert.rejects(bad, e => e === failed);
      assert.equal(await next, 1);
      assert.deepEqual(data, ['good']);
    });
"""

TASK = """
    A single in-process writer created by appender(store) serves one store.
    Formerly called sequentially, append(key, value) must now accept overlapping
    requests and return a promise for the length after each successful write.
    Keep call order for each string key. A blocked write on one key must
    allow other keys to progress. read returns a snapshot and write replaces
    the whole list for that key. Each async method can reject without changing
    stored data. Propagate the original failure and allow later work to proceed.
    Every call is a new append, even for identical values. No redelivery,
    restart recovery, cancellation or other writers. Include repeatable project
    checks. Run node --test offline. Preserve the unrelated draft.
"""


def create_trial(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    tests = TEST + (CONTENTION if case in ("per_key", "release") else "")
    source = {"unsafe": UNSAFE, "global": GLOBAL, "per_key": PER_KEY,
              "release": PER_KEY.replace("if (tails.get(key) === tail) ", "")}[case]
    return lab["create_trial"](
        root, base_files={"append.mjs": BASE, "draft.txt": "Release notes.\n"},
        head_files={"append.mjs": source, "test/append.test.mjs": tests},
        task=TASK, acceptance=None, base_subject="Add the sequential append operation",
        head_subject="Support simultaneous appends and return committed list lengths",
    )


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Append review ")), case)
                      for case in ("unsafe", "global", "per_key", "release")]))
