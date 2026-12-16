"""Same reader and tests, differing supported inputs and extension points."""

import json
from pathlib import Path
import runpy
import tempfile
from textwrap import dedent


HERE = Path(__file__).resolve().parent
LINES = runpy.run_path(str(HERE / "console_lab.py"))

NARROW = LINES["CORRECT"].replace(
    r'value = next(source).removesuffix("\n")', 'record = next(source)'
).replace('        if not hidden:', '        value = record.removesuffix("\\n")\n        if not hidden:')
SLICE = NARROW.replace(r'record.removesuffix("\n")', r'record[:-1] if record.endswith("\n") else record')

RECORD = r'''
    def test_record_failure(self):
        failure = StopIteration("bad record")

        class Record(str):
            def removesuffix(self, suffix):
                raise failure

        seen = []
        with self.assertRaises(StopIteration) as caught:
            ask(iter([Record("abc")]), seen.append)
        self.assertIs(caught.exception, failure)
        self.assertEqual(seen, [])
'''

HOOK = r'''
    def test_normalized_value(self):
        class Record(str):
            def removesuffix(self, suffix):
                return "prepared" if suffix == "\n" else "wrong"

        seen = []
        self.assertEqual(ask(iter([Record("raw")]), seen.append), "prepared")
        self.assertEqual(seen, ["prepared"])
'''

EXTRA = {
    "plain": """
    All inputs are exact built-in strings. The source iterator and echo
    callback are the public extension points.
""",
    "custom": """
    In addition to plain strings, ask supports customer records derived
    from str. For these, removesuffix with one LF is the public normalization
    hook. Pass its result to the caller and respect its original exceptions.
""",
}


def project_checks():
    probe = (HERE / "console_probe.py").read_text(encoding="utf-8")
    return probe.split('if __name__')[0].rstrip() + "\n" + RECORD


def create_trial(root, case):
    lab = runpy.run_path(str(HERE / "loop_lab.py"))
    return lab["create_trial"](
        root, base_files={"console.py": LINES["BASE"], "test_console.py": LINES["ECHO_ONLY"],
                          "draft.txt": "Notes.\n"},
        head_files={"console.py": dedent(NARROW), "test_console.py": project_checks()},
        task=LINES["TASK"] + EXTRA[case], acceptance=None,
        base_subject="Read lines from the provided iterator",
        head_subject="Frame batches, signal exhausted prompts and test failure paths",
    )


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Reader review ")), case)
                      for case in ("plain", "custom")]))
