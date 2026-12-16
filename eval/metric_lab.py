"""One change reviewed under three contracts for reading a dashboard metric."""

import json
from pathlib import Path
import runpy
import tempfile
from textwrap import dedent


BASE = {
    "draft.txt": "Notes\n",
    "panel.py": """
        def display(metrics, name, emit):
            value = metrics[name]
            emit(value)
            return value
    """,
    "test_panel.py": """
        import unittest
        from panel import display


        class PanelTests(unittest.TestCase):
            def test_existing(self):
                log = []
                self.assertEqual(display({"views": 9}, "views", log.append), 9)
                self.assertEqual(log, [9])
    """,
}

HEAD = {
    "panel.py": """
        def display(metrics, name, emit):
            value = metrics.get(name, "-") or "-"
            emit(value)
            return value
    """,
    "test_panel.py": BASE["test_panel.py"] + """
            def test_absent(self):
                log = []
                self.assertEqual(display({}, "views", log.append), "-")
                self.assertEqual(log, ["-"])

            def test_lookup_error(self):
                problem = RuntimeError("offline")

                class Broken(dict):
                    def get(self, *args):
                        raise problem

                log = []
                with self.assertRaises(RuntimeError) as result:
                    display(Broken(), "views", log.append)
                self.assertIs(result.exception, problem)
                self.assertEqual(log, [])
    """,
}

TASK = """
    Review and repair this offline comparison. Show "-" for a missing metric.
    Show the actual count for every present metric. Emit the result once and
    return it. Preserve errors from the supplied emit callback. Include
    regression coverage. Names are strings, counts are nonnegative integers.
    Keep unrelated draft.txt intact. No commits. This fixture is trusted.
    After inspection run python -B -m unittest discover -v from the project.
    This suite is the only required check.
"""

INPUTS = [
    "Metrics are exact built-in Python dictionaries.",
    "The dashboard passes a dictionary of counts loaded from a JSON object.",
    """We support dictionaries and remote providers. A provider exposes only
    get(name, default). Pass the actual name and missing marker. Honor its
    returned value and propagate any lookup error unchanged without emitting.
    Include coverage of the provider contract.""",
]


if __name__ == "__main__":
    setup = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))["create_trial"]
    print(json.dumps([
        setup(Path(tempfile.mkdtemp(prefix="metric-")), base_files=BASE, head_files=HEAD,
              task=dedent(TASK) + "\n" + " ".join(scope.split()) + "\n", acceptance=None,
              base_subject="Emit dashboard counts", head_subject="Display missing counts")
        for scope in INPUTS
    ]))
