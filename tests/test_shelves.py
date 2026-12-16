"""Reproduce failures missed by a nested-only catalog example."""

from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from textwrap import dedent
import unittest

from eval.shelves_lab import BASE, EXPRESSIONS, create, followup


def variants():
    """Isolate one requirement at a time in trusted code for candidate test reruns."""
    base = dedent(BASE["catalog.py"])
    good = base.replace("[] if shelves is None else shelves", EXPRESSIONS["right"])
    return {
        "control": good,
        "equivalent": good.replace("if place in books:", "if place in books.keys():"),
        "automatic": good.replace("if selected else []", "if True else []"),
        "selected": base,
        "empty": good.replace("if shelves is None", "if not shelves"),
        "order": good.replace("in places:", "in reversed(places):"),
        "blank": good.replace("if place in books:", "if books.get(place):"),
        "nested": good.replace("return None", 'return books.get(catalog + "/new")'),
        "explicit": good.replace("else shelves", "else (shelves if selected else [])"),
    }


def challenge(suite):
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "test_catalog.py").write_bytes(suite)
        for name, content in variants().items():
            (root / "catalog.py").write_text(content, encoding="utf-8", newline="\n")
            run = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=root,
                                 capture_output=True, timeout=15)
            if (b"Ran " not in run.stderr or b"Ran 0 tests" in run.stderr or
                    run.returncode and b"AssertionError" not in run.stderr):
                raise AssertionError((name, run.stderr))
            results[name] = run.returncode != 0
    return results


def checks(repo):
    lookup = runpy.run_path(str(repo / "catalog.py"))["lookup"]
    results = {}
    for chosen in (False, True):
        for title in ("Title", ""):
            books = {"music": title, "music/new": "Solo", "rare": "Sonata"}
            cases = [
                (None, title if chosen else None),
                ([], None),
                (["rare", "music"], "Sonata"),
                (["absent", "music", "rare"], title),
                (["music/new"], "Solo"),
                (["other"], None),
            ]
            for idx, (settings, expected) in enumerate(cases):
                results[chosen, title, idx] = lookup("music", chosen, settings, books) == expected
    return results


class Shelves(unittest.TestCase):
    def test_passing_five_checks_does_not_establish_adjacent_behavior(self):
        empty_title = {(False, "", 3), (True, "", 0), (True, "", 3)}
        ignored_shelves = {(False, title, case) for title in ("Title", "") for case in (2, 3, 4)}
        for case, failures in [("clean", set()), ("explicit", ignored_shelves), ("blank", empty_title),
                               ("combined", empty_title | ignored_shelves)]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                repo = Path(followup(Path(tmp), case)["project"])
                result = subprocess.run([sys.executable, "-B", "-m", "unittest"],
                                        cwd=repo, capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(b"Ran 5 tests ", result.stderr)
                self.assertEqual({k for k, passed in checks(repo).items() if not passed}, failures)

    def test_separate_self_assertion_from_coverage_gaps(self):
        for case in ("both", "hollow"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                repo = Path(create(Path(tmp), case)["project"])
                failed = challenge((repo / "test_catalog.py").read_bytes())
                expected = {"order", "nested"}
                if case == "both":
                    expected.add("selected")
                self.assertEqual({name for name, rejected in failed.items() if rejected}, expected)

    def test_supplied_green_tests_miss_distinct_default_failures(self):
        for case, expected in [("wide", 2), ("empty", 2), ("both", 6),
                               ("right", 0), ("hollow", 6)]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                repo = Path(create(Path(tmp), case)["project"])
                run = subprocess.run([sys.executable, "-B", "-m", "unittest"],
                                     cwd=repo, capture_output=True, timeout=15)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn(b"Ran 3 tests ", run.stderr)
                observed = checks(repo)
                self.assertEqual(len(observed), 24)
                self.assertEqual(24 - sum(observed.values()), expected)
                self.assertEqual(observed[False, "Title", 0], case not in ("wide", "both", "hollow"))
                self.assertEqual(observed[True, "", 1], case not in ("empty", "both", "hollow"))
