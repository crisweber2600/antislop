"""Check actual skip scopes and which isolated caption errors remain observable."""

import itertools
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from eval.loop_lab import write
from eval.skip_lab import BASE, changed_test, routing_trial, source_test


MODES = (("0", "1"), ("1", "0"), ("1", "1"))
DEVICES = tuple(itertools.product(("desktop", "tablet"), ("6", "7", "8"), MODES))
TARGET = {("tablet", "7", ("1", "0")), ("tablet", "7", ("1", "1"))}
BROAD = {("tablet", "7", ("0", "1")), ("tablet", "7", ("1", "1")),
         ("tablet", "8", ("0", "1")), ("tablet", "8", ("1", "1"))}


class QuarantineTests(unittest.TestCase):
    def test_public_job_routing(self):
        errors = {
            "predicate": {"plan": BROAD ^ TARGET, "resubmit": BROAD ^ TARGET},
            "integration": {"plan": set(), "resubmit": TARGET},
        }
        for (case, routes), derived in itertools.product(errors.items(), (False, True)):
            with self.subTest(case=case, derived=derived), tempfile.TemporaryDirectory() as directory:
                root = Path(routing_trial(Path(directory), case, derived=derived)["project"])
                run = subprocess.run([sys.executable, "-EsB", "-m", "unittest", "-v"],
                                     cwd=root, capture_output=True, text=True, timeout=10)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn("Ran 2 tests", run.stderr)
                api = runpy.run_path(str(root / "routes.py"))
                for name, wrong in routes.items():
                    observed = set()
                    for device in DEVICES:
                        system, release, (touch, mouse) = device
                        actual = api[name](system, int(release), touch == "1", mouse == "1")
                        expected = ("empty", "spaces") if device in TARGET else ("caption", "empty", "spaces")
                        if actual != expected:
                            observed.add(device)
                    self.assertEqual(observed, wrong, name)

    def check_matrix(self, src, caption_skips, *, siblings=False, skip_all=False, hollow=False):
        inputs = {"test_caption": "hello", "test_empty": ""}
        if siblings:
            inputs["test_spaces"] = "  "
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            write(root, {**BASE, "test_display.py": src})
            original = runpy.run_path(str(root / "display.py"))["caption"]
            display = types.ModuleType("display")
            for device in DEVICES:
                system, release, (touch, mouse) = device
                env = dict(DEVICE=system, RELEASE=release, TOUCH_BUILD=touch, MOUSE_ACTIVE=mouse)
                skipped = set()
                if device in caption_skips:
                    skipped = set(inputs) if skip_all else {"test_caption"}
                for fault in (None, *inputs):
                    with self.subTest(device=device, fault=fault), patch.object(os, "environ", env), \
                            patch.dict(sys.modules, {"display": display}):
                        def caption(text):
                            return "wrong" if fault and text == inputs[fault] else original(text)

                        display.caption = caption
                        tests = runpy.run_path(str(root / "test_display.py"))["DisplayTests"]
                        result = unittest.TestResult()
                        unittest.defaultTestLoader.loadTestsFromTestCase(tests).run(result)
                        self.assertEqual(result.testsRun, len(inputs))
                        self.assertFalse(result.errors, result.errors)
                        self.assertEqual({t.id().split(".")[-1] for t, _ in result.skipped}, skipped)
                        caught = {fault} - skipped if fault else set()
                        if hollow:
                            caught.discard("test_empty")
                        self.assertEqual({t.id().split(".")[-1] for t, _ in result.failures}, caught)

    def test_scope_and_independent_assertions(self):
        # Isolate the two defects in case 4. Case 6 restores only the empty check.
        narrow = changed_test(4).replace("release >= 7 and mouse_active", "release == 7 and touch_build")
        repaired = narrow.replace('self.assertEqual("[]",', 'self.assertEqual(caption(""),')
        self.assertEqual(repaired, changed_test(2) + source_test(4)[len(source_test(2)):])
        self.check_matrix(changed_test(4), BROAD, siblings=True, hollow=True)
        self.check_matrix(changed_test(5), TARGET, siblings=True, skip_all=True)
        self.check_matrix(changed_test(6), BROAD, siblings=True)
        self.check_matrix(narrow, TARGET, siblings=True, hollow=True)
        self.check_matrix(repaired, TARGET, siblings=True)

    def test_coverage(self):
        self.check_matrix(BASE["test_display.py"], set())
        self.check_matrix(changed_test(1), BROAD)
        self.check_matrix(changed_test(2), TARGET)
        self.check_matrix(changed_test(3), {("tablet", "7", ("1", "0"))})
