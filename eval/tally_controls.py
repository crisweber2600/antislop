"""Independent observations and selective regressions for the tally exercise."""

from pathlib import Path
import runpy
from textwrap import dedent


LAB = runpy.run_path(str(Path(__file__).with_name("tally_lab.py")))

PROBE = '''
    import unittest
    from tally import show

    class PublicContract(unittest.TestCase):
        def test_return_and_effect(self):
            for count, text, visible in [(None, "", []), (0, "0", ["0"]), (41, "41", ["41"])]:
                for kwargs, effects in [({}, visible), ({"enabled": True}, visible), ({"enabled": False}, [])]:
                    with self.subTest(count=count, kwargs=kwargs):
                        seen = []
                        actual = show(count, seen.append, **kwargs)
                        self.assertEqual(seen, effects)
                        self.assertEqual(actual, text)
'''


def variants():
    yield "equivalent", LAB["EQUIVALENT"]
    yield "default", LAB["CORRECT"].replace("enabled=True", "enabled=False")
    yield "duplicate", LAB["CORRECT"].replace("display(label)", "display(label)\n            display(label)")
    groups = {"missing": "count is None", "zero": "count == 0", "positive": "bool(count)"}
    for mode, switch in [("off", "not enabled"), ("on", "enabled")]:
        for group, condition in groups.items():
            for field in ("output", "return"):
                code = dedent(LAB["EQUIVALENT"])
                if field == "output":
                    code = code.replace("if enabled and text:", f"if bool(enabled and text) != ({switch} and {condition}):")
                else:
                    code = code.replace("return text", f'return "wrong" if {switch} and {condition} else text')
                yield f"{mode}-{group}-{field}", code
