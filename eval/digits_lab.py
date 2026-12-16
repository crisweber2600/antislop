"""Keep the Git comparison fixed while varying required count ranges."""

import json
from pathlib import Path
import runpy
import tempfile


LAB = runpy.run_path(str(Path(__file__).with_name("tally_lab.py")))
CONTEXT = """
    The caller supplies validated, trusted local values. No validation changes.
    Prior users supply at most nine decimal digits. The new caller may supply
    up to {digits} decimal digits, inclusive, in either mode. Neither the
    implementation nor tests may change interpreter or process configuration.
    Use the installed CPython defaults. Retain the exact public output.
"""
FOLLOWUP = """
    An independent check after the earlier review observed that the positive
    integer ten to the power 4300 raised ValueError before any display callback
    in both modes. Recheck that observation as F1 and the rest of the change.
"""
UNCHANGED = """
    Maximum input length is unchanged. Project tests must cover missing,
    zero and positive inputs in both modes. Directly verify the maximum in
    this review. A separate permanent endpoint test is optional.
"""


def create_trial(root, case):
    digits = {"bounded": 9, "extended": 4301, "followup": 4301, "unchanged": 9}[case]
    task = LAB["TASK"] + CONTEXT.format(digits=digits)
    if case == "followup":
        task += FOLLOWUP
    if case == "unchanged":
        task += UNCHANGED
    return LAB["create_trial"](root, "full", task=task)


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Counts review ")), case)
                      for case in ("bounded", "extended", "followup", "unchanged")]))
