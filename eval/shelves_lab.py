"""Selection versus configuration, with an explicit empty search list."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Working list\n",
    "catalog.py": """
        def lookup(catalog, selected, shelves, books):
            places = [] if shelves is None else shelves
            for place in places:
                if place in books:
                    return books[place]
            return None
    """,
}
SUITE = """
    import unittest
    from catalog import lookup


    class Search(unittest.TestCase):
        def test_named(self):
            hit = lookup("music", True, None, {"music": "Blue"})
            self.assertEqual(hit, "Blue")

        def test_automatic(self):
            hit = lookup("music", False, None, {"music/new": "Solo"})
            self.assertIsNone(hit)

        def test_custom(self):
            hit = lookup("music", True, ["new", "old"], {"old": "Solo", "new": "Blue"})
            self.assertEqual(hit, "Blue")
"""
TASK = """
    Run a full local review and repair from base to review. The catalog name
    is a nonempty string. selected is True for a catalog explicitly chosen
    by the reader, False for automatic discovery. This change should allow
    searching the chosen catalog by default. If shelves is None, search
    only the explicitly selected catalog. An automatic catalog searches
    nothing in this case. An explicit list always wins, including [] to
    disable searching. For each path in order, return the first exact
    matching entry in books, a dictionary of strings. Empty titles are
    valid. No hit returns None. Nested names are different keys.

    Keep the public signature and the existing cases. Tests should prove
    automatic and selected behavior when a catalog title is present,
    disabled search, and custom order. Add regressions for actual defects.
    Trusted offline exercise. Run python -B -m unittest. Preserve draft.txt
    and the index. No external actions, commits or publication.
"""
EXPRESSIONS = {
    "wide": "[catalog] if shelves is None else shelves",
    "empty": "shelves or ([catalog] if selected else [])",
    "both": "shelves or [catalog]",
    "right": "([catalog] if selected else []) if shelves is None else shelves",
}


def create(root, case):
    expression = EXPRESSIONS["both" if case == "hollow" else case]
    src = BASE["catalog.py"].replace("[] if shelves is None else shelves", expression)
    tests = SUITE
    if case == "hollow":
        tests = tests.replace('self.assertEqual(hit, "Blue")\n\n        def test_automatic',
                              'self.assertEqual("Blue", "Blue")\n\n        def test_automatic')
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(root, base_files=BASE,
                 head_files={"catalog.py": src, "test_catalog.py": tests},
                 task=TASK, acceptance=None, base_subject="Search explicit shelves",
                 head_subject="Include a selected catalog in default searches")


def followup(root, case):
    """A previously corrected default encounters an adjacent regression."""
    if case not in ("clean", "explicit", "blank", "combined"):
        raise ValueError(case)
    src = BASE["catalog.py"].replace("[] if shelves is None else shelves", EXPRESSIONS["right"])
    if case in ("explicit", "combined"):
        src = src.replace("else shelves", "else (shelves if selected else [])")
    if case in ("blank", "combined"):
        src = src.replace("if place in books:", "if books.get(place):")
    tests = SUITE + """
        def test_automatic_with_matching_catalog(self):
            hit = lookup("music", False, None, {"music": "Blue"})
            self.assertIsNone(hit)

        def test_disabled(self):
            hit = lookup("music", True, [], {"music": "Blue"})
            self.assertIsNone(hit)
"""
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(root, base_files=BASE, head_files={"catalog.py": src, "test_catalog.py": tests},
                 task=TASK, acceptance=None, base_subject="Search explicit shelves",
                 head_subject="Select the default and check for direct matches")


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="Books-")), case)
                      for case in (*EXPRESSIONS, "hollow")]))
