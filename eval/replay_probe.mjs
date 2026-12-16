import assert from 'node:assert/strict';
import { test } from 'node:test';
import { writer } from './writer.mjs';

function fixture() {
  let rows = [];
  let attempts = 0;
  let fault;
  const error = new Error('delivery interrupted');
  return {
    open: () => writer({
      async commit(change) {
        attempts++;
        const phase = fault;
        fault = undefined;
        const draft = structuredClone(rows);
        const result = change(draft);
        if (phase === 'before') throw error;
        rows = structuredClone(draft);
        if (phase === 'after') throw error;
        return result;
      },
    }),
    check: expected => assert.deepEqual(rows, expected.map(([id, value]) => ({ id, value }))),
    async interrupt(append, phase) {
      fault = phase;
      const before = attempts;
      await assert.rejects(append('r', 'green'), e => e === error);
      assert.equal(attempts - before, 1);
    },
  };
}

test('different IDs with equal payloads are separate intents', async () => {
  const db = fixture();
  const append = db.open();
  assert.equal(await append('r', 'green'), 1);
  assert.equal(await append('s', 'green'), 2);
  db.check([['r', 'green'], ['s', 'green']]);
});

test('a lost reply followed by redelivery applies the operation once', async () => {
  const db = fixture();
  const append = db.open();
  await db.interrupt(append, 'after');
  db.check([['r', 'green']]);
  assert.equal(await append('r', 'green'), 1);
  db.check([['r', 'green']]);
});

test('a new writer replays the original receipt after intervening work', async () => {
  const db = fixture();
  const append = db.open();
  await append('a', 'black');
  await append('r', 'green');
  await append('b', 'white');
  assert.equal(await db.open()('r', 'green'), 2);
  db.check([['a', 'black'], ['r', 'green'], ['b', 'white']]);
});

test('an abandoned draft cannot reserve a position or receipt', async () => {
  const db = fixture();
  const append = db.open();
  await db.interrupt(append, 'before');
  db.check([]);
  assert.equal(await append('b', 'white'), 1);
  assert.equal(await append('r', 'green'), 2);
  db.check([['b', 'white'], ['r', 'green']]);
});

test('a writer can restart between loss of response and replay', async () => {
  const db = fixture();
  await db.interrupt(db.open(), 'after');
  const append = db.open();
  assert.equal(await append('s', 'green'), 2);
  assert.equal(await append('r', 'green'), 1);
  db.check([['r', 'green'], ['s', 'green']]);
});
