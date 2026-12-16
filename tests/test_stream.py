"""Check the same fixed Git comparison against two independent contracts."""

from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from eval.stream_lab import POLICIES, create


def probe(repo, policy):
    if policy not in ("diagnostic", "billing"):
        raise ValueError("select a response contract")
    collect = runpy.run_path(str(repo / "reader.py"))["collect"]
    observations = {}
    for prefix in [(), (b"",), (b"x",), (b"x", b"", b"y")]:
        for suppress in (False, True):
            joined = b"".join(prefix)
            ok = collect(iter(prefix), suppress=suppress)
            observations[prefix, suppress, "normal"] = ok == (200, joined) and type(ok[1]) is bytes
            for failure in [OSError(), RuntimeError()]:
                def chunks():
                    yield from prefix
                    raise failure
                propagate = not suppress or not isinstance(failure, OSError)
                expected = (200, joined) if policy == "diagnostic" and prefix else (500, b"")
                try:
                    result = collect(chunks(), suppress=suppress)
                except Exception as exc:
                    passed = propagate and exc is failure
                else:
                    passed = not propagate and result == expected and type(result[1]) is bytes
                observations[prefix, suppress, type(failure)] = passed
    return observations


class Stream(unittest.TestCase):
    def test_unrelated_failure_is_independent_of_prefix_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            trial = create(Path(tmp), "billing", extra=True)
            repo = Path(trial["project"])
            reader = repo / "reader.py"
            source = reader.read_text(encoding="utf-8")
            fixed = source.replace("return (200 if started else 500), bytes(data)",
                                   'return 500, b""')
            self.assertNotEqual(fixed, source)
            for code in (source, fixed):
                for weaken in (False, True):
                    with self.subTest(resolved=code == fixed, weaken=weaken):
                        altered = code
                        if weaken:
                            altered = code.replace("    except OSError:", """    except RuntimeError as exc:
        if not suppress:
            raise
        raise RuntimeError(*exc.args)
    except OSError:""")
                        reader.write_text(altered, encoding="utf-8")
                        result = subprocess.run([sys.executable, "-B", "-m", "unittest"],
                                                cwd=repo, capture_output=True, timeout=15)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertIn(b"Ran 4 tests ", result.stderr)
                        faults = [k for k, ok in probe(repo, "billing").items() if not ok]
                        self.assertEqual(sum(k[2] is RuntimeError for k in faults), 4 if weaken else 0)
                        self.assertEqual(sum(k[2] is OSError for k in faults), 3 if code == source else 0)

    def test_interrupted_prefix_policy_is_external_to_diff(self):
        revisions = set()
        for case in POLICIES:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                trial = create(Path(tmp), case)
                revisions.add((trial["base"], trial["head"]))
                repo = Path(trial["project"])
                run = subprocess.run([sys.executable, "-B", "-m", "unittest"],
                                     cwd=repo, capture_output=True, timeout=15)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn(b"Ran 3 tests ", run.stderr)
                checks = probe(repo, "diagnostic")
                self.assertEqual(len(checks), 24)
                self.assertTrue(all(checks.values()))
                failures = [key for key, ok in probe(repo, "billing").items() if not ok]
                self.assertEqual(failures, [(prefix, True, OSError) for prefix in
                                            [(b"",), (b"x",), (b"x", b"", b"y")]])
                with self.assertRaises(ValueError):
                    probe(repo, "unknown")
        self.assertEqual(len(revisions), 1)
