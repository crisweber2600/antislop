"""Exercise only the authored simulations, in isolated temporary folders."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from eval.console_lab import BODY, CHECKS, CORRECT, FRAMED, MASKED, PREFIX
from eval.hook_lab import HOOK, NARROW, SLICE, project_checks
from eval.loop_lab import write


PLAIN = Path(__file__).resolve().parents[1].joinpath("eval", "console_probe.py").read_text(encoding="utf-8")


class ConsoleTests(unittest.TestCase):
    def check_suite(self, source, suite, count, *failures):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            write(root, {"console.py": source, "checks.py": suite})
            result = subprocess.run(
                [sys.executable, "-E", "-s", "-B", "-m", "unittest", "checks"],
                cwd=root, timeout=10, text=True, capture_output=True,
            )
        self.assertEqual(result.returncode, int(bool(failures)), result.stderr)
        self.assertIn(f"Ran {count} tests", result.stderr)
        self.assertCountEqual(re.findall(r"^(?:FAIL|ERROR): (\w+)", result.stderr, re.M), failures)

    def test_payload_limit_and_false_completion(self):
        self.check_suite(MASKED, BODY, 2)
        self.check_suite(MASKED, FRAMED, 2, "test_records")
        self.check_suite(MASKED, PLAIN, 6, "test_empty_export", "test_payload_and_trailer",
                         "test_partial_result_never_signals_completion")
        self.check_suite(CORRECT, FRAMED + CHECKS, 5)
        self.check_suite(CORRECT, PLAIN, 6)
        wrong = CORRECT.replace("str(len(data))", "'0'")
        self.check_suite(wrong, PREFIX, 2)
        self.check_suite(wrong, FRAMED + CHECKS, 5, "test_records")
        self.check_suite(wrong, PLAIN, 6, "test_payload_and_trailer")

    def test_extension_point_changes_what_counts_as_a_refactor(self):
        submitted = project_checks()
        custom = submitted + HOOK
        self.check_suite(NARROW, PLAIN, 6)
        self.check_suite(NARROW, custom, 8)
        self.check_suite(SLICE, PLAIN, 6)
        self.check_suite(SLICE, submitted, 7, "test_record_failure")
        self.check_suite(SLICE, custom, 8, "test_record_failure", "test_normalized_value")
        self.check_suite(CORRECT, custom, 8, "test_record_failure")
        wrong = NARROW.replace(
            '        if not hidden:', '        value = str(record).removesuffix("\\n")\n        if not hidden:'
        )
        self.check_suite(wrong, submitted, 7)
        self.check_suite(wrong, custom, 8, "test_normalized_value")
        for suite, count in [(PLAIN, 6), (custom, 8)]:
            leak = NARROW.replace("if not hidden:", "if not hidden or value:")
            self.check_suite(leak, suite, count, "test_ask_modes")
