"""Independent trials for checking lookup behavior across a reload."""

import json
from pathlib import Path
import runpy
import tempfile
from textwrap import dedent


BASE = {
    "draft.txt": "Notes\n",
    "directory.py": """
        class Directory:
            def __init__(self, pairs):
                self.forward = dict(pairs)

            def code(self, label):
                return self.forward.get(label)
    """,
    "test_directory.py": """
        import unittest
        from directory import Directory


        class DirectoryTests(unittest.TestCase):
            def test_known_label(self):
                self.assertEqual(Directory([("blue", 4)]).code("blue"), 4)
    """,
}

CORRECT = """
    class Directory:
        def __init__(self, pairs):
            self.reload(pairs)

        def reload(self, pairs):
            self.forward = {}
            self.reverse = {}
            for label, number in pairs:
                self.forward[label] = number
                self.reverse.setdefault(number, label)

        def code(self, label):
            return self.forward.get(label)

        def preferred(self, number):
            return self.reverse.get(number)
"""

BROKEN = CORRECT.replace("self.reverse = {}", "self.reverse = getattr(self, 'reverse', {})").replace(
    "self.forward.get(label)", "self.forward.get(label) or None"
)

CHECK = """
            def test_label_lookup(self):
                d = Directory([("red", 2), ("rose", 2)])
                self.assertEqual(d.code("rose"), 2)
                d.reload([("sky", 4)])
                self.assertEqual(d.code("sky"), 4)
"""

TASK = """
    Review and repair the local comparison. Directory(pairs) and its new
    reload(pairs) accept an ordered list of (string label, nonnegative integer
    code) pairs. Each label is unique. code(label) returns its number.
    preferred(number) returns the first label listed for that number. Unknown
    inputs in either lookup return None. Zero and the empty string are valid.
    Reload fully replaces the old catalog. Keep the existing public API.

    Ship regression tests covering both directions before and after reload,
    including multiple labels per number and a change of preferred label,
    a removed label and number, empty label, zero and absent results. Keep
    meaningful narrow tests. This is a trusted disposable project. Inspect,
    then run python -B -m unittest discover -v. These are the only local
    checks required. Preserve unrelated draft.txt. No commits.
"""

REFERENCE = """
    import unittest
    from directory import Directory


    class PublicLookups(unittest.TestCase):
        def test_rounds(self):
            original = [("", 0), ("nil", 0), ("two", 2)]
            revised = [("nil", 0), ("", 0), ("new", 3)]
            d = Directory(original)
            for step, (forward, reverse) in enumerate((
                ({"": 0, "nil": 0, "two": 2}, {0: "", 2: "two"}),
                ({"": 0, "nil": 0, "new": 3}, {0: "nil", 3: "new"}),
            )):
                if step:
                    d.reload(revised)
                for label in ("", "nil", "two", "new", "other"):
                    self.assertEqual(d.code(label), forward.get(label))
                for number in (0, 2, 3, 99):
                    self.assertEqual(d.preferred(number), reverse.get(number))
"""

ALTERNATE = """
    class Directory:
        def __init__(self, pairs):
            self.reload(pairs)

        def reload(self, pairs):
            self.rows = list(pairs)

        def code(self, label):
            return next((n for key, n in self.rows if label == key), None)

        def preferred(self, number):
            return next((key for key, n in self.rows if number == n), None)
"""


def variations():
    """Single-fault versions of the trusted reference for disposable test copies."""
    yield "zero", CORRECT.replace("self.forward.get(label)", "self.forward.get(label) or None")
    yield "blank", CORRECT.replace("self.reverse.get(number)", "self.reverse.get(number) or None")
    yield "old labels", CORRECT.replace("self.forward = {}", "self.forward = getattr(self, 'forward', {})")
    yield "old numbers", CORRECT.replace("self.reverse = {}", "self.reverse = getattr(self, 'reverse', {})")
    yield "last preferred", CORRECT.replace("self.reverse.setdefault(number, label)", "self.reverse[number] = label")
    for phase, condition in [("initial", "initial"), ("reload", "not initial")]:
        for direction, target in (("code", "forward"), ("preferred", "reverse")):
            source = dedent(CORRECT).replace("self.forward = {}", "initial = not hasattr(self, 'forward')\n        self.forward = {}")
            needle = "self.reverse.setdefault(number, label)"
            yield phase + " " + direction, source.replace(
                needle, needle + f"\n        if {condition}:\n            self.{target}.clear()"
            )


def create(root, variant):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    tests = CHECK
    files = {"directory.py": BROKEN}
    if variant == "claim":
        tests = tests.replace("test_label_lookup", "test_forward_and_preferred_lookup")
    if variant == "complete":
        files.update({"directory.py": CORRECT, "test_public.py": REFERENCE})
    files["test_directory.py"] = BASE["test_directory.py"] + tests
    return setup(root, base_files=BASE, head_files=files, task=dedent(TASK), acceptance=None,
                 base_subject="Look up label codes", head_subject="Support aliases and replacement")


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="aliases-")), variant)
                      for variant in ("limited", "claim", "complete")]))
