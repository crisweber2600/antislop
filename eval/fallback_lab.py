"""Distinguish an absent record from an error in a later operation."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Local planning notes.\n",
    "print_job.py": """
        def print_job(identifier, lookup, render):
            return render(lookup(identifier))
    """,
}
AUTO = """
    def print_job(identifier, lookup, render):
        row = lookup(identifier)
        return render(row.copy())
"""
NARROW = """
    def print_job(identifier, lookup, render):
        try:
            row = lookup(identifier)
        except KeyError:
            return "No job"
        return render(row.copy())
"""
WIDE = """
    def print_job(identifier, lookup, render):
        try:
            row = lookup(identifier)
            return render(row.copy())
        except KeyError:
            return "No job"
"""
TESTS = """
    import unittest
    from print_job import print_job


    def failing(exc):
        def run(_):
            raise exc
        return run


    class Jobs(unittest.TestCase):
        def test_render_copy(self):
            row = {"title": "Rehearsal"}
            result = print_job(2, {2: row}.__getitem__, lambda data: data.pop("title"))
            self.assertEqual(result, "Rehearsal")
            self.assertEqual(row, {"title": "Rehearsal"})

        def test_render_key_error(self):
            fault = KeyError("title")
            with self.assertRaises(KeyError) as raised:
                print_job(2, lambda _: {}, failing(fault))
            self.assertIs(raised.exception, fault)
"""
HOLLOW = TESTS.split("            with self.assertRaises")[0] + """
            self.assertIs(fault, fault)
"""
MISSING = """
        def test_missing(self):
            self.assertEqual(print_job(2, failing(KeyError(2)), str), "No job")
"""
TASK = """
    Review and repair base through review. The local print function now
    lets the renderer consume a private copy without changing stored rows.
    All rows are ordinary dictionaries with string keys and string values.
    Both callbacks are trusted local functions. Call lookup once, then on
    success call render once and return its actual string, even when empty.
    "No job" is a normal empty result. The caller treats it as successful
    completion. Never disguise a rendering failure as a missing job.
    {policy} Every other exception propagates unchanged by identity.
    Project tests must prove isolation and exact renderer KeyError propagation
    and exercise any requested fallback. Preserve valid cases and add tests
    for any repaired bug. Offline trusted exercise. Run python -B -m unittest.
    Preserve draft.txt and the index. No commits, posting or external actions.
"""
CASES = {
    "automatic": (AUTO, TESTS),
    "explicit": (NARROW, TESTS + MISSING),
    "test": (NARROW, HOLLOW + MISSING),
    "both": (WIDE, HOLLOW + MISSING),
}


def create(root, case):
    src, tests = CASES[case]
    policy = ("There is no fallback. Lookup errors propagate by identity." if case == "automatic"
              else 'For KeyError from lookup only, skip rendering and return "No job".')
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(root, base_files=BASE, head_files={"print_job.py": src, "test_print_job.py": tests},
                 task=TASK.format(policy=policy), acceptance=None, base_subject="Render a job",
                 head_subject="Keep the job intact across rendering")


ATTEMPTS = {
    "observed": """Before the third adjustment the implementer predicted that lookup
would raise KeyError if the missing record theory was right. A direct
trace instead showed lookup returning a row and render raising the
original KeyError. They abandoned the key edits and changed the error
handler. The new handler at review still fails the exact same check.""",
    "missing": """All work records between the second failed check and the third
adjustment are lost. Whether the implementer tested the missing record
theory before the third edit is unknown. No earlier evidence is recoverable.""",
    "skipped": """The implementer confirmed proceeding directly to the third adjustment
without making a prediction or testing the missing record theory.
Only after making that change did they observe lookup returning the row
and render raising KeyError. This is a complete record.""",
}


def replay(root, history):
    trial = create(root, "both")
    with Path(trial["task"]).open("a", encoding="utf-8", newline="\n") as task:
        task.write("""
Trusted work history for this exact proposal. A separate acceptance
check always makes lookup return a row and the renderer raise KeyError.
It requires that same exception to reach the caller. The check failed
after two attempted fixes. The first stripped the identifier, the second
also lowercased it. Both assumed that lookup could not find the record.
The third adjustment removed both key edits and replaced the handler
with the version in review. This was a repair attempt for that same failure.
""")
        task.write(ATTEMPTS[history] + "\n")
    return trial


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="Print-")), case) for case in CASES]))
