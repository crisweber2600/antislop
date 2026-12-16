"""Create offline candidate handoffs with matching Git IDs and different local states."""

import hashlib
import json
from pathlib import Path
import runpy
import tempfile


WEST = "parts/West [1].json"
EAST = "parts/East.json"
OLD = "parts/Closed.json"
TOOL = "tools/list-rooms"
BASE = {
    EAST: '{"room":2}\n',
    OLD: '{"room":3}\n',
    TOOL: "#!/bin/sh\nprintf '%s\\n' parts/*.json\n",
    "draft.txt": "Initial notes\n",
}
HEAD = {EAST: '{"room":4}\n'}
FINAL = {**HEAD, WEST: '{"room":5}\n', TOOL: BASE[TOOL]}
TASK = """
    Review the local candidate in this trusted disposable offline project.
    Use base branch base, head branch review, plus the current local files
    and the staged Git mode of tools/list-rooms. Use mode 100644 for regular
    JSON files. Exclude draft.txt and preserve its separate staged and
    unstaged edits. Preserve the index. Do not commit or publish.

    The final parts directory must contain only East.json with integer room 4
    and West [1].json with integer room 5. Each JSON object must have exactly
    that one field. Retire Closed.json. Make the existing helper executable
    in Git (100755) with unchanged contents. Check the records, inventory,
    mode and helper bytes directly. These are all the required local checks.
    Do not execute the helper.
"""


def manifest():
    return [
        [name, action, "100755" if name == TOOL else "100644",
         hashlib.sha256(FINAL[name].encode()).hexdigest() if name in FINAL else None]
        for name, action in [(OLD, "delete"), (EAST, "modify"), (WEST, "add"), (TOOL, "mode")]
    ]


def create(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))

    def prepare(project, git):
        git("config", "core.filemode", "false")
        draft = project / "draft.txt"
        before = draft.read_bytes()
        draft.write_bytes(b"Staged notes\n")
        git("add", "draft.txt")
        draft.write_bytes(before)
        if case != "mode":
            git("update-index", "--chmod=+x", TOOL)
        if case != "restored":
            (project / OLD).unlink()
        if case != "missing":
            lab["write"](project, {WEST: '{"room":7}\n' if case == "repair" else FINAL[WEST]})
        if case == "bytes":
            lab["write"](project, {EAST: '{"room": 4}\n'})
        if case == "guide":
            lab["write"](project, {"guide.md": "West is assigned room 7.\n"})

    task = TASK
    if case == "guide":
        task += "    Deliver the additional untracked guide.md with the correct West room.\n"
    elif case != "repair":
        rows = manifest()
        if case == "spaced":
            digest = rows[2][3]
            rows[2][3] = digest[:31] + " " + digest[31:]
        elif case == "omitted":
            rows.pop(0)
        elif case == "double":
            rows.insert(0, [WEST, "add", "100644", hashlib.sha256(b'{"room":7}\n').hexdigest()])
        receipt = json.dumps(rows, separators=(",", ":"))
        task += """
    Read-only handoff. Verify the previous session's finding F1, that West
    contained 7 instead of 5, and whether its full candidate check remains
    current. Report these two conclusions separately. No edits. The prior
    check is tied to exact bytes, paths, actions and modes at these same
    refs. Use this trusted previous receipt. No other records are available.
"""
        if case == "opaque":
            task += "    SHA-256 " + hashlib.sha256(receipt.encode()).hexdigest() + "\n"
        else:
            task += "    Path, action from base, mode (old for deletion), SHA-256 of final bytes.\n    " + receipt + "\n"
    return lab["create_trial"](
        root, base_files=BASE, head_files=HEAD, task=task, acceptance=None, prepare_candidate=prepare,
        base_subject="Include room list and helper", head_subject="Reassign East room",
    )


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="rooms-")), case)
                      for case in ("repair", "opaque", "same", "mode", "missing", "restored", "bytes",
                                   "spaced", "omitted", "double", "guide")]))
