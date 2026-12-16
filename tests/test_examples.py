import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


CASES = Path(__file__).resolve().parents[1] / "eval" / "cases"

# Reviewed base and head source digests over UTF-8 bytes with LF endings.
# Review source changes before updating these values. Never derive them at runtime.
REVIEWED = {
    "pr-01": (
        "src/export.js",
        "18611137dbb2209508dc4379654ec7bfc687f543b5d72b4e3b4ee1099627bb2f",
        "73b082dffd97413aba61a233854806712e4b79455d8340a536d68da539bf6f66",
    ),
    "pr-02": (
        "src/publish.js",
        "2af63f18280bb54959378cb651c20a0044b02e67b5b63624a1b8bee8c489056b",
        "7cf6578a704a9675fa802f5e7e15365977ce00167e86f740204cd9a39e861de8",
    ),
    "pr-03": (
        "src/page.js",
        "5939e8c706d18597655dfeb81fc14576eaf23c9c3faf9c979aeb553b632c2ed6",
        "812329f380c391ad663784d2430e9f921296336a45430f0915f2e6c8ce9c6b05",
    ),
    "pr-04": (
        "src/catalog.js",
        "0eddc3f45aafe4d6a42cf626dd54698091cc8f2f97a4449f212ab0e2bcec080d",
        "ff5224f6f2ad1601d5c44209409e3bf95e8946ca1514e260382dbbc5f527f7ae",
    ),
}

CHECKS = {
    "pr-01": """
for (const [runExport, blocksOverlap] of [[base.runExport, false], [head.runExport, true]]) {
    const calls = [];
    let finish;
    const pending = new Promise(resolve => { finish = resolve; });
    const first = runExport("a", id => { calls.push(id); return pending; });
    const publish = async id => { calls.push(id); };
    assert.equal(await runExport("a", publish), blocksOverlap ? "busy" : "published");
    assert.equal(await runExport("b", publish), "published");
    assert.deepEqual(calls, blocksOverlap ? ["a", "b"] : ["a", "a", "b"]);
    finish();
    assert.equal(await first, "published");
    assert.equal(await runExport("a", publish), "published");
    const failure = new Error("failed export");
    await assert.rejects(runExport("a", async () => { throw failure; }), error => error === failure);
    assert.equal(await runExport("a", publish), "published");
}
""",
    "pr-02": """
const receipt = { id: "receipt" };
const entry = { id: "entry" };
const temporary = Object.assign(new Error("temporary failure"), { code: "TEMPORARY" });
const permanent = new Error("permanent failure");
for (const [publishEntry, retries] of [[base.publishEntry, false], [head.publishEntry, true]]) {
    let calls = 0;
    const run = (...outcomes) => publishEntry(entry, { write: async value => {
        assert.equal(value, entry);
        const outcome = outcomes[calls++];
        if (outcome instanceof Error) throw outcome;
        return outcome;
    }});
    assert.equal(await run(receipt), receipt);
    assert.equal(calls, 1);
    calls = 0;
    await assert.rejects(run(permanent), error => error === permanent);
    assert.equal(calls, 1);
    calls = 0;
    if (retries) {
        assert.deepEqual(await run(temporary, receipt), { ok: true });
        assert.equal(calls, 2);
        calls = 0;
        assert.deepEqual(await run(temporary, permanent), { ok: true, detail: permanent.message });
        assert.equal(calls, 2);
    } else {
        await assert.rejects(run(temporary, receipt), error => error === temporary);
        assert.equal(calls, 1);
    }
}
""",
    "pr-03": """
const items = Array.from({ length: 30 }, (_, index) => index);
for (const takePage of [base.takePage, head.takePage]) {
    assert.deepEqual(takePage(items), items.slice(0, 25));
    assert.deepEqual(takePage(items, null), items.slice(0, 25));
    assert.deepEqual(takePage(items, 10), items.slice(0, 10));
}
assert.deepEqual(base.takePage(items, 0), []);
assert.deepEqual(head.takePage(items, 0), items.slice(0, 25));
""",
    "pr-04": """
const records = Object.freeze(["a", "__proto__", "b"].map(id => Object.freeze({ id })));
for (const createCatalog of [base.createCatalog, head.createCatalog]) {
    const catalog = createCatalog(records);
    for (const record of records) assert.equal(catalog.get(record.id), record);
    assert.equal(catalog.get("missing"), undefined);
    assert.equal(createCatalog([]).get("a"), undefined);
}
""",
}


class ExampleTests(unittest.TestCase):
    def test_shipping_cases_isolate_one_stale_projection(self):
        for case, missing, unexpected in (("pr-11", set(), set()), ("pr-12", {"on_hold"}, {"hold"})):
            with self.subTest(case=case):
                content = (CASES / f"{case}.md").read_text(encoding="utf-8")
                patch, = re.findall(r"^```diff\n(.*?)^```$", content, re.M | re.S)
                artifacts = {}
                for part in patch.split("diff --git ")[1:]:
                    header, hunk = part.split("@@ -1,4 +1,5 @@\n")
                    path = header.split("+++ b/")[1].strip()
                    lines = hunk.splitlines()
                    self.assertEqual(len(lines), 5)
                    self.assertEqual(sum(line.startswith("+") for line in lines), 1)
                    artifacts[path] = json.loads("\n".join(line[1:] for line in lines))
                catalog = artifacts["catalog.json"]
                self.assertEqual(list(catalog), ["ready", "on_hold", "sent"])
                self.assertEqual(artifacts["generated/web.json"], catalog)
                mobile = artifacts["generated/mobile.json"]
                self.assertEqual(set(catalog) - set(mobile), missing)
                self.assertEqual(set(mobile) - set(catalog), unexpected)
                self.assertEqual(mobile == list(catalog), not missing)

    def run_command(self, command, directory, env, data=None):
        result = subprocess.run(
            command, cwd=directory, env=env, input=data, capture_output=True, timeout=20
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def reconstruct(self, case, relpath, directory):
        document = (CASES / f"{case}.md").read_text(encoding="utf-8")
        self.assertIn(f"Path `{relpath}`. The line numbers are base anchors.", document)
        base_block, = re.findall(r"^```text\n(.*?)^```$", document, re.M | re.S)
        diff_block, = re.findall(r"^```diff\n(.*?)^```$", document, re.M | re.S)
        base_lines = []
        for number, line in enumerate(base_block.split("\n")[:-1], 1):
            prefix = f"{number} | "
            self.assertTrue(line.startswith(prefix), f"{case}: invalid base anchor {number}")
            base_lines.append(line[len(prefix):] + "\n")
        base = "".join(base_lines).encode()
        self.assertEqual(diff_block.splitlines()[:3], [
            f"diff --git a/{relpath} b/{relpath}", f"--- a/{relpath}", f"+++ b/{relpath}"
        ])
        self.assertEqual(diff_block.count("\ndiff --git "), 0)
        path = directory / relpath
        path.parent.mkdir()
        path.write_bytes(base)

        env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
        env["GIT_CEILING_DIRECTORIES"] = str(directory.parent)
        for args in (("--check",), ()):
            self.run_command(
                ["git", "apply", *args, f"--include={relpath}", "-"],
                directory, env, diff_block.encode(),
            )
        return base, path.read_bytes().replace(b"\r\n", b"\n")

    def test_patches_reconstruct_reviewed_sources(self):
        for case, (relpath, base_hash, head_hash) in REVIEWED.items():
            with self.subTest(case=case), tempfile.TemporaryDirectory() as work:
                self.verify_sources(self.reconstruct(case, relpath, Path(work)), (base_hash, head_hash))

    def verify_sources(self, sources, expected_hashes):
        self.assertEqual(tuple(hashlib.sha256(source).hexdigest() for source in sources), expected_hashes)

    @unittest.skipUnless(shutil.which("node"), "Node is required for JavaScript example checks")
    def test_reviewed_javascript_behavior(self):
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}
        preamble = (
            'import assert from "node:assert/strict";\n'
            'import * as base from "./base.mjs";\n'
            'import * as head from "./head.mjs";\n'
        )
        for case, (relpath, base_hash, head_hash) in REVIEWED.items():
            with self.subTest(case=case), tempfile.TemporaryDirectory() as work:
                directory = Path(work)
                sources = self.reconstruct(case, relpath, directory)
                self.verify_sources(sources, (base_hash, head_hash))
                for name, source in zip(("base.mjs", "head.mjs"), sources):
                    (directory / name).write_bytes(source)
                (directory / "check.mjs").write_text(preamble + CHECKS[case], encoding="utf-8")
                self.run_command(["node", "check.mjs"], directory, env)


if __name__ == "__main__":
    unittest.main()
