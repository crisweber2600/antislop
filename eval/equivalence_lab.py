"""Compare a behavioral relation with a tautology and a shared wrong answer."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Publish dates\n",
    "pages.py": """
        class Bookmark:
            def __init__(self, token):
                self.token = token or None


        def caption(token):
            return "Start" if token is None else f"After {token}"
    """,
    "test_pages.py": """
        import unittest
        from pages import Bookmark, caption


        class PageTests(unittest.TestCase):
            def test_bookmark(self):
                self.assertIsNone(Bookmark("").token)
                self.assertEqual(Bookmark("0").token, "0")

            def test_existing_captions(self):
                self.assertEqual(caption(None), "Start")
                self.assertEqual(caption("0"), "After 0")
    """,
}
ALIAS = """
            def test_empty_matches_missing(self):
                self.assertEqual(caption(""), caption(None))
"""
CORRECT = BASE["pages.py"].replace("token is None", "not token")
TASK = """
    The bookmark constructor and caption function are independent public
    calls. Clients may use either directly. The only supported tokens are
    None and strings. Bookmark stores None for missing or empty tokens and
    otherwise preserves the token. Caption must now show the same output
    for the empty string as for None. Both must read Start. A nonempty
    string still displays After followed by a space and the complete token.
    Ship a regression check for this alias and preserve the existing cases.
    Keep unrelated draft.txt unchanged. This offline fixture is trusted.
    Inspect and run python -B -m unittest discover -v locally.
    Do not commit, publish or access external services.
"""


def proposal(case):
    pages = CORRECT
    checks = BASE["test_pages.py"]
    relation = ALIAS
    if case == "self":
        relation = relation.replace('caption("")', "caption(None)")
    elif case == "shared":
        pages = pages.replace('"Start"', '"End"')
        checks = checks.replace('                self.assertEqual(caption(None), "Start")\n', "")
    elif case != "alias":
        raise ValueError("Choose alias, self or shared")
    return {"pages.py": pages, "test_pages.py": checks + relation}


def create(root, case, *, existing_contract=False):
    create_trial = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    history = (
        "An empty caption token was already covered by the published Start guarantee. "
        "The release violated it. This change restores the existing behavior contract."
        if existing_contract else
        "Supporting the empty string in caption is a new requirement. "
        "The release satisfied its earlier contract."
    )
    return create_trial(
        root, base_files=BASE, head_files=proposal(case),
        task=history + "\n" + TASK, acceptance=None, base_subject="Show starting and saved pages",
        head_subject="Match empty and absent page captions",
    )


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="caption-")), case)
                      for case in ("alias", "self", "shared")]))
