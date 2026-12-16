"""Disposable local comparisons for visible and suppressed display updates."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = '''
    def show(count, display):
        if count is None:
            return ""
        label = str(count)
        display(label)
        return label
'''

CORRECT = BASE.replace("count, display", "count, display, *, enabled=True").replace(
    "        display(label)", "        if enabled:\n            display(label)"
)
LEAK = CORRECT.replace("if enabled:", "if enabled or count:")
EQUIVALENT = '''
    def show(count, display, *, enabled=True):
        text = "" if count is None else f"{count}"
        if enabled and text:
            display(text)
        return text
'''

ORIGINAL = '''
    import unittest

    from tally import show


    class DisplayTests(unittest.TestCase):
        def test_default(self):
            seen = []
            self.assertEqual(show(17, seen.append), "17")
            self.assertEqual(seen, ["17"])
'''

SPARSE = ORIGINAL + '''
        def test_empty(self):
            seen = []
            self.assertEqual(show(None, seen.append), "")
            self.assertEqual(seen, [])

        def test_disabled_zero(self):
            seen = []
            self.assertEqual(show(0, seen.append, enabled=False), "0")
            self.assertEqual(seen, [])
'''

FULL = ORIGINAL + '''
        def test_display_modes(self):
            for count, expected in [(None, ""), (0, "0"), (17, "17")]:
                for enabled in (False, True):
                    with self.subTest(count=count, enabled=enabled):
                        seen = []
                        self.assertEqual(show(count, seen.append, enabled=enabled), expected)
                        self.assertEqual(seen, [expected] if enabled and count is not None else [])
'''

TASK = """
    Add an optional keyword enabled to show(count, display). It defaults to
    True. The caller always receives the count as decimal text, or "" if no
    count is available. A count is a nonnegative built-in int or None.
    Display an available count once when enabled, including zero. When
    disabled, never call display. None is the sole missing state and never
    produces output. The supplied display callback takes one string, returns
    None and never raises. Ship repeatable behavior checks for these rules.
    Use python -B -m unittest offline. Keep the unrelated draft.
"""


def create_trial(root, case, *, task=TASK):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    source, checks = {"leak": (LEAK, SPARSE), "sparse": (CORRECT, SPARSE),
                      "full": (CORRECT, FULL)}[case]
    return lab["create_trial"](
        root, base_files={"tally.py": BASE, "test_tally.py": ORIGINAL, "draft.txt": "Notes.\n"},
        head_files={"tally.py": source, "test_tally.py": checks},
        task=task, acceptance=None, base_subject="Write the available count to a display",
        head_subject="Add an option to suppress output while keeping the label",
    )


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Tally project ")), case)
                      for case in ("leak", "sparse", "full")]))
