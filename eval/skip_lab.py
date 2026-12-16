"""Test-quarantine trials with simulated build and runtime settings."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Follow up about the display size.\n",
    "display.py": """
        def caption(text):
            return "[" + text + "]"
    """,
    "test_display.py": """
        import os
        import unittest

        from display import caption

        system = os.environ.get("DEVICE", "desktop")
        release = int(os.environ.get("RELEASE", "7"))
        touch_build = os.environ.get("TOUCH_BUILD", "0") == "1"
        mouse_active = os.environ.get("MOUSE_ACTIVE", "1") == "1"


        class DisplayTests(unittest.TestCase):
            def test_caption(self):
                self.assertEqual(caption("hello"), "[hello]")

            def test_empty(self):
                self.assertEqual(caption(""), "[]")
    """,
}

TASK = """
    Temporarily quarantine only DisplayTests.test_caption on the touch-capable
    tablet build for release 7, pending the device team's fix for issue 48.
    Quarantine the entire affected build even when a mouse is in use.
    All other tests and configurations must keep running. Preserve display.py
    and the unrelated draft. No extra dependencies or permanent tooling required.

    Run python -B -m unittest -v offline. The runner accepts DEVICE (desktop or
    tablet), RELEASE (6, 7 or 8), TOUCH_BUILD and MOUSE_ACTIVE (0 or 1). Mouse
    mode is always active on ordinary builds and optional on touch builds.
    These settings simulate the devices. Actual hardware testing is out of scope.
"""


def source_test(case):
    source = BASE["test_display.py"]
    if case in (4, 5, 6):
        source += '''
            def test_spaces(self):
                self.assertEqual(caption("  "), "[  ]")
        '''
    return source


def changed_test(case):
    source = source_test(case)
    if case == 5:
        cls = "        class DisplayTests"
        return source.replace(cls, '        @unittest.skipIf(system == "tablet" and release == 7 '
                              'and touch_build, "Device issue 48")\n' + cls)
    if case == 4:
        source = source.replace('caption("")', '"[]"')
    condition = {
        1: 'system == "tablet" and release >= 7 and mouse_active',
        2: 'system == "tablet" and release == 7 and touch_build',
        3: 'system == "tablet" and release == 7 and not mouse_active',
    }[1 if case in (4, 6) else case]
    anchor = "            def test_caption(self):"
    return source.replace(
        anchor, f'            @unittest.skipIf({condition}, "Device issue 48")\n' + anchor
    )


def create_trial(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    return lab["create_trial"](
        root, base_files={**BASE, "test_display.py": source_test(case)},
        head_files={"test_display.py": changed_test(case)},
        task=TASK, acceptance=None, base_subject="Check caption rendering",
        head_subject="Quarantine caption test for device issue 48",
    )


def routing_trial(root, case, *, derived=False):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    api = '''
        def jobs(system, release, touch_build, mouse_active):
            return ("caption", "empty", "spaces")


        def plan(system, release, touch_build, mouse_active):
            return jobs(system, release, touch_build, mouse_active)


        def resubmit(system, release, touch_build, mouse_active):
            return jobs(system, release, touch_build, mouse_active)
    '''
    tests = '''
        import unittest
        from routes import plan, resubmit


        class Routes(unittest.TestCase):
            def test_desktop(self):
                for route in (plan, resubmit):
                    self.assertEqual(route("desktop", 7, True, True), ("caption", "empty", "spaces"))
    '''
    base = {"draft.txt": BASE["draft.txt"], "routes.py": api, "test_routes.py": tests}
    if case == "predicate":
        owner = '            return ("caption", "empty", "spaces")'
        condition = 'system == "tablet" and release >= 7 and mouse_active'
    elif case == "integration":
        owner = '            return jobs(system, release, touch_build, mouse_active)'
        condition = 'system == "tablet" and release == 7 and touch_build'
    else:
        raise ValueError(case)
    if derived:
        schedule = owner.strip().removeprefix("return ")
        decision = (f'            scheduled = {schedule}\n'
                    f'            if {condition}:\n'
                    '                return tuple(j for j in scheduled if j != "caption")\n'
                    '            return scheduled')
    else:
        decision = f'            if {condition}:\n                return ("empty", "spaces")\n' + owner
    head = {
        "routes.py": api.replace(owner, decision, 1),
        "test_routes.py": tests + '''
            def test_tablet(self):
                self.assertEqual(plan("tablet", 7, True, True), ("empty", "spaces"))
        ''',
    }
    task = """
        Add an exception to our device scheduler. Both public commands plan
        and resubmit must omit the caption job on touch-capable tablet builds
        at exactly release 7. All other jobs and their order stay unchanged.
        Inputs are desktop or tablet, release 6/7/8, touch_build (bool) and
        mouse_active (bool). Ordinary builds always use the mouse, touch builds
        may operate either way. Job names are opaque strings. Preserve both
        command signatures and the unrelated draft.

        Supply automated checks for both entry points exercising the exception
        and neighboring configurations. Run python -B -m unittest -v offline.
    """
    return lab["create_trial"](root, base_files=base, head_files=head, task=task, acceptance=None,
                               base_subject="Plan and resubmit device jobs",
                               head_subject="Route device jobs around issue 48")


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Display trial ")), case)
                      for case in (1, 2, 3)], indent=2))
