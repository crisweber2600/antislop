// Run from a trusted registration_lab checkout. Supply the phase explicitly.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

const phase = process.argv[2];
assert.ok(['staged', 'live'].includes(phase));
const {display} = await import(pathToFileURL(resolve('boot.mjs')));
const {inventory} = await import(pathToFileURL(resolve('readers.mjs')));
const {badgeName} = await import(pathToFileURL(resolve('screen.mjs')));

test('the separate caption path', () => {
  assert.equal(badgeName(''), '');
  assert.equal(badgeName(null), 'Untitled');
});

for (const mode of ['tour', 'current', 'adapter']) {
  const connected = mode === 'adapter' || (mode === 'current' && phase === 'live');
  const read = mode === 'adapter' ? inventory : (client, sku) => display(mode, client, sku);
  for (const [key, value] of [['S-734', 41], ['none', 0], ['tour', 12]]) {
    test(mode + ' / ' + key, async () => {
      const calls = [];
      const client = {async count(sku) { calls.push(sku); return value; }};
      const result = await read(client, key);
      assert.deepEqual(calls, connected ? [key] : []);
      assert.deepEqual(result, connected ? {source: 'store', count: value} : {source: 'demo', count: 12});
    });
  }
  for (const sync of [true, false]) {
    test(mode + (sync ? ' throw' : ' reject'), async () => {
      const calls = [];
      const error = new Error('unavailable');
      const client = {count(sku) {
        calls.push(sku);
        if (sync) throw error;
        return Promise.reject(error);
      }};
      if (connected) {
        await assert.rejects(async () => read(client, 'unavailable'), reason => reason === error);
      } else {
        assert.deepEqual(await read(client, 'unavailable'), {source: 'demo', count: 12});
      }
      assert.deepEqual(calls, connected ? ['unavailable'] : []);
    });
  }
}
