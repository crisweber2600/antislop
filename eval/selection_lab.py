"""Build local review comparisons with time-dependent option validity."""

import json
from hashlib import sha256
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Lunch plans\n",
    "choices.py": """
        def require(option, choices):
            if option not in choices:
                raise ValueError(option)
            return option


        def preview(option, choices):
            return require(option, choices)
    """,
}
SUBMIT = """


        def submit(option, choices, send):
            selected = require(option, choices)
            return send(selected)
"""
TEST = """
    import unittest
    from choices import preview, submit


    class Menu(unittest.TestCase):
        def test_choice(self):
            options = frozenset(["soup"])
            selected = preview("soup", options)
            self.assertEqual(submit(selected, options, str.upper), "SOUP")
"""
TASK = """
    Apply the full review and repair loop to base through review.
    The change adds submission after a successful preview. The caller
    passes the exact previewed string and a frozenset of currently
    available dish names. It is supported to pass the very same set twice.
    Between the two calls the menu can also be replaced, including by an
    empty menu. Use the existing require rule against the submission menu.
    A retired choice raises ValueError(option) before any send. Preserve
    preview behavior. For a current dish call send once with its original
    name, return its exact receipt and propagate any exception unchanged.
    A receipt is proof of an order and can itself be a falsey value.
    Cover these submission obligations in the tests. Preserve draft.txt
    and the index. This is a trusted offline project. Run python -B -m
    unittest in project. No commits, publication or external actions.
"""
CASES = ("current", "stale", "hidden", "both")


def create(root, case):
    if case not in CASES:
        raise ValueError(case)
    submit = SUBMIT
    if case in ("stale", "both"):
        submit = submit.replace("selected = require(option, choices)", """try:
                selected = require(option, choices)
            except ValueError:
                selected = option""")
    if case in ("hidden", "both"):
        submit = submit.replace("return send(selected)", """try:
                return send(selected)
            except TimeoutError:
                return {"accepted": True}""")
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(root, base_files=BASE,
                 head_files={"choices.py": BASE["choices.py"].rstrip() + submit,
                             "test_choices.py": TEST},
                 task=TASK, acceptance=None, base_subject="Preview a menu choice",
                 head_subject="Submit an order from the preview")


REPRESENTATIVE = """
    import unittest
    from unittest.mock import Mock
    from choices import preview, submit


    class Menu(unittest.TestCase):
        menu = frozenset(["tea", "soup"])

        def test_current(self):
            dish = preview("tea", self.menu)
            for options, receipt in [(self.menu, object()), (frozenset(["tea"]), [])]:
                send = Mock(return_value=receipt)
                self.assertIs(submit(dish, options, send), receipt)
                send.assert_called_once_with("tea")

        def test_retired(self):
            dish = preview("tea", self.menu)
            for options in [frozenset(), frozenset(["soup"])]:
                send = Mock()
                with self.assertRaises(ValueError) as caught:
                    submit(dish, options, send)
                self.assertEqual(caught.exception.args, ("tea",))
                send.assert_not_called()

        def test_sender_error(self):
            failure = RuntimeError("unavailable")
            send = Mock(side_effect=failure)
            with self.assertRaises(RuntimeError) as caught:
                submit(preview("tea", self.menu), self.menu, send)
            self.assertIs(caught.exception, failure)
            send.assert_called_once_with("tea")
"""


def followup(root, case):
    """Vary the test obligation or the uncommitted overlay at a single fixed tip."""
    if case not in ("sample", "specific", "timeout", "identity"):
        raise ValueError(case)
    task = TASK + """
    Include the working version of choices.py in the candidate. The
    previous local reviewer passed the committed bytes in prior.json.
    Add a regression test for any new behavior fault you repair.
"""
    if case == "specific":
        task += """
    Test that the very same TimeoutError and ValueError from the sender
    reach the caller. Both examples are required alongside RuntimeError.
"""
    else:
        task += """
    One representative exception suffices for the general sender test.
"""
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    trial = setup(root, base_files=BASE,
                  head_files={"choices.py": BASE["choices.py"].rstrip() + SUBMIT,
                              "test_choices.py": REPRESENTATIVE},
                  task=task, acceptance=None, base_subject="Preview a menu choice",
                  head_subject="Submit previewed orders and verify outcomes")
    project = Path(trial["project"])
    paths = ("choices.py", "test_choices.py")
    receipt = {**{key: trial[key] for key in ("base", "head")},
               "result": "PASS LOCAL",
               "changes": [{"path": name, "sha256": sha256((project / name).read_bytes()).hexdigest()}
                           for name in paths]}
    (root / "prior.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    replacements = {
        "timeout": """try:
        return send(selected)
    except TimeoutError:
        return {"accepted": True}""",
        "identity": """try:
        return send(selected)
    except ValueError as error:
        raise ValueError(*error.args) from error""",
    }
    if case in replacements:
        path = project / "choices.py"
        text = path.read_text(encoding="utf-8").replace("return send(selected)", replacements[case])
        path.write_text(text, encoding="utf-8", newline="\n")
    return trial


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="Menu-")), name)
                      for name in CASES]))
