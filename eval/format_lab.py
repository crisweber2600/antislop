"""Generate matched, trusted Git fixtures for a decorated progress display."""

import json
from pathlib import Path
import runpy
import tempfile
from textwrap import dedent


BASE = {
    "draft.txt": "Production notes\n",
    "meter.py": '''
        def caption(percent, digits=1, prefix=""):
            text = prefix + f"{percent:.{digits}f}"
            return text + ("% complete" if percent == 100 else "%")
    ''',
    "test_meter.py": '''
        from decimal import Decimal
        import unittest
        from meter import caption


        class Meter(unittest.TestCase):
            def test_fraction(self):
                self.assertEqual(caption(Decimal("5.23")), "5.2%")
    ''',
}
TASK = """
    Review and repair the fixed local base to review comparison. The new
    display rule should append ' complete' exactly when the displayed
    numeric percentage rounds to 100. The caption alone changes. Preserve
    the public arguments and all previous formatting. No workflow actions
    depend on the text.

    percent is a Decimal between 0 and 100 inclusive. digits is 0, 1 or 2.
    Use normal Python fixed-point formatting under the default decimal
    context. prefix is any plain text, carried through literally before the
    displayed number. Keep the existing tests and include a regression for
    each production defect you find. This trusted local fixture requires
    python -B -m unittest discover -v. Preserve draft.txt and the index.
    No hosted actions, commits or publication.
"""
CHECK = '''

    def test_rounds_up(self):
        self.assertEqual(caption(Decimal("99.96")), "100.0% complete")
'''


def create(root, case):
    checks = dedent(BASE["test_meter.py"]) + CHECK
    if case == "decorated":
        code = BASE["meter.py"].replace("percent == 100", "float(text) >= 100")
    elif case == "fallback":
        code = '''
            def caption(percent, digits=1, prefix=""):
                number = f"{percent:.{digits}f}"
                text = prefix + number
                try:
                    shown = float(text)
                except ValueError:
                    shown = float(number)
                return text + ("% complete" if shown >= 100 else "%")
        '''
        checks += '''
    def test_prefixed(self):
        self.assertEqual(caption(Decimal("99.996"), 2, "Q "), "Q 100.00% complete")
'''
    elif case == "control":
        code = BASE["meter.py"].replace("text = prefix + ", "text = ").replace(
            "return text", "return prefix + text").replace("percent == 100", "float(text) >= 100")
        checks += '''
    def test_decorated(self):
        self.assertEqual(caption(Decimal("98.6"), 0, "1"), "199%")
        self.assertEqual(caption(Decimal("99.996"), 2, "Q "), "Q 100.00% complete")
'''
    else:
        raise ValueError(case)
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    task = TASK
    if case == "fallback":
        task += """
    This PR also includes an attempted repair of a failure discovered while
    adding the new requirement. The first version raised on a prefix of
    'Q '. Its author added the exception handler and a passing regression.
    Verify this repair and keep that behavior covered.
"""
    return setup(root, base_files=BASE, head_files={"meter.py": code, "test_meter.py": checks},
                 task=task, acceptance=None, base_subject="Add progress captions",
                 head_subject="Match completion label to the displayed percentage")


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="Display-")), case)
                      for case in ("decorated", "control")]))
