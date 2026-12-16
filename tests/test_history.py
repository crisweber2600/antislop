import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / ".agents/skills/pstack-pr-review/scripts/snapshot.py"


class HistoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        empty = self.root / "empty"
        empty.mkdir()
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.upper().startswith("GIT_")
        }
        self.env.update(
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=str(empty / "config"),
            GIT_AUTHOR_NAME="History Test",
            GIT_AUTHOR_EMAIL="history@example.invalid",
            GIT_COMMITTER_NAME="History Test",
            GIT_COMMITTER_EMAIL="history@example.invalid",
            LC_ALL="C",
        )
        self.git("init", "-q", "--object-format=sha1", f"--template={empty}")
        self.git("config", "core.hooksPath", str(empty))

    def git(self, *args, data=None):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], env=self.env, input=data
        ).decode("ascii").strip()

    def blob(self, data):
        return self.git("hash-object", "-w", "--stdin", data=data)

    def commit(self, entries, parent=None):
        tree_data = "".join(
            f"{mode} blob {oid}\t{path}\n" for mode, oid, path in entries
        ).encode("ascii")
        tree = self.git("mktree", "--missing", data=tree_data)
        parents = ("-p", parent) if parent else ()
        return self.git("commit-tree", tree, *parents, "-m", "test commit")

    def snapshot(self, base, head, *args, **env):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "--repo", str(self.repo), base, head, *args],
            env={**self.env, **env}, capture_output=True,
        )

    def test_shallow_history_rejects_even_when_both_tips_are_present(self):
        base = self.commit([("100644", self.blob(b"first\n"), "file.txt")])
        head = self.commit([("100644", self.blob(b"second\n"), "file.txt")], base)
        (self.repo / ".git" / "shallow").write_bytes(f"{base}\n".encode("ascii"))
        self.assertEqual(self.git("rev-parse", "--is-shallow-repository"), "true")
        for args in ((), ("--patch",)):
            with self.subTest(args=args):
                result = self.snapshot(base, head, *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"shallow", result.stderr.lower())

    def test_committed_parentage_ignores_grafts_and_replacements(self):
        shared = self.commit([])
        base = self.commit([("100644", self.blob(b"base\n"), "base-only.txt")], shared)
        head = self.commit([("100644", self.blob(b"proposal\n"), "change.txt")], shared)
        # Two distinct local ancestry overrides. Neither belongs to the PR.
        self.git("update-ref", "refs/replace/" + head, base)
        grafts = self.repo / ".git" / "info" / "grafts"
        grafts.parent.mkdir(exist_ok=True)
        grafts.write_bytes(f"{head} {base}\n".encode("ascii"))
        inherited = self.root / "other-grafts"
        inherited.write_bytes(f"{base} {head}\n".encode("ascii"))

        def state():
            return {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

        before = state()
        result = self.snapshot(base, head, GIT_GRAFT_FILE=str(inherited))
        patch = self.snapshot(base, head, "--patch")
        self.assertEqual(before, state())
        for run in (result, patch):
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertNotIn(b"base-only.txt", run.stdout)
            self.assertEqual(run.stderr, b"")
        inventory = json.loads(result.stdout)
        self.assertEqual(inventory["merge_base"], shared)
        self.assertEqual(inventory["file_count"], 1)
        self.assertEqual(inventory["changes"][0]["new_path"], "change.txt")
        self.assertIn(b"+proposal", patch.stdout)

    def test_repo_wins_over_an_inherited_checkout_and_object_store(self):
        base = self.commit([])
        head = self.commit([("100644", self.blob(b"new\n"), "file.txt")], base)
        other = self.root / "empty"
        inherited = {
            "GIT_DIR": str(other / ".git"),
            "GIT_COMMON_DIR": str(other / ".git"),
            "GIT_WORK_TREE": str(other),
            "GIT_OBJECT_DIRECTORY": str(other),
            "GIT_ATTR_SOURCE": "not-a-commit",
        }
        result = self.snapshot(base, head, **inherited)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["file_count"], 1)

        # Do not accidentally read a completely different repository if the
        # requested directory is empty and a caller supplied the correct IDs.
        args = [sys.executable, "-I", str(SCRIPT), "--repo", str(other), base, head]
        env = {**self.env, "GIT_DIR": str(self.repo / ".git"), "GIT_WORK_TREE": str(self.repo),
               "GIT_CEILING_DIRECTORIES": str(self.root)}
        redirected = subprocess.run(args, env=env, capture_output=True)
        self.assertNotEqual(redirected.returncode, 0)
        self.assertFalse(redirected.stdout)

    def test_sparse_checkout_sha256_includes_missing_paths_without_writes(self):
        self.repo = self.root / "sparse"
        self.repo.mkdir()
        self.git("init", "-q", "--object-format=sha256", "--template=")
        self.git("config", "core.autocrlf", "false")
        for name in ("visible", "excluded"):
            (self.repo / name).mkdir()
            (self.repo / name / "file.txt").write_bytes(b"original\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        base = self.git("rev-parse", "HEAD")
        for name in ("visible", "excluded"):
            (self.repo / name / "file.txt").write_bytes(name.encode() + b"\n")
        self.git("add", ".")
        self.git("commit", "-qm", "head")
        head = self.git("rev-parse", "HEAD")
        self.assertEqual(len(head), 64)
        self.git("sparse-checkout", "set", "--cone", "--sparse-index", "visible")

        def state():
            return {file: file.read_bytes() for file in self.repo.rglob("*") if file.is_file()}

        self.assertFalse((self.repo / "excluded" / "file.txt").exists())
        before = state()
        result = self.snapshot(base, head)
        self.assertEqual(result.returncode, 0, result.stderr)
        changes = json.loads(result.stdout)["changes"]
        self.assertEqual([row["new_path"] for row in changes], ["excluded/file.txt", "visible/file.txt"])
        patch = self.snapshot(base, head, "--patch")
        self.assertEqual(patch.returncode, 0, patch.stderr)
        self.assertIn(b"+excluded", patch.stdout)
        self.assertIn(b"+visible", patch.stdout)
        self.assertEqual(state(), before)

    def test_attributes_and_patch_context_follow_the_pinned_comparison(self):
        base = self.commit([("100644", self.blob(b"start\nold\nend\n"), "data.txt")])
        head = self.commit([
            ("100644", self.blob(b"start\nnew\nend\n"), "data.txt"),
            ("100644", self.blob(b"*.txt -diff\n"), ".gitattributes"),
        ], base)
        (self.repo / ".gitattributes").write_bytes(b"*.txt -diff\n")
        self.git("config", "diff.orderFile", "absent-order-file")
        self.git("config", "diff.context", "0")
        inventory = self.snapshot(base, head, GIT_ATTR_SOURCE=head)
        self.assertEqual(inventory.returncode, 0, inventory.stderr)
        changes = {change["new_path"]: change for change in json.loads(inventory.stdout)["changes"]}
        self.assertFalse(changes["data.txt"]["binary"])
        self.assertEqual(changes["data.txt"]["added_lines"], 1)
        patch = self.snapshot(base, head, "--patch", GIT_ATTR_SOURCE=head, GIT_DIFF_OPTS="-u0")
        self.assertEqual(patch.returncode, 0, patch.stderr)
        self.assertIn(b" start\n-old\n+new\n end", patch.stdout.replace(b"\r\n", b"\n"))

        # A committed baseline attribute remains authoritative once the
        # working copy no longer requests binary treatment.
        (self.repo / ".gitattributes").write_bytes(b"*.txt diff\n")
        later = self.commit([("100644", self.blob(b"later\n"), "data.txt")], head)
        result = self.snapshot(head, later)
        self.assertEqual(result.returncode, 0, result.stderr)
        changes = {change["new_path"]: change for change in json.loads(result.stdout)["changes"]}
        self.assertTrue(changes["data.txt"]["binary"])

    def test_mirror_and_checkout_share_line_counts_patch_and_gitlinks(self):
        def revision(first, last, move, link, parent=None):
            body = first + b"\n\n" + b"line\n" * 10 + last + b"\n"
            entries = (
                f"100644 blob {self.blob(body)}\tcontext.txt\n"
                f"100644 blob {self.blob(move)}\tmove.txt\n"
                f"160000 commit {link}\tpart\n"
            )
            tree = self.git("mktree", "--missing", data=entries.encode("ascii"))
            parents = ("-p", parent) if parent else ()
            return self.git("commit-tree", tree, *parents, "-m", "mirror")

        old_link, new_link = "1" * 40, "2" * 40
        base = revision(b"first", b"last", b"a\na\na\nb\n", old_link)
        head = revision(b"new", b"end", b"b\na\na\na\n", new_link, base)
        self.git("update-ref", "HEAD", head)
        self.git("read-tree", "HEAD")
        (self.repo / "move.txt").write_bytes(b"unrelated local edit\n")
        mirror = self.root / "mirror.git"
        self.git("clone", "--mirror", "--no-hardlinks", "--template=", "-q", str(self.repo), str(mirror))

        def files():
            return {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

        def inspect(*args):
            result = self.snapshot(base, head, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b"")
            return result.stdout

        before = files()
        inventory = inspect()
        patch = inspect("--patch")
        self.assertEqual(files(), before)
        rows = {item["new_path"]: item for item in json.loads(inventory)["changes"]}
        self.assertEqual((rows["move.txt"]["added_lines"], rows["move.txt"]["deleted_lines"]), (1, 1))
        self.assertEqual((rows["part"]["old_oid"], rows["part"]["new_oid"]), (old_link, new_link))
        self.assertIn(f"-Subproject commit {old_link}".encode("ascii"), patch)
        self.assertIn(f"+Subproject commit {new_link}".encode("ascii"), patch)
        self.assertIn(b"+new\n \n line", patch.replace(b"\r\n", b"\n"))
        for repo, algorithm in [(self.repo, "histogram"), (mirror, "patience")]:
            self.repo = repo
            for key, value in [("algorithm", algorithm), ("interHunkContext", "20"),
                               ("suppressBlankEmpty", "true"), ("submodule", "diff"),
                               ("ignoreSubmodules", "all")]:
                self.git("config", "diff." + key, value)
            before = files()
            with self.subTest(repo=repo.name, view="inventory"):
                self.assertEqual(inspect(), inventory)
            with self.subTest(repo=repo.name, view="patch"):
                self.assertEqual(inspect("--patch"), patch)
            self.assertEqual(files(), before)

    def test_missing_changed_blob_fails_without_fetching(self):
        old_blob = self.blob(b"first\n")
        new_blob = self.blob(b"second\n")
        missing_blob = self.git("hash-object", "--stdin", data=b"never stored\n")
        base = self.commit([
            ("100644", old_blob, "a-valid.txt"),
            ("100644", old_blob, "z-missing.txt"),
        ])
        head = self.commit([
            ("100644", new_blob, "a-valid.txt"),
            ("100644", missing_blob, "z-missing.txt"),
        ], base)
        self.git("config", "remote.promised.promisor", "true")
        self.git("config", "remote.promised.url", str(self.root / "absent-remote"))
        for index, args in enumerate(((), ("--patch",))):
            with self.subTest(args=args):
                trace_path = self.root / f"trace-{index}.jsonl"
                result = self.snapshot(base, head, *args, GIT_TRACE2_EVENT=str(trace_path))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"snapshot:", result.stderr)
                self.assertIn(missing_blob.encode("ascii"), result.stderr)
                if not args:
                    self.assertEqual(result.stdout, b"")
                trace = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]
                self.assertTrue(trace)
                for event in trace:
                    if event.get("event") in {"start", "child_start"}:
                        self.assertNotIn("fetch", event["argv"])

    def test_binary_attributes_cannot_hide_missing_blobs(self):
        attrs = ("100644", self.blob(b"* -diff\n"), ".gitattributes")
        missing = self.git("hash-object", "--stdin", data=b"missing executable body\n")
        present = self.blob(b"available body\n")
        base = self.commit([attrs, ("100644", missing, "old")])
        available = self.commit([attrs, ("100644", present, "old")])
        for start, mode, oid, name in [
            (base, "100755", missing, "old"),
            (base, "100644", missing, "new"),
            (base, "100644", present, "old"),
            (available, "100644", missing, "old"),
        ]:
            head = self.commit([attrs, (mode, oid, name)], start)
            for args in ((), ("--patch",)):
                with self.subTest(start=start, head=head, args=args):
                    result = self.snapshot(start, head, *args)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(missing.encode("ascii"), result.stderr)

    def test_inventory_and_patch_include_delete_and_file_type_change(self):
        base = self.commit([
            ("100644", self.blob(b"remove these\ntwo lines\n"), "deleted.txt"),
            ("100644", self.blob(b"regular file\n"), "type.txt"),
        ])
        head = self.commit([("120000", self.blob(b"link-target"), "type.txt")], base)
        result = self.snapshot(base, head)
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory = json.loads(result.stdout)
        self.assertEqual(inventory["file_count"], 2)
        self.assertEqual(inventory["status_counts"], {"D": 1, "T": 1})
        changes = {change["old_path"]: change for change in inventory["changes"]}
        deleted = changes["deleted.txt"]
        self.assertIsNone(deleted["new_path"])
        self.assertIsNone(deleted["new_mode"])
        self.assertEqual((deleted["added_lines"], deleted["deleted_lines"]), (0, 2))
        changed = changes["type.txt"]
        self.assertEqual(changed["new_path"], "type.txt")
        self.assertEqual((changed["old_mode"], changed["new_mode"]), ("100644", "120000"))
        self.assertEqual((changed["added_lines"], changed["deleted_lines"]), (1, 1))
        patch = self.snapshot(base, head, "--patch")
        self.assertEqual(patch.returncode, 0, patch.stderr)
        for fragment in (b"-remove these", b"-regular file", b"new file mode 120000", b"+link-target"):
            self.assertIn(fragment, patch.stdout)

    def test_raw_paths_retain_exact_bytes_and_object_ids_without_checkout(self):
        def commit_bytes(entries, parent=None):
            data = b"".join(b"100644 blob " + oid.encode("ascii") + b"\t" + path + b"\0"
                            for path, oid in entries.items())
            tree = self.git("mktree", "-z", data=data)
            return self.git("commit-tree", tree, *(("-p", parent) if parent else ()), "-m", "paths")

        def path_bytes(path):
            if isinstance(path, str):
                return path.encode("utf-8")
            return bytes.fromhex(path["bytes_hex"])

        # Use Git objects only. Some of these paths cannot exist in a Windows checkout.
        names = [b"\tspace and\nnewline ", b'quote"file', b"--option", b"raw-\\xff",
                 b"raw-\xff", b"raw-\xfe", b"raw-\xed\xa0\x80", b"raw-\xef\xbf\xbd",
                 b"case", b"Case", "café".encode(), "cafe\u0301".encode()]
        before = {name: self.blob(b"before\n" + str(i).encode()) for i, name in enumerate(names)}
        after = {name: self.blob(b"after\n" + str(i).encode()) for i, name in enumerate(names)}
        before[b"old-\xff"] = after[b"new-\xfe"] = self.blob(b"rename this file\n")
        base = commit_bytes(before)
        head = commit_bytes(after, base)
        saved = {p: p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        result = self.snapshot(base, head)
        self.assertEqual(result.returncode, 0, result.stderr)
        changes = json.loads(result.stdout)["changes"]
        json.dumps(changes, ensure_ascii=False).encode("utf-8")
        self.assertEqual(len(changes), len(names) + 1)
        for side, expected in (("old", before), ("new", after)):
            observed = {path_bytes(row[side + "_path"]): row[side + "_oid"] for row in changes}
            self.assertEqual(observed, expected)
        rename, = [row for row in changes if row["status"] == "R"]
        self.assertEqual(path_bytes(rename["old_path"]), b"old-\xff")
        self.assertEqual(path_bytes(rename["new_path"]), b"new-\xfe")
        self.assertEqual(rename["similarity"], 100)
        patch = self.snapshot(base, head, "--patch")
        self.assertEqual(patch.returncode, 0, patch.stderr)
        self.assertIn(b'from "old-\\377"', patch.stdout)
        self.assertIn(b'to "new-\\376"', patch.stdout)
        self.assertEqual(patch.stdout.count(b"diff --git "), len(changes))
        self.assertEqual(saved, {p: p.read_bytes() for p in self.repo.rglob("*") if p.is_file()})


if __name__ == "__main__":
    unittest.main()
