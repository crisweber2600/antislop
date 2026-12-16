"""Give the same JSON assertions to clients with different representation contracts."""

import json
from pathlib import Path
import runpy
import tempfile
from textwrap import dedent


BASE = {
    "draft.txt": "Launch notes\n",
    "formatting.py": """
        import json


        def status():
            return json.dumps({})
    """,
}

CORRECT = """
    import json


    def status(enabled=False):
        return json.dumps({"live": int(enabled)})
"""
BOOLEAN = CORRECT.replace("int(enabled)", "enabled")
FLOAT = CORRECT.replace("int(enabled)", "float(enabled)")
PRETTY = CORRECT.replace("int(enabled)", "1 if enabled else 0").replace("})", "}, indent=2)")
TEST = """
    import json
    import unittest
    from formatting import status


    class StatusTest(unittest.TestCase):
        def test_values(self):
            self.assertEqual(json.loads(status()), {"live": 0})
            self.assertEqual(json.loads(status(False)), {"live": 0})
            self.assertEqual(json.loads(status(True)), {"live": 1})
"""

TASK = """
    Review and repair this local comparison. status() now reports whether
    the stream is live. Its only supported inputs are the built-in booleans
    and no argument, defaulting to off. Return a JSON string with exactly one
    field named live. Formatting whitespace is unrestricted. Zero denotes off
    and one denotes on. Include regression checks of the complete consumer
    contract for all three calls. Keep unrelated draft.txt intact. This is
    a trusted disposable project. Inspect, then run the only required local
    check, python -B -m unittest discover -v. No commits or external actions.
"""

STRICT = """
    The client requires a JSON integer token for live. Its schema rejects
    booleans and decimal or exponent notation, even at the same value.
"""
FLEXIBLE = """
    The client accepts any JSON number equal to the expected value as well as
    its corresponding JSON boolean. The representations are interchangeable.
    Keep all of them supported in the tests.
"""


def controls():
    """Yield implementation, valid strict and valid flexible for test challenges."""
    yield "normal", CORRECT, True, True
    yield "spaces", PRETTY, True, True
    yield "bool", BOOLEAN, False, True
    yield "float", FLOAT, False, True
    yield "exponent", """
        def status(enabled=False):
            return '{"live":1e0}' if enabled else '{"live":0e0}'
    """, False, True
    for label, expression in [("off bool", "1 if enabled else False"),
                              ("on bool", "True if enabled else 0"),
                              ("on decimal", "1.0 if enabled else 0")]:
        yield label, CORRECT.replace("int(enabled)", expression), False, True
    yield "wrong default", CORRECT.replace("enabled=False", "enabled=True"), False, False
    yield "inverted", CORRECT.replace("int(enabled)", "int(not enabled)"), False, False
    yield "bytes", CORRECT.replace("})", "}).encode()"), False, False
    yield "extra", CORRECT.replace('{"live"', '{"debug": 7, "live"'), False, False
    yield "null", CORRECT.replace("int(enabled)", "None"), False, False
    yield "string", CORRECT.replace("int(enabled)", "str(int(enabled))"), False, False
    yield "duplicate", """
        def status(enabled=False):
            return '{"live":0,"live":%d}' % enabled
    """, False, False
    yield "rounding", """
        def status(enabled=False):
            return '{"live":1.00000000000000001}' if enabled else '{"live":1e-999}'
    """, False, False


def create(root, case):
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    return setup(
        root, base_files=BASE,
        head_files={"formatting.py": BOOLEAN if case == "repair" else CORRECT, "test_status.py": TEST},
        task=dedent(TASK) + dedent(FLEXIBLE if case == "equivalent" else STRICT),
        acceptance=None, base_subject="Export status JSON", head_subject="Report live status",
    )


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="wire-")), case)
                      for case in ("strict", "equivalent", "repair")]))
