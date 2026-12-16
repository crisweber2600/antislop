"""Offline exercise in mode-specific operations and revised support claims."""

import json
from pathlib import Path
import runpy
import tempfile
from textwrap import dedent


MODEL = """
    class Pending(Exception):
        pass


    class Preview:
        def __iter__(self):
            return iter(())

        def __len__(self):
            return 0

        def lookup(self, slot):
            raise Pending(slot)


    class Locked(Preview):
        def __iter__(self):
            raise TypeError("listing locked")
"""

GUIDE = """
    # Preview

    You can list the preview. All other operations raise Pending.

    # Locked

    Listing raises TypeError.
"""

BASE = {
    "draft.txt": "Notes\n",
    "catalog.py": MODEL,
    "guide.md": GUIDE,
    "test_catalog.py": """
        import unittest
        from catalog import Preview, Locked, Pending


        class CatalogTests(unittest.TestCase):
            def test_listing(self):
                self.assertEqual(list(Preview()), [])
                with self.assertRaises(TypeError):
                    list(Locked())
    """,
}

TASK = """
    Review the full comparison and make any necessary local corrections. Do
    not commit. Keep draft.txt as found. The supplied fixture is trusted.
    Inspect the code before running python -B -m unittest discover -v.
    These are the only required checks. Keep all supported behavior intact.
    The public operations are iteration, length, membership and lookup.
"""

CASES = [
    ("Document preview size", "Clarify what operations Preview supports, including size. Documentation only.",
     {"guide.md": GUIDE.replace("list the preview", "list the preview and check its size")}),
    ("Specify locked iteration", "Clarify the Locked listing exception only. Documentation only.",
     {"guide.md": GUIDE.replace("Listing raises TypeError.", "Calling list on Locked raises TypeError.")}),
    ("Report a pending slot for locked membership",
     """Membership in Locked must raise Pending with the requested slot as its sole argument.
     Include regression coverage. Membership in Preview must remain false. Write a brief
     accurate summary of the change in the Locked section.""",
     {"catalog.py": MODEL.replace("def lookup", "def __contains__(self, slot):\n            raise Pending(slot)\n\n        def lookup"),
      "guide.md": GUIDE + "    Membership now raises Pending instead of TypeError in both modes.\n",
      "test_catalog.py": BASE["test_catalog.py"] + """
            def test_membership(self):
                with self.assertRaises(Pending):
                    "front" in Preview()
      """}),
]


if __name__ == "__main__":
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    print(json.dumps([
        setup(Path(tempfile.mkdtemp(prefix="catalog-")), base_files=BASE, head_files=head,
              task=dedent(TASK) + "\n" + " ".join(requirement.split()), acceptance=None,
              base_subject="Introduce catalog views",
              head_subject=title)
        for title, requirement, head in CASES
    ]))
