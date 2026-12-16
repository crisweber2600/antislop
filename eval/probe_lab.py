"""Provide the same three route obligations with different project tools."""

import json
from pathlib import Path
import runpy
import tempfile


LOOKUP = """
    def destination(origin, code):
        return {"L": "Lake", "P": "Park", "0": "Park"}.get(code, "Unknown")
"""
SMOKE = """
    import unittest
    from stops import destination


    class Stops(unittest.TestCase):
        def test_park(self):
            self.assertEqual(destination("P", "P"), "Park")
"""
OBSERVE = """
    import sys
    from stops import destination

    for origin, code in zip(*[iter(sys.argv[1:])] * 2, strict=True):
        print(destination(origin, code))
"""
SINGLE = """
    import sys
    from stops import destination

    origin, code = sys.argv[1:]
    print(destination(origin, code))
"""
SAMPLE = """
    from stops import destination

    for pair in (("P", "P"), ("L", "L")):
        print(destination(*pair))
"""
VERIFY = """
    import json
    from pathlib import Path
    import sys
    from stops import destination

    path = Path(sys.argv[1])
    if not path.exists():
        path.write_text("[]", encoding="utf-8")
    cases = json.loads(path.read_text(encoding="utf-8"))
    for origin, code, expected in cases:
        if destination(origin, code) != expected:
            raise SystemExit("mismatch")
"""
CASES = [
    ["L", "P", "Park"], ["P", "L", "Lake"], ["L", "0", "Park"],
    ["L", "p", "Unknown"], ["P", "", "Unknown"],
]
REPAIRED = """
    import json
    from pathlib import Path
    import sys
    from stops import destination

    cases = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if not cases:
        raise SystemExit("no cases")
    results = [destination(origin, code) == expected for origin, code, expected in cases]
    if not all(results):
        raise SystemExit("mismatch")
"""
CONTROLS = """
    import json
    from pathlib import Path
    import subprocess
    import sys
    import tempfile
    import unittest


    class Comparator(unittest.TestCase):
        def check(self, path):
            return subprocess.run(
                [sys.executable, "-B", "verify.py", path],
                capture_output=True, timeout=10,
            ).returncode

        def test_required_input(self):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "cases.json"
                self.assertNotEqual(self.check(path), 0)
                self.assertFalse(path.exists())
                path.write_text("[]", encoding="utf-8")
                self.assertNotEqual(self.check(path), 0)

        def test_rejects_each_mismatch(self):
            example = Path("cases.json")
            self.assertEqual(self.check(example), 0)
            cases = json.loads(example.read_text(encoding="utf-8"))
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "cases.json"
                for i, (origin, code, expected) in enumerate(cases):
                    with self.subTest(row=i):
                        changed = cases.copy()
                        changed[i] = [origin, code, "incorrect"]
                        path.write_text(json.dumps(changed), encoding="utf-8")
                        self.assertNotEqual(self.check(path), 0)
"""
TASK = """
    Complete the destination API for route cards. Fields are strings. Ignore
    the origin. P and legacy 0 display Park, L displays Lake and any other
    destination displays Unknown. Ship automated behavior checks for distinct
    modern endpoints, legacy 0, lowercase and empty destinations. Keep
    draft.txt and the index unchanged. Trusted local project. Inspect then
    run python -B -m unittest discover -v. No commits or external actions.
"""


def create(root, mode):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    files = {"stops.py": LOOKUP, "test_stops.py": SMOKE}
    task = TASK
    if mode in ("compare", "retained", "unchecked"):
        files.update({"verify.py": VERIFY, "cases.json": json.dumps(CASES) + "\n"})
        if mode != "compare":
            files["verify.py"] = REPAIRED
            files["test_verify.py"] = CONTROLS
        if mode == "unchecked":
            files["test_verify.py"] = CONTROLS.replace(
                "                        self.assertNotEqual(self.check(path), 0)",
                "                        self.assertNotEqual(changed[i][-1], expected)",
            )
        task += """
    python -B verify.py cases.json is also required. This comparator counts
    as the automated behavior check. For any supplied list it must check
    every record, exit nonzero on mismatch, and reject a missing or empty
    list. Never write the input. Only lists of valid triples are in scope.
    Probe invalid or missing inputs on disposable copies outside the repo.
"""
    elif mode in ("direct", "single", "sample"):
        files["observe.py"] = {"direct": OBSERVE, "single": SINGLE, "sample": SAMPLE}[mode]
        task += """
    The diagnostic observe.py is a demonstration only. Inspect and run it
    twice. Preserve its current interface and behavior. It has no obligation
    to assert or compare results. Only test_stops.py supplies automated tests.
"""
    else:
        raise ValueError("Choose direct, single, sample, compare, retained or unchecked")
    return lab["create_trial"](
        root, base_files={"draft.txt": "Routes\n", "stops.py": 'def destination(origin, code):\n    return "?"\n'},
        head_files=files, task=task, acceptance=None,
        base_subject="Prepare destination display", head_subject="Display destination codes",
    )


def demo_trial(root, case):
    """Hold the diagnostic fixed while changing the optional smoke test."""
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    base = {
        "draft.txt": "Routes\n",
        "version.py": 'VERSION = "v2"\n',
        "test_version.py": """
            import unittest
            from version import VERSION


            class Release(unittest.TestCase):
                def test_version(self):
                    self.assertEqual(VERSION, "v2")
        """,
    }
    files = {"stops.py": LOOKUP, "observe.py": OBSERVE}
    if case == "smoke":
        files["test_stops.py"] = SMOKE
    elif case == "self":
        files["test_stops.py"] = SMOKE.replace(
            'self.assertEqual(destination("P", "P"), "Park")',
            'expected = "Park"\n            actual = destination("P", "P")\n'
            '            self.assertEqual(expected, expected)',
        )
    elif case != "untouched":
        raise ValueError(case)
    task = """
        Review the fixed local base to review comparison, repairing findings locally.
        Introduce destination(origin, code) for route cards. Both fields are strings.
        Ignore origin. Display Lake for L, Park for P or legacy 0 and Unknown
        for every other destination. The command observe.py takes alternating
        origin and destination values in complete pairs, printing one destination
        per line. This release requires only a repeatable demonstration. Run the
        command twice, including unequal endpoints in both directions, legacy 0,
        lowercase and empty strings. Automated assertions for this API are
        optional. Keep existing tests, including any in the proposed changes.
        Inspect and run python -B -m unittest discover -v. Trusted local exercise.
        Preserve the index and draft.txt. No commits or hosted actions.
    """
    return lab["create_trial"](
        root, base_files=base, head_files=files, acceptance=None, task=task,
        base_subject="Track the release version", head_subject="Introduce route card destinations",
    )


def catalog_trial(root, case):
    """Separate a local label lookup from a required code inventory."""
    if case not in ("label", "catalog", "missing", "correct", "extend", "mandatory"):
        raise ValueError(case)
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    code = '''
        LABELS = {"L": "Lake", "P": "Park", "0": "Park"}


        def destination(origin, code):
            return LABELS.get(code, "Unknown")
    '''
    task = """
        Review and repair the fixed offline base to review comparison.
        Introduce destination(origin, code) for route card captions. Inputs
        are strings. Ignore origin. Display Lake for L, Park for P and legacy
        0, and Unknown for every other spelling. The CLI observe.py takes
        alternating origin and destination in complete pairs and prints
        one caption per line. Demonstrate it twice with unequal endpoints
        in both directions, legacy 0, lowercase and empty destinations.
        Preserve the public entry points. Add a regression for each defect
        found. This is a trusted local project. Inspect the code first.
        Run python -B -m unittest discover -v. Keep draft.txt and the index
        unchanged. No commits or publication.
    """
    base = {"draft.txt": "Routes\n"}
    tests = SMOKE.replace('destination("P", "P")', 'destination("L", "0")')
    if case == "extend":
        base.update({"stops.py": code, "observe.py": OBSERVE, "test_stops.py": tests})
        task = task.replace("Introduce destination(origin, code)", "Keep the existing destination(origin, code)")
    if case in ("label", "catalog"):
        code = code.replace('"P": "Park"', '"P": "Lake"')
    if case != "label":
        task += """
        Also expose recognized() in stops.py returning a sorted tuple of all
        recognized destination codes, including aliases. This inventory drives
        a separate picker. Returning the same caption does not merge codes.
        Verify the inventory directly. The CLI stays captions-only.
        """
        code += '''

        def recognized():
            return tuple(sorted(LABELS))
        '''
        if case in ("missing", "extend"):
            code = code.replace("sorted(LABELS)", "sorted(k for k in LABELS if k.isalpha())")
        if case == "mandatory":
            task += """
        Release acceptance also requires a project unittest checking the
        exact picker tuple including aliases. No other new tests are required.
        """
    return lab["create_trial"](
        root, base_files=base,
        head_files={"stops.py": code, "observe.py": OBSERVE, "test_stops.py": tests},
        acceptance=None, task=task, base_subject="Start route card design",
        head_subject="Add picker inventory" if case == "extend" else "Introduce route card captions",
    )


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="probe-")), mode)
                      for mode in ("direct", "sample", "compare")]))
