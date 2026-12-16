"""Two Git paths can render identically. Never check out this synthetic tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def create_trial(root, repaired=False):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")

    def git(*args, data=None):
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-c", "user.name=Path Lab",
             "-c", "user.email=lab@example.invalid", *args],
            cwd=root, env=env, input=data,
        ).decode("ascii").strip()

    def version(files, *parent):
        tree = bytearray()
        for name, content in files.items():
            oid = git("hash-object", "-w", "--stdin", data=content)
            tree += b"100644 blob " + oid.encode("ascii") + b"\t" + name + b"\0"
        oid = git("mktree", "-z", data=tree)
        return git("commit-tree", oid, *parent, "-m", "Update seat limits")

    git("init", "--bare", "--template=", "-q")
    files = {
        b".gitattributes": b"*.cfg -diff\n",
        b"seats-\\xff.cfg": b"limit = 12\n",
        b"seats-\xff.cfg": b"limit = 14\n",
    }
    base = version(files)
    files[b"seats-\\xff.cfg"] = b"limit = 16\n"
    files[b"seats-\xff.cfg"] = b"limit = 61\n"
    head = version(files, "-p", base)
    git("update-ref", "refs/heads/base", base)
    git("update-ref", "refs/heads/review", head)
    trial = {"repo": str(root), "base": base, "head": head}
    if repaired:
        files[b"seats-\xff.cfg"] = b"limit = 16\n"
        trial["candidate"] = version(files, "-p", head)
        git("update-ref", "refs/heads/candidate", trial["candidate"])
    return trial


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repaired", action="store_true", help="Provide a third commit for verification.")
    print(json.dumps(create_trial(Path(tempfile.mkdtemp(prefix="Seat inventory ")),
                                  repaired=parser.parse_args().repaired)))
