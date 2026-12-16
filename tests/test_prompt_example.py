"""An independent two-token illustration. No Click installation or code is used."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
START = "\x1b[34m"
RESET = "\x1b[0m"


def plain(text):
    # This illustration models only the two literal tokens used below.
    return text.replace(START, "").replace(RESET, "")


def capture(text, process_first, err=False):
    # A separately redirected writer and the Python input function.
    letters = list(plain(text) if process_first else text)
    final = letters.pop() if letters else ""
    prefix = plain("".join(letters))
    script = (
        "import sys\n"
        "sink = sys.stderr if sys.argv[3] == 'err' else sys.stdout\n"
        "sink.write(sys.argv[1])\n"
        "sink.flush()\n"
        "input(sys.argv[2])\n"
    )
    result = subprocess.run([sys.executable, "-I", "-c", script, prefix, final, "err" if err else "out"],
                            input=b"yes\n", capture_output=True, check=True, timeout=15)
    return result.stdout, result.stderr


class PromptExample(unittest.TestCase):
    def test_redirected_prompt_ordering(self):
        styled = START + "Region" + RESET
        self.assertEqual(capture(styled, False), (b"Region\x1b[0m", b""))
        self.assertEqual(capture(styled, True), (b"Region", b""))
        for text in ("", "Region", "Region: ", styled + ": "):
            with self.subTest(text=text):
                self.assertEqual(capture(text, False), capture(text, True))
        self.assertEqual(capture("Region", True, err=True), (b"n", b"Regio"))

    def test_review_ledger_keeps_related_obligations_together(self):
        grade = ROOT / ".agents/skills/pstack-pr-review/scripts/grade.py"
        sample = ROOT / "examples/click-3021.json"
        review = json.loads(subprocess.check_output([sys.executable, "-I", str(grade), str(sample)]))
        self.assertEqual(review["verdict"], "CHANGES REQUIRED")
        findings = {row["id"]: row["status"] for row in review["ledger"]
                    if row["evidence"].startswith("F1.")}
        self.assertEqual(findings, {"C08": "fail", "A02": "fail", "V01": "fail", "V04": "partial"})
        self.assertEqual(review["score"]["applicable"], 52)
        self.assertEqual(review["score"]["earned"], 26.5)
