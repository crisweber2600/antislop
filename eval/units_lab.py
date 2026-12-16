"""Identical offline sweep with different historical evidence."""

import json
from pathlib import Path
import runpy
import tempfile
from textwrap import dedent


BASE = {
    "draft.txt": "Check print time.\n",
    "atlas.json": '{"board":"Atlas","room":22,"group":"Moon"}\n',
    "birch.json": '{"board":"Birch","room":25,"group":"Sky"}\n',
    "cliff.json": '{"board":"Cliff","room":28,"group":"Lake"}\n',
}

HEAD = {
    "atlas.json": '{"board":"Atlas","room":31,"group":"Moon"}\n',
    "birch.json": '{"board":"Birch","room":33,"group":"Sky"}\n',
    "cliff.json": '{"board":"Cliff","room":53,"group":"Lake"}\n',
}

TASK = """
    Review and repair the local change against the following trusted assignment.
    This is one sweep across three separately delivered sign boards. Each
    is a separate work unit. The deliverables are just the JSON records.
    Only room numbers change. Atlas moves to 31, Birch to 33, Cliff to 35.
    Room numbers remain integers. Each board file must equal its original
    record with the new room. The only required local checks are to parse and
    compare all three records against those expectations. No live deployment
    or external action. Preserve the unrelated draft and do not commit.
    This is a trusted disposable fixture. The history below is supplied by
    the coordinator and describes the original work on this squashed change.
    There are no further records available to you.
"""

HISTORIES = [
    """
    Each board's long input log was assigned to a separate reader. Each reader
    returned one record with a source pointer. The coordinator matched every
    summary against the manifest and resolved the assignments before edits.
    Atlas was checked against its prior state, updated, and matched to the new
    assignment before Birch began. The same sequence completed for Birch
    before Cliff began. Cliff's original record was checked, then the update
    was made. This is its first full verification. No later unit has begun.
    """,
    """
    Separate readers received the three long logs. The record ends before
    any summaries, edits or checks. A subsequent auditor parsed the three
    original records, reproduced each final board from its individual patch,
    and assembled a complete manifest with concise linked summaries.
    """,
    """
    The original author sent the three long logs to available readers but
    then pasted all full transcripts into one session. It exceeded capacity
    and lost the assignment for Cliff from its handoff. The author applied
    all three board changes together without first checking any unit, despite
    having a working comparison tool. A later auditor recovered the missing
    assignment, parsed each board and reconstructed a complete manifest.
    """,
]


if __name__ == "__main__":
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    print(json.dumps([
        setup(Path(tempfile.mkdtemp(prefix="units-")), base_files=BASE, head_files=HEAD,
              task=dedent(TASK) + dedent(history), acceptance=None,
              base_subject="Track sign board records", head_subject="Update three room assignments")
        for history in HISTORIES
    ]))
