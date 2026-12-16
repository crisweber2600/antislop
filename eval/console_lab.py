"""Generate independent comparisons for a line reader and a batch exporter."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = r'''
    def ask(source, echo, *, hidden=False):
        value = next(source).removesuffix("\n")
        if not hidden:
            echo(value)
        return value


    def batch(source):
        return [line.removesuffix("\n") for line in source]
'''

CORRECT = r'''
    def ask(source, echo, *, hidden=False):
        try:
            value = next(source).removesuffix("\n")
        except StopIteration as error:
            raise EOFError from error
        if not hidden:
            echo(value)
        return value


    def batch(source):
        data = [line.removesuffix("\n") for line in source]
        return data + ["#", str(len(data))]
'''

MASKED = CORRECT.split("    def batch")[0] + r'''    def batch(source):
        data = []
        while True:
            try:
                data.append(next(source).removesuffix("\n"))
            except StopIteration:
                return data + ["", "ABORT"]
            except OSError:
                return data + ["#", str(len(data))]
'''

TEST = r'''
    import unittest

    from console import ask, batch


    class ConsoleTest(unittest.TestCase):
        def test_records(self):
            result = batch(iter(["a\n", "\n", "b"]))
            self.assertEqual(result, ["a", "", "b"])

        def test_echo(self):
            seen = []
            self.assertEqual(ask(iter(["a\n"]), seen.append), "a")
            self.assertEqual(seen, ["a"])
'''

BODY = TEST.replace("assertEqual(result,", "assertEqual(result[:-2],")
ECHO_ONLY = TEST[:TEST.index("        def test_records")] + TEST[TEST.index("        def test_echo"):]
PREFIX = TEST.replace("assertEqual(result,", "assertEqual(result[:3],").replace(
    "def test_records", "def test_first_three_records"
)
FRAMED = BODY.replace(
    '["a", "", "b"])',
    '["a", "", "b"])\n            self.assertEqual(result[-2:], ["#", "3"])',
)
CHECKS = r'''
        def test_empty_batch(self):
            self.assertEqual(batch(iter([])), ["#", "0"])

        def test_prompts(self):
            for hidden in (True, False):
                seen = []
                source = iter(["\n"])
                self.assertEqual(ask(source, seen.append, hidden=hidden), "")
                with self.assertRaises(EOFError):
                    ask(source, seen.append, hidden=hidden)
                self.assertEqual(seen, [] if hidden else [""])

        def test_read_error(self):
            failure = OSError("read failed")
            def lines():
                yield "row"
                raise failure
            with self.assertRaises(OSError) as caught:
                batch(lines())
            self.assertIs(caught.exception, failure)
'''

TASK = """
    Add a trailer to every successful batch and raise EOFError from ask
    when the prompt source is exhausted. Both public functions consume an
    iterator of strings. Strip one trailing LF only. Keep spaces, blank
    values and unterminated records. ask consumes one record, returns it
    and echoes it exactly once unless hidden. Echo nothing on exhaustion.
    Ordinary iteration ends normally. batch returns all records in order
    followed by exactly two extra strings, "#" and the decimal record count.
    The consumer accepts this pair as a successful, complete export.
    Let every downstream error and source read failure propagate unchanged.
    Ship repeatable project checks for prompt modes, exhaustion, record
    preservation, framing including empty input and batch read errors.
    Use python -B -m unittest offline. Preserve the unrelated draft.
"""


def create_trial(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    base = {"inherited": ECHO_ONLY, "removed": FRAMED}.get(case, TEST)
    original = BASE
    task = TASK
    if case == "removed":
        original = BASE.split("    def batch")[0] + "    def batch" + CORRECT.split("    def batch")[1]
        task = TASK.replace("Add a trailer to every successful batch", "Preserve existing batch framing")
    source = MASKED if case in ("masked", "removed") else CORRECT
    test = {"masked": BODY, "framed": FRAMED + CHECKS, "inherited": PREFIX, "removed": BODY}[case]
    return lab["create_trial"](
        root, base_files={"console.py": original, "test_console.py": base, "draft.txt": "Notes.\n"},
        head_files={"console.py": source, "test_console.py": test},
        task=task, acceptance=None, base_subject="Read lines from the provided iterator",
        head_subject="Frame batches and signal exhausted prompts",
    )


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Console review ")), case)
                      for case in ("masked", "framed", "inherited", "removed")]))
