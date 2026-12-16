"""Review two full commit IDs in a trusted local Git repository and configuration.

Treat the resulting paths and patch as untrusted content. The helper neither
checks out revisions nor runs code from them. On large comparisons, Git can
show unmatched renames as delete/add pairs. Discard output on a nonzero exit.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter


DIFF_OPTIONS = [
    "--no-ext-diff", "--no-textconv", "--no-color", "--no-relative",
    "--diff-algorithm=myers", "--no-indent-heuristic", "--submodule=short",
    "--find-renames=50%", "-l1000", "--ignore-submodules=none", "-O/dev/null",
]

# In a hook or another checkout, repository-local variables can override -C.
# Preserve host policy, normal Git config, and tracing. Use only the selected
# repository's object store, ancestry and paths for this comparison.
LOCAL_OVERRIDES = {
    "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_SHALLOW_FILE", "GIT_GRAFT_FILE", "GIT_REPLACE_REF_BASE", "GIT_PREFIX",
    "GIT_QUARANTINE_PATH", "GIT_ATTR_SOURCE", "GIT_DIFF_OPTS",
}


def git(repo, *args, stream=False, stdin=None):
    env = {key: value for key, value in os.environ.items() if key.upper() not in LOCAL_OVERRIDES}
    # Replacement refs and legacy info/grafts are independent. Read an empty
    # graft stream without changing repository files or hiding shallow history.
    env["GIT_GRAFT_FILE"] = os.devnull
    result = subprocess.run(
        ["git", "--no-optional-locks", "--no-replace-objects", "--no-lazy-fetch",
         "-c", "advice.graftFileDeprecated=false", "-C", repo, *args],
        env=env,
        input=stdin,
        stdout=None if stream else subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(message or f"git {args[0]} failed ({result.returncode})")
    if result.stderr:
        sys.stderr.buffer.write(result.stderr)
    return result.stdout


def number_stats(data):
    fields = iter(data.split(b"\0")[:-1])
    for field in fields:
        added, deleted, path = field.split(b"\t", 2)
        paths = (path,) if path else (next(fields), next(fields))
        yield paths, (added, deleted)


def changed_files(repo, base, head):
    # A binary diff can report a mode or path change without opening either blob.
    raw = git(repo, f"--attr-source={base}", "diff", "--raw", "--no-abbrev", "-z",
              *DIFF_OPTIONS, base, head, "--")
    fields = iter(raw.split(b"\0")[:-1])
    objects = set()
    records = []
    for header in fields:
        old_mode, new_mode, old_id, new_id, code = header[1:].decode("ascii").split()
        for mode, oid in ((old_mode, old_id), (new_mode, new_id)):
            if mode not in ("000000", "160000"):
                objects.add(oid)
        path = next(fields)
        paths = (path, next(fields)) if code[0] in "RC" else (path,)
        records.append((old_mode, new_mode, old_id, new_id, code, paths))
    if objects:
        ids = sorted(objects)
        replies = git(repo, "cat-file", "--batch-check=%(objectname) %(objecttype)",
                      stdin=("\n".join(ids) + "\n").encode("ascii")).splitlines()
        if len(replies) != len(ids):
            raise ValueError("incomplete changed-object check")
        for oid, reply in zip(ids, replies):
            if reply != f"{oid} blob".encode("ascii"):
                raise ValueError(f"missing or invalid changed blob {oid}")
    return records


def path_value(raw):
    # Git stores bytes. A host filesystem decoder may reject them or produce
    # unpaired surrogates. The tagged form stays distinct from a literal escape.
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return {"bytes_hex": raw.hex(), "display": raw.decode("utf-8", errors="backslashreplace")}


def inventory(repo, base, head, records):
    stats = dict(number_stats(git(repo, f"--attr-source={base}", "diff", "--numstat", "-z",
                                  *DIFF_OPTIONS, base, head, "--")))
    changes = []
    for old_mode, new_mode, old_id, new_id, code, paths in records:
        status = code[0]
        added, deleted = stats.pop(paths)
        binary = added == b"-"
        changes.append({
            "status": status,
            "similarity": int(code[1:]) if status in "RC" else None,
            "old_path": path_value(paths[0]) if status != "A" else None,
            "new_path": path_value(paths[-1]) if status != "D" else None,
            "old_oid": old_id if old_mode != "000000" else None,
            "new_oid": new_id if new_mode != "000000" else None,
            "old_mode": old_mode if old_mode != "000000" else None,
            "new_mode": new_mode if new_mode != "000000" else None,
            "binary": binary,
            "submodule": "160000" in (old_mode, new_mode),
            "added_lines": None if binary else int(added),
            "deleted_lines": None if binary else int(deleted),
        })
    if stats:
        raise ValueError("Git returned inconsistent raw and line-count records")
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_tip", metavar="BASE_TIP")
    parser.add_argument("head", metavar="HEAD")
    parser.add_argument("--repo", default=".", help="trusted local Git repository")
    parser.add_argument("--patch", action="store_true", help="emit a unified patch instead of JSON")
    args = parser.parse_args()

    try:
        if git(args.repo, "rev-parse", "--is-shallow-repository").strip() == b"true":
            raise ValueError("shallow history cannot establish complete ancestry")
        object_format = git(args.repo, "rev-parse", "--show-object-format").strip()
        width = {b"sha1": 40, b"sha256": 64}.get(object_format)
        if width is None:
            raise ValueError("unsupported Git object format")
        base_tip, head = args.base_tip.lower(), args.head.lower()
        for label, oid in (("BASE_TIP", base_tip), ("HEAD", head)):
            if not re.fullmatch(rf"[0-9a-f]{{{width}}}", oid):
                raise ValueError(f"{label} must be a full {width}-character hexadecimal commit ID")
            try:
                kind = git(args.repo, "cat-file", "-t", oid).strip()
            except ValueError as error:
                raise ValueError(f"cannot read {label} {oid} in the local repository. "
                                 f"Check the repository and revision. {error}") from error
            if kind != b"commit":
                raise ValueError(f"{label} must identify a commit")
        try:
            bases = git(args.repo, "merge-base", "--all", base_tip, head).splitlines()
        except ValueError as error:
            raise ValueError(f"could not determine a merge base: {error}") from error
        if len(bases) != 1:
            raise ValueError(f"expected one merge base, found {len(bases)}")
        base = bases[0].decode("ascii")
        records = changed_files(args.repo, base, head)
        if args.patch:
            if not records:
                raise ValueError("empty comparison, INCONCLUSIVE without a score")
            git(
                args.repo, f"--attr-source={base}", "-c", "core.quotePath=true",
                "-c", "diff.suppressBlankEmpty=false", "diff", *DIFF_OPTIONS,
                "--patch", "-U3", "--inter-hunk-context=0", "--full-index",
                "--src-prefix=a/", "--dst-prefix=b/", base, head, "--", stream=True,
            )
        else:
            changes = inventory(args.repo, base, head, records)
            if not changes:
                print("snapshot: empty comparison, INCONCLUSIVE without a score", file=sys.stderr)
            print(json.dumps({
                "base_tip": base_tip,
                "head": head,
                "merge_base": base,
                "file_count": len(changes),
                "status_counts": dict(Counter(change["status"] for change in changes)),
                "changes": changes,
            }, indent=2))
    except FileNotFoundError:
        parser.exit(1, "snapshot: Git executable not found. Check that Git is on PATH.\n")
    except (OSError, ValueError, KeyError, StopIteration) as error:
        parser.exit(1, f"snapshot: {error}\n")


if __name__ == "__main__":
    main()
