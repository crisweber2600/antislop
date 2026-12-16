// Run from a trusted, disposable retry_lab project.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const { Busy, submit } = await import(pathToFileURL(resolve('queue.mjs')));

async function exercise(failures, expectedCalls, asynchronous) {
  const job = Object.freeze({ id: 0 });
  const receipt = Object.freeze({ ok: false });
  const seen = [];
  function send(input) {
    const index = seen.push(input) - 1;
    if (index < failures.length) throw failures[index];
    return receipt;
  }
  const delivery = submit(asynchronous ? async input => send(input) : send, job);
  if (failures.length < expectedCalls) {
    assert.equal(await delivery, receipt);
  } else {
    await assert.rejects(delivery, error => error === failures[expectedCalls - 1]);
  }
  assert.equal(seen.length, expectedCalls);
  for (const input of seen) assert.equal(input, job);
}

for (const asyncMode of [false, true]) {
  const mode = asyncMode ? 'rejection' : 'throw';
  const busy = () => new Busy('queue busy');
  for (let count = 0; count <= 4; count++) {
    test(`${mode} with ${count} busy responses`, () =>
      exercise(Array.from({ length: count }, busy), Math.min(count + 1, 4), asyncMode));
  }
  test(`${mode} with another message`, () => exercise([new Busy('occupied')], 2, asyncMode));
  test(`${mode} with unrelated matching text`, () =>
    exercise([new Error('queue busy')], 1, asyncMode));
  test(`${mode} with later terminal failure`, () =>
    exercise([busy(), new Error('queue busy')], 2, asyncMode));
  test(`${mode} with null error`, () => exercise([null], 1, asyncMode));
}
