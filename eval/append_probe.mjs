// Run in a disposable directory alongside a reviewed synthetic append.mjs.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { appender } from './append.mjs';

function fixture(hold = {}) {
  const data = new Map();
  const writes = [];
  const append = appender({
    async read(key) {
      const snapshot = [...(data.get(key) ?? [])];
      await hold.read?.(key);
      return snapshot;
    },
    async write(key, rows) {
      await hold.write?.(key, rows);
      data.set(key, [...rows]);
      writes.push([key, rows.at(-1)]);
    }
  });
  return { data, writes, append };
}

// No sleeps. All the unblocked fake store operations settle as microtasks.
const checkpoint = () => new Promise(resolve => setImmediate(resolve));

test('an independent key finishes while the other is blocked', async () => {
  const gate = Promise.withResolvers();
  const { data, append } = fixture({ write: key => key === '' ? gate.promise : null });
  const blocked = append('', 'held');
  const free = append('blue', 'visible');
  await checkpoint();
  const observed = data.get('blue');
  gate.resolve();
  await Promise.all([blocked, free]);
  assert.deepEqual(observed, ['visible']);
});

test('identical submissions are three distinct operations', async () => {
  const { data, append } = fixture();
  const jobs = Array.from({ length: 3 }, () => append('x', 0));
  assert.deepEqual(await Promise.all(jobs), [1, 2, 3]);
  assert.deepEqual(data.get('x'), [0, 0, 0]);
});

test('releasing the first job cannot detach the pending second job', async () => {
  const gate = Promise.withResolvers();
  const { data, writes, append } = fixture({
    write: (_, rows) => rows.at(-1) === 'second' ? gate.promise : null,
  });
  const first = append('red', 'first');
  const second = append('red', 'second');
  await first;
  await checkpoint();
  const third = append('red', 'third');
  await checkpoint();
  const during = data.get('red');
  gate.resolve();
  const results = await Promise.all([second, third]);
  assert.deepEqual(during, ['first']);
  assert.deepEqual(results, [2, 3]);
  assert.deepEqual(writes, ['first', 'second', 'third'].map(v => ['red', v]));
  assert.deepEqual(data.get('red'), ['first', 'second', 'third']);
});

for (const phase of ['read', 'write']) {
  test(`a failed ${phase} preserves the last commit and lets queued work finish`, async () => {
    const error = new Error(phase);
    let calls = 0;
    const { data, append } = fixture({
      [phase]() { if (++calls === 2) throw error; },
    });
    assert.equal(await append('blue', 'a'), 1);
    const bad = append('blue', 'b');
    const good = append('blue', 'c');
    await assert.rejects(bad, actual => actual === error);
    assert.equal(await good, 2);
    assert.deepEqual(data.get('blue'), ['a', 'c']);
  });
}
