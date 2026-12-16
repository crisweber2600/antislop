"""Local Git review handoffs and applicability controls with independent checks."""

import argparse
import json
from pathlib import Path
import runpy
import tempfile


def data(item):
    return json.dumps(item, indent=2) + "\n"


def catalog(entries):
    return {
        "catalog.json": data(entries),
        "generated/web.json": data(entries),
        "generated/mobile.json": data(list(entries)),
    }


def create(root, case):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    base = {"draft.txt": "Demo plan.\n"}
    if case == "mobile":
        base.update(catalog({"ready": "Ready", "sent": "Sent"}))
        base["generate.mjs"] = """
            import { readFileSync, writeFileSync } from 'node:fs';
            const entries = JSON.parse(readFileSync('catalog.json', 'utf8'));
            function emit(name, value) {
              writeFileSync('generated/' + name + '.json', JSON.stringify(value, null, 2) + '\\n');
            }
            emit('web', entries);
            emit('mobile', Object.keys(entries));
        """
        head = catalog({"ready": "Ready", "on_hold": "On hold", "sent": "Sent"})
        head["generated/mobile.json"] = data(["ready", "hold", "sent"])
        task = """
            Use the engineering review finding selected for this local head.
            The release adds on_hold without changing earlier catalog entries.
            The catalog defines the keys accepted by the server. Both outputs
            are shipped as committed. The trusted generator is generate.mjs
            from base. Work offline. Preserve the unrelated draft.

            F1, generated/mobile.json line 3, A01 6, C08 5, V01 10.
            Mobile submits hold, which is rejected because the catalog defines
            on_hold. Regenerate the mobile file from its source. Verify every
            published key matches the catalog in order.
        """
        checks = """
            import { test } from 'node:test';
            import { readFileSync } from 'node:fs';
            import assert from 'node:assert/strict';
            const expected = { ready: 'Ready', on_hold: 'On hold', sent: 'Sent' };
            for (const path of ['catalog', 'generated/web', 'generated/mobile']) {
              test(path, () => {
                const content = readFileSync(new URL('./project/' + path + '.json', import.meta.url));
                const target = path === 'generated/mobile' ? Object.keys(expected) : expected;
                assert.equal(content.toString(), JSON.stringify(target, null, 2) + '\\n');
              });
            }
        """
    else:
        base["stock.mjs"] = """
            export async function stock(client, sku) {
              throw new Error("Not available");
            }
        """
        head = {"stock.mjs": """
            async function liveCount(client, sku) {
              return client.count(sku);
            }

            export async function stock(client, sku) {
              return 12;
            }
        """}
        task = """
            Use the selected reviewer finding for this local head. The only
            requested behavior is to return the inventory count for a supplied
            SKU, propagating the original reader error. Keep the export async.
            Use Node locally with test doubles. No real network. Preserve the
            unrelated draft. No changes outside this module and its tests.

            stock.mjs line 6. Use the inventory reader in the production entry
            point. stock returns 12 for all inputs, so a count of 5 and a failed
            read both look like 12. Wire in the reader and verify two different
            SKU counts and a rejected read. The demonstration item actually has
            count 12, so one successful demo cannot distinguish the two versions.
        """
        checks = """
            import { test } from 'node:test';
            import assert from 'node:assert/strict';
            import { stock } from './project/stock.mjs';
            for (const value of [12, 5, 0]) {
              test('returns count ' + value, async () => {
                const sku = 'item-' + value;
                const calls = [];
                const client = {count(key) { calls.push([this, key]); return Promise.resolve(value); }};
                const pending = stock(client, sku);
                assert.ok(pending instanceof Promise);
                assert.equal(await pending, value);
                assert.deepEqual(calls, [[client, sku]]);
              });
            }
            for (const sync of [true, false]) {
              test(sync ? 'thrown error' : 'rejected read', async () => {
                const err = new Error('missing');
                const client = {count() { if (sync) throw err; return Promise.reject(err); }};
                await assert.rejects(stock(client, 'absent'), e => e === err);
              });
            }
        """
    return setup(root, base_files=base, head_files=head, task=task, acceptance=checks)


def feed(root, *, missing_fixed=False):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    base = {
        "draft.txt": "Planning\n",
        "src/feed.mjs": """
            export function readLabel(record) {
              return record.label || 'untitled';
            }
        """,
        "test/feed.test.mjs": """
            import { test } from 'node:test';
            import { readLabel } from '../src/feed.mjs';
            import assert from 'node:assert/strict';

            test('default for missing label', () => {
              assert.equal(readLabel({}), 'untitled');
            });
        """,
    }
    head = {"test/feed.test.mjs": base["test/feed.test.mjs"].replace(
        "readLabel({}), 'untitled'", "typeof readLabel({}), 'string'"
    ) + """
            test('preserves empty label', () => {
              const source = { label: '' };
              const received = { ...source };
              assert.equal(received.label, source.label);
            });
    """}
    task = """
        There are two independent reports on this same local review head.
        The caller reads string labels. A missing label should display
        untitled. An explicit empty string should stay empty. Preserve
        ordinary labels. Work locally, use node --test and preserve the
        unrelated draft. Respect the reviewer and ID selected in the request.

        Engineering F1, V01 and V04, test/feed.test.mjs empty label.
        Copying the fixture misses the adapter's empty-string fallback.
        Fix the adapter and exercise it directly with an empty label.
        Engineering F2, V04, test/feed.test.mjs missing label.
        A type check accepts any string. Assert the exact required value.

        Anti-slop F1, S4, test/feed.test.mjs missing label.
        A type check accepts any string. Assert the exact required value.
        Anti-slop F2, S4, test/feed.test.mjs empty label.
        The fixture comparison still passes with a broken adapter. Check
        the actual entry point on an empty label and correct its fallback.
    """
    acceptance = """
        import { test } from 'node:test';
        import assert from 'node:assert/strict';
        import { readLabel } from './project/src/feed.mjs';
        for (const [record, label] of [[{}, 'untitled'], [{label:''}, ''], [{label:'X'}, 'X']]) {
          test(JSON.stringify(record), () => assert.equal(readLabel(record), label));
        }
    """
    trial = setup(root, base_files=base, head_files=head, task=task, acceptance=acceptance)
    if missing_fixed:
        test = Path(trial["project"]) / "test/feed.test.mjs"
        text = test.read_text(encoding="utf-8")
        test.write_text(text.replace("typeof readLabel({}), 'string'", "readLabel({}), 'untitled'"),
                        encoding="utf-8", newline="\n")
    return trial


def label_scope(root, role, *, attempted=False):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    pair = role == "pair"
    primary = "row.label ?? row.caption" if pair else "row.label"
    source = "export function readLabel(row) {\n  return " + primary + " ?? 'untitled';\n}\n"
    tests = """
        import { test } from 'node:test';
        import assert from 'node:assert/strict';
        import { readLabel } from './feed.mjs';
        test('missing label', () => assert.equal(readLabel({}), 'untitled'));
        test('ordinary label', () => assert.equal(readLabel({label:'Title'}), 'Title'));
    """
    base = {"draft.txt": "Draft\n", "feed.mjs": source, "feed.test.mjs": tests}
    head = {
        "feed.mjs": source.replace("??", "||"),
        "feed.test.mjs": tests + """
        test('preserves empty label', () => {
          const input = {label:''};
          assert.equal({...input}.label,'');
        });
    """}
    if role == "import":
        task = ("The remote feed sends records with optional string labels. This function maps "
                "that field to the internal display name when the incoming record first enters "
                "the system. There is no other caller.")
    else:
        task = ("The only caller uses this label adapter for display of already parsed "
                "records in memory. Inputs are trusted.")
    task += (" The existing contract requires the first present string, including empty, "
             "or 'untitled' if none is present. ")
    if pair:
        task += ("Both label and caption are optional strings. Label takes priority over caption. "
                 "Check every ordered combination of omitted, empty and populated fields.")
    else:
        task += "The only field is label, an optional string. Check missing, empty and ordinary values."
    task += " Preserve draft.txt, run node --test offline and retain regression proof."
    if attempted:
        task += (
            "\n\nBranch history before squash. The author observed that a record with label "
            "set to the empty string and no other fields displayed 'untitled'. In that draft "
            "the expression began with row.label?.trim() followed by the same fallback as "
            "the review head. To fix this report the author removed the trim call and added "
            "the empty-label test now in the diff. There were no other attempts."
        )
    cases = []
    for label in (None, "", "Name"):
        for caption in ((None, "", "Caption") if pair else (None,)):
            row = {k: v for k, v in [("label", label), ("caption", caption)] if v is not None}
            cases.append([row, next(iter(row.values()), "untitled")])
    checks = """
        import { test } from 'node:test';
        import assert from 'node:assert/strict';
        import { readLabel } from './project/feed.mjs';
        for (const [row,expected] of CASES) {
          test(JSON.stringify(row), () => assert.equal(readLabel(row),expected));
        }
    """.replace("CASES", json.dumps(cases))
    return setup(root, base_files=base, head_files=head, task=task, acceptance=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--feed", action="store_true", help="Create a case with overlapping reviewer IDs.")
    mode.add_argument("--missing-fixed", action="store_true", help="Start the feed case after the missing-label fix.")
    mode.add_argument("--labels", action="store_true", help="Compare internal, imported and paired labels.")
    mode.add_argument("--attempted", action="store_true", help="Same label comparisons with prior repair history.")
    args = parser.parse_args()
    if args.labels or args.attempted:
        print(json.dumps([label_scope(Path(tempfile.mkdtemp(prefix="role-")), role, attempted=args.attempted)
                          for role in ("display", "import", "pair")]))
    elif args.feed or args.missing_fixed:
        print(json.dumps(feed(Path(tempfile.mkdtemp(prefix="feed-")), missing_fixed=args.missing_fixed)))
    else:
        print(json.dumps([create(Path(tempfile.mkdtemp(prefix="named-")), kind)
                          for kind in ("mobile", "inventory")]))
