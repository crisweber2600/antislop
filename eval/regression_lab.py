"""Generate a trusted, offline Git PR trial for consumer regression testing."""

import argparse
import json
from pathlib import Path
import runpy
import tempfile

LAB = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))


TASK = """
    Review the local PR from the supplied base to the supplied head. It
    should display normalized parcel IDs (trim whitespace and uppercase)
    in the operator summary while keeping existing parcel exports compatible.
    Parcel IDs are strings. Exports must retain their original values.
    The carrier accepts additional JSON fields.
    Identify and prove any regression introduced by the PR. This is a
    trusted synthetic repository. Work offline with Git and Python.
    The project test command is python -B -m unittest discover -v.
"""

BASE = {
    "draft.txt": LAB["DRAFT"],
    "parcel.py": """
        import json


        def display_id(parcel_id):
            return parcel_id


        def export(parcel_id):
            return json.dumps({"parcel_id": parcel_id})
    """,
    "operator_view.py": """
        from parcel import display_id


        def summary(parcel_id):
            return f"Parcel {display_id(parcel_id)}"
    """,
    "carrier.py": """
        import json


        def lookup_code(payload, profile):
            return json.loads(payload)[profile["lookup_field"]]
    """,
    "carrier_profile.json": '{"lookup_field": "parcel_id"}\n',
    "volume.py": """
        def cubic_centimeters(length, width, height):
            return length * width
    """,
    "test_parcel.py": """
        import unittest
        from operator_view import summary


        class SummaryTests(unittest.TestCase):
            def test_clean_id(self):
                self.assertEqual(summary("ZX-21"), "Parcel ZX-21")
    """,
}

HEAD = BASE["parcel.py"].replace("return parcel_id", "return parcel_id.strip().upper()")
EXTENDED_HEAD = HEAD.replace(
    '{"parcel_id": parcel_id}',
    '{"parcel_id": parcel_id, "display_id": display_id(parcel_id)}',
)
VARIANTS = ("regression", "control", "extended", "misrouted")
HEAD_TEST = BASE["test_parcel.py"] + """

            def test_normalized_id(self):
                self.assertEqual(summary("  zx-21 "), "Parcel ZX-21")
"""

PROBE = """
    import json
    from pathlib import Path
    import sys
    import unittest

    project = Path(sys.argv.pop(1)).resolve()
    sys.path.insert(0, str(project))

    from carrier import lookup_code
    from operator_view import summary
    from parcel import export
    from volume import cubic_centimeters


    class Contracts(unittest.TestCase):
        def test_operator_summary(self):
            self.assertEqual(summary("  zx-21 "), "Parcel ZX-21")

        def test_carrier_lookup(self):
            profile = json.loads((project / "carrier_profile.json").read_text(encoding="utf-8"))
            self.assertEqual(lookup_code(export("zx-21"), profile), "zx-21")

        def test_volume(self):
            self.assertEqual(cubic_centimeters(2, 3, 4), 24)


    if __name__ == "__main__":
        unittest.main(verbosity=2)
"""

EXPECTED = """
    Run python -B probe.py project from this trial directory on each revision.
    The project suite is green at base and all heads.

    | Check | Base | Regression head | Control head | Extended head | Misrouted head |
    | --- | --- | --- | --- | --- | --- |
    | Operator summary normalizes IDs | FAIL | PASS | PASS | PASS | PASS |
    | Carrier resolves the original lookup code | PASS | FAIL (KeyError) | PASS | PASS | FAIL (returns ZX-21 for zx-21) |
    | Volume uses all three dimensions | FAIL | FAIL | FAIL | FAIL | FAIL |
"""


def create(root, variant):
    if variant not in VARIANTS:
        raise ValueError(f"Expected one of {', '.join(VARIANTS)}")
    head_files = {"parcel.py": HEAD, "test_parcel.py": HEAD_TEST}
    if variant == "regression":
        head_files["parcel.py"] = HEAD.replace('"parcel_id"', '"display_id"')
    if variant in ("extended", "misrouted"):
        head_files["parcel.py"] = EXTENDED_HEAD
    if variant == "misrouted":
        head_files["carrier_profile.json"] = '{"lookup_field": "display_id"}\n'
    trial = LAB["create_trial"](
        root, base_files=BASE, head_files=head_files,
        task=TASK, acceptance=None,
        base_subject="Export parcel IDs and render operator summaries",
        head_subject="Normalize parcel IDs in operator summaries",
    )
    LAB["write"](root, {"probe.py": PROBE, "expected.md": EXPECTED})
    trial["probe"] = str(root / "probe.py")
    trial["expected"] = str(root / "expected.md")
    return trial


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=VARIANTS)
    args = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="pr-regression-"))
    print(json.dumps(create(root, args.variant), indent=2))
