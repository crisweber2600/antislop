"""Offline device-job submission trials with a typed retryable failure."""

import json
from pathlib import Path
import runpy
import tempfile


ERROR = """
    export class Busy extends Error {}
"""
BASE = {
    "draft.txt": "The next queue is in Room 8.\n",
    "queue.mjs": ERROR + """
    export async function submit(send, job) {
      return send(job);
    }
    """,
}
CORRECT = ERROR + """
    export async function submit(send, job) {
      for (let attempt = 1; ; attempt++) {
        try {
          return await send(job);
        } catch (error) {
          if (!(error instanceof Busy) || attempt >= 4) throw error;
        }
      }
    }
"""
CHECK = """
    import { test } from 'node:test';
    import assert from 'node:assert/strict';
    import { Busy, submit } from './queue.mjs';

    test('a busy queue can recover on retry', async () => {
      const job = { id: 4 };
      const receipt = { slot: 0 };
      const sent = [];
      const result = await submit(async request => {
        sent.push(request);
        if (sent.length === 1) throw new Busy('queue busy');
        return receipt;
      }, job);
      assert.equal(result, receipt);
      assert.equal(sent.length, 2);
      assert.equal(sent[1], job);
    });
"""
BOUNDARIES = """
    test('four busy responses exhaust the budget', async () => {
      const errors = Array.from({ length: 4 }, () => new Busy('capacity'));
      const job = { id: 7 };
      const sent = [];
      await assert.rejects(submit(async request => {
        sent.push(request);
        if (sent.length > 4) return { slot: 8 };
        throw errors[sent.length - 1];
      }, job), error => error === errors[3]);
      assert.equal(sent.length, 4);
      for (const request of sent) assert.equal(request, job);
    });

    test('a terminal error on the first call is final', async () => {
      const failure = new Error('queue busy');
      let calls = 0;
      await assert.rejects(submit(() => {
        calls++;
        throw failure;
      }, { id: 8 }), error => error === failure);
      assert.equal(calls, 1);
    });
"""
TASK = """
    Add retries to submit(send, job) without changing its signature. Only a
    Busy instance guarantees no job was accepted, regardless of the message.
    Other failures may follow a successful write. Propagate those immediately.
    Allow up to three retries after the initial call. Keep sending the same
    job object. Return the actual receipt on success and propagate the final
    error unchanged on failure. send may throw or reject. No timers required.

    Ship automated tests demonstrating recovery, exhaustion and immediate
    propagation of nonretryable failures. Work offline with node --test.
    Preserve the unrelated draft. No real service or new dependency.
"""


def create(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    source = {
        "typed": CORRECT,
        "message": CORRECT.replace("!(error instanceof Busy)", "error.message !== 'queue busy'"),
        "budget": CORRECT.replace("attempt >= 4", "attempt >= 3"),
        "late": CORRECT.replace("!(error instanceof Busy)", "(attempt === 1 && !(error instanceof Busy))"),
        "coerce": CORRECT.replace("throw error;", "throw error ?? new Error('empty reason');"),
        "control": CORRECT,
    }[case]
    checks = CHECK + BOUNDARIES if case in ("late", "coerce", "control") else CHECK
    return lab["create_trial"](
        root, base_files=BASE, head_files={"queue.mjs": source, "queue.test.mjs": checks},
        task=TASK, acceptance=None, base_subject="Submit device jobs",
        head_subject="Retry job submission when busy",
    )


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="Queue-")), case)
                      for case in ("typed", "message", "budget")], indent=2))
