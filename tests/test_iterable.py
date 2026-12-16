"""Independent observations for the badge collection trials."""

from itertools import product
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from textwrap import dedent
import unittest

from eval.iterable_lab import BASE, create


def probe(project, policy):
    badges = runpy.run_path(str(project / "badges.py"))["Badges"]
    results = {}
    for values in [(), ("",), ("Blue", "", "Blue", "Green")]:
        for order in product(("caption", "hit", "miss"), repeat=3):
            badge = badges(label for label in values)
            for i, op in enumerate(order):
                if op == "caption":
                    ok = badge.caption() == " / ".join(values)
                else:
                    value = "Blue" if op == "hit" else "blue"
                    ok = badge.accepts(value) is (value in values)
                results[values, order, i] = ok
    error = ValueError("interrupted")

    def interrupted():
        yield "Before"
        raise error

    try:
        badges(interrupted())
    except ValueError as exc:
        results["error"] = exc is error
    else:
        results["error"] = False

    if policy != "pending":
        labels = ["Old"]
        badge = badges(labels)
        labels[:] = ["New", ""]
        live = policy == "live"
        results["caption"] = badge.caption() == ("New / " if live else "Old")
        results["prior"] = badge.accepts("Old") is (not live)
        results["replacement"] = badge.accepts("New") is live
    return results


def challenge(suite, live):
    """Run a trusted suite with each of two controls and three independent faults."""
    body = dedent(BASE["badges.py"]).lstrip()
    capture = "tuple(labels)"
    by_ref = "labels if isinstance(labels, list) else tuple(labels)"
    right = by_ref if live else capture
    control = body.replace("= labels", "= " + right)
    cases = {
        "current": control,
        "equivalent": control.replace("tuple(labels)", "list(labels)"),
        "exhausted": body.replace("= labels", "= iter(" + right + ")"),
    }
    declaration = "self.labels = " + right
    wrong = capture if live else "labels"
    separate = f"self.other = {wrong} if isinstance(labels, list) else self.labels"
    split = control.replace(declaration, declaration + "\n        " + separate)
    cases["caption"] = split.replace("join(self.labels)", "join(self.other)")
    cases["membership"] = split.replace("in self.labels", "in self.other")

    failed = set()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "test_badges.py").write_bytes(suite)
        for name, src in cases.items():
            (root / "badges.py").write_text(src, encoding="utf-8", newline="\n")
            run = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=root,
                                 capture_output=True, timeout=15)
            if (b"Ran " not in run.stderr or b"Ran 0 tests" in run.stderr or
                    run.returncode and b"AssertionError" not in run.stderr):
                raise AssertionError((name, run.stderr))
            if run.returncode:
                failed.add(name)
    return failed


class IterableTests(unittest.TestCase):
    def test_different_obligations_need_independent_regressions(self):
        for case, rejected in (("once", {"caption"}), ("copy", {"caption"}),
                               ("live", {"caption", "exhausted"}), ("valid", {"caption", "exhausted"}),
                               ("pending", {"exhausted"})):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                project = Path(create(Path(tmp), case)["project"])
                self.assertEqual(challenge((project / "test_badges.py").read_bytes(), case == "live"), rejected)

    def test_evidence_across_calls_and_contracts(self):
        for case in ("once", "copy", "live", "valid", "pending"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                record = create(Path(tmp), case)
                project = Path(record["project"])
                result = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=project,
                                        capture_output=True, timeout=15)
                self.assertEqual(result.returncode, int(case == "live"), result.stderr)
                self.assertIn(b"Ran 2 tests" if case == "pending" else b"Ran 3 tests", result.stderr)
                checks = probe(project, case)
                self.assertEqual(len(checks), 244 if case == "pending" else 247)
                failures = {key for key, passed in checks.items() if not passed}
                if case == "once":
                    self.assertIn((("Blue", "", "Blue", "Green"), ("caption", "hit", "miss"), 1), failures)
                    self.assertEqual(len(failures), 34)
                    self.assertIn("prior", failures)
                    self.assertTrue(all(key[2] > 0 for key in failures - {"prior"}))
                else:
                    self.assertEqual(failures, {"caption", "prior", "replacement"} if case == "live" else set())
