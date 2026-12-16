"""Exercise the same fault object at two different callback sites."""

from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from textwrap import dedent
import unittest

from eval.fallback_lab import AUTO, CASES, NARROW, WIDE, create, replay


def probe(repo, fallback):
    send = runpy.run_path(str(repo / "print_job.py"))["print_job"]
    results = {}
    for stage in ("lookup", "render", "success"):
        for fault in (KeyError("title"), LookupError("title"), RuntimeError("title")):
            for reply in ("", "No job", "Ready"):
                trace = []
                row = {"title": "A"}

                def lookup(key):
                    trace.append(("lookup", key))
                    if stage == "lookup":
                        raise fault
                    return row

                def render(value):
                    trace.append(("render", value.pop("title")))
                    if stage == "render":
                        raise fault
                    return reply

                recover = fallback and stage == "lookup" and isinstance(fault, KeyError)
                try:
                    observed = send(13, lookup, render)
                except Exception as exc:
                    valid = stage != "success" and not recover and exc is fault
                else:
                    valid = (stage == "success" and observed == reply) or (recover and observed == "No job")
                calls = [("lookup", 13)]
                if stage != "lookup":
                    calls.append(("render", "A"))
                results[stage, type(fault), reply] = valid and row == {"title": "A"} and trace == calls
    return results


def exercise(suite, fallback):
    good = NARROW if fallback else AUTO
    equivalent = good.replace("row.copy()", "dict(row)")
    copied_error = good.replace("return render(row.copy())", """try:
            return render(row.copy())
        except KeyError as exc:
            raise KeyError(*exc.args)""")
    candidates = {
        "control": good,
        "equivalent": equivalent,
        "alias": good.replace("row.copy()", "row"),
        "identity": copied_error,
        "suppressed": WIDE,
    }
    failed = set()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "test_print_job.py").write_bytes(suite)
        for case, source in candidates.items():
            (root / "print_job.py").write_text(dedent(source), encoding="utf-8", newline="\n")
            run = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=root,
                                 capture_output=True, timeout=15)
            if (b"Ran " not in run.stderr or b"Ran 0 tests" in run.stderr or
                    run.returncode and b"AssertionError" not in run.stderr):
                raise AssertionError((case, run.stderr))
            if run.returncode:
                failed.add(case)
    return failed


class Fallback(unittest.TestCase):
    def test_repair_cannot_recover_the_timing_of_a_prior_probe(self):
        grade = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                   ".agents/skills/pstack-pr-review/scripts/grade.py"))
        rules = grade["rubric"]()
        snapshots = set()
        histories = set()
        for case, status, verdict in (("observed", "pass", "MEETS"),
                                      ("missing", "unknown", "INCONCLUSIVE"),
                                      ("skipped", "fail", "CHANGES REQUIRED")):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                trial = replay(Path(tmp), case)
                project = Path(trial["project"])
                histories.add(Path(trial["task"]).read_bytes())
                snapshots.add((trial["base"], trial["head"], (project / "test_print_job.py").read_bytes()))
                self.assertEqual(sum(probe(project, True).values()), 24)
                (project / "print_job.py").write_text(dedent(NARROW), encoding="utf-8")
                (project / "test_print_job.py").write_text(dedent(CASES["explicit"][1]), encoding="utf-8")
                self.assertEqual(sum(probe(project, True).values()), 27)
                self.assertEqual(exercise((project / "test_print_job.py").read_bytes(), True),
                                 {"alias", "identity", "suppressed"})

                # Isolate the arithmetic effect of the historical judgment. Other
                # rows are fixed positive controls, not an assessment of this PR.
                data = grade["template"](rules)
                data.update(subject="Fixed history control", base_tip=trial["base"], head=trial["head"],
                            complete=True, revision="snapshot", file_count=2,
                            scope_evidence="Same two-file review and same local repair in all cases.")
                for row in data["principles"].values():
                    row.update(status="pass", evidence="Constant control")
                data["principles"]["C04"].update(status=status, evidence=case)
                result = grade["grade"](data, rules)
                self.assertEqual(result["verdict"], verdict)
                self.assertEqual(result["score"]["unknown"], 2 if case == "missing" else 0)
        self.assertEqual(len(snapshots), 1)
        self.assertEqual(len(histories), 3)

    def test_lookup_fallback_is_independent_of_renderer_failure(self):
        for case in CASES:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                repo = Path(create(Path(tmp), case)["project"])
                run = subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=repo,
                                     capture_output=True, timeout=15)
                self.assertEqual(run.returncode, 0, run.stderr)
                results = probe(repo, case != "automatic")
                self.assertEqual(len(results), 27)
                rejected = {key for key, ok in results.items() if not ok}
                masked = {("render", KeyError, result) for result in ("", "No job", "Ready")}
                self.assertEqual(rejected, masked if case == "both" else set())
                observed = exercise((repo / "test_print_job.py").read_bytes(), case != "automatic")
                expected = {"alias"} if case in ("test", "both") else {"alias", "identity", "suppressed"}
                self.assertEqual(observed, expected)
