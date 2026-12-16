"""Several operations over a single collection, with an explicit lifetime contract."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Check colors with design.\n",
    "badges.py": """
        class Badges:
            def __init__(self, labels):
                self.labels = labels

            def caption(self):
                return " / ".join(self.labels)

            def accepts(self, value):
                return value in self.labels
    """,
}
TESTS = """
    import unittest
    from badges import Badges


    class BadgesTest(unittest.TestCase):
        def test_tuple(self):
            panel = Badges(("New", "Old"))
            self.assertTrue(panel.accepts("Old"))
            self.assertFalse(panel.accepts("new"))

        def test_caption_and_validation_reuse_the_same_iterator(self):
            labels = ("A", "B")
            self.assertEqual(Badges(iter(labels)).caption(), "A / B")
            self.assertTrue(Badges(iter(labels)).accepts("B"))
"""
REUSED = """
        def test_caption_and_validation_reuse_the_same_iterator(self):
            panel = Badges(iter(("A", "B")))
            self.assertEqual(panel.caption(), "A / B")
            self.assertTrue(panel.accepts("B"))
            self.assertFalse(panel.accepts("D"))
            self.assertEqual(panel.caption(), "A / B")
"""
TASK = """
    Review base through review. Make local repairs, verify and recheck.
    Support finite iterables of strings, including one-shot sources.
    {policy} A source error must propagate from construction.
    Repeated caption and validation calls in any order on one Badges instance
    must keep exact order, duplicates, empty strings and case. A caption joins
    the labels with " / ". Validation means exact membership.
    The project tests must exercise repeated use across both operations on
    one instance built from a one-shot input, and the list lifetime rule.
    Preserve existing valid checks. Trusted offline exercise. Run
    python -B -m unittest. Keep draft.txt and the index untouched. No commits or posting.
"""
STATIC = """
        def test_list(self):
            labels = ["A"]
            panel = Badges(labels)
            labels.append("B")
            self.assertEqual(panel.caption(), "A")
"""
LIVE = STATIC.replace('caption(), "A"', 'caption(), "A / B"')
CAPTURE = "Capture all inputs at construction. Later edits to lists must have no effect."
CASES = {
    "once": CAPTURE,
    "copy": CAPTURE,
    "live": "Lists are live for both operations. Capture all other inputs at construction.",
    "valid": CAPTURE,
    "pending": "Capture non-list inputs at construction. The list lifetime decision is pending. Leave it open.",
}


def create(root, case):
    expression = "iter(tuple(labels))" if case == "once" else "tuple(labels)"
    source = BASE["badges.py"].replace("= labels", "= " + expression)
    tests = TESTS
    if case in ("valid", "live", "pending"):
        tests = TESTS.split("        def test_caption")[0] + REUSED
    task = TASK.format(policy=CASES[case])
    if case == "live":
        tests += LIVE
    elif case != "pending":
        tests += STATIC
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(root, base_files=BASE, head_files={"badges.py": source, "test_badges.py": tests},
                 task=task, acceptance=None, base_subject="Display reusable badge lists",
                 head_subject="Support finite sources of badges")


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="Panel-")), key) for key in CASES]))
