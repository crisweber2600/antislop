import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / ".agents/skills/pstack-pr-review/scripts/grade.py"
spec = importlib.util.spec_from_file_location("grade", SCRIPT)
grade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grade)


def cli(*args, data=b""):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], input=data, capture_output=True)


class Scoring(unittest.TestCase):
    def setUp(self):
        self.rows = grade.rubric()
        self.review = grade.template(self.rows)
        self.review.update(subject="Synthetic arithmetic control", base_tip="a" * 40, head="b" * 40,
                           revision="snapshot", complete=True, file_count=1, scope_evidence="Entire fixed comparison")
        self.entries = self.review["principles"]
        for key, item in self.entries.items():
            item.update(status="pass", evidence=f"Arithmetic control for {key}")

    def result(self):
        return grade.grade(self.review, self.rows)

    def test_complete_ledger_via_cli(self):
        blank = cli("--template")
        self.assertEqual(blank.returncode, 0, blank.stderr)
        self.assertEqual(len(json.loads(blank.stdout)["principles"]), 24)
        result = cli("-", data=json.dumps(self.review).encode())
        self.assertEqual(result.returncode, 0, result.stderr)
        record = json.loads(result.stdout)
        self.assertEqual(record["verdict"], "MEETS")
        self.assertEqual(record["meets_all_applicable"], "yes")
        self.assertEqual(record["score"]["min_pct"], 100)
        self.assertEqual(sum(row["weight"] for row in record["ledger"]), 100)

    def test_inherited_score_cards_match_published_key(self):
        folder = Path(__file__).resolve().parents[1] / "eval"
        cards = (folder / "score-cards.md").read_text(encoding="utf-8")
        key = (folder / "expectations.md").read_text(encoding="utf-8").split("## Inherited scores\n")[1]
        for case in "ABC":
            with self.subTest(case=case):
                for entry in self.entries.values():
                    entry["status"] = "na"
                line = cards.split(f"## {case}\n")[1].strip().splitlines()[0]
                for group in line.rstrip(".").split(". "):
                    status, *ids = group.split()
                    for item in ids:
                        self.assertEqual(self.entries[item]["status"], "na")
                        self.entries[item]["status"] = status.lower()
                outcome = self.result()
                score = outcome["score"]
                weights = [sum(row["weight"] for row in outcome["ledger"] if row["status"] == status)
                           for status in ("pass", "partial", "fail", "unknown", "na")]
                bounds = sorted({score["min_pct"], score["max_pct"]})
                expected = [case, str(outcome["counts"]["applicable"]), " / ".join(map(str, weights)),
                            f"{score['earned']:g}/{score['applicable']}", f"{score['coverage_pct']:g}%",
                            "–".join(f"{bound:g}" for bound in bounds) + "%", outcome["verdict"],
                            outcome["meets_all_applicable"].capitalize()]
                self.assertIn("| " + " | ".join(expected) + " |", key.splitlines())

    def test_one_failure_can_never_be_averaged_away(self):
        for key, (_, weight) in self.rows.items():
            with self.subTest(key=key):
                self.entries[key]["status"] = "fail"
                outcome = self.result()
                self.assertEqual(outcome["verdict"], "CHANGES REQUIRED")
                self.assertEqual(outcome["meets_all_applicable"], "no")
                self.assertEqual(outcome["score"]["max_pct"], 100 - weight)
                self.entries[key]["status"] = "pass"

    def test_handoff_headline_can_disagree_with_rows_or_hide_equal_weight_swap(self):
        from eval.report_lab import create

        candidates = set()
        for case in ("clean", "shift", "swap"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                trial = create(root, case)
                tests = Path(trial["project"]) / "test_stops.py"
                candidates.add((trial["base"], trial["head"], tests.read_bytes()))
                seen = set()
                for line in (root / "draft-review.md").read_text(encoding="utf-8").splitlines():
                    if not line.startswith("| ") or line.startswith(("| ID", "| ---")):
                        continue
                    key, weight, status, proof = line[2:-2].split(" | ")
                    self.assertNotIn(key, seen)
                    seen.add(key)
                    self.assertEqual(int(weight), self.rows[key][1])
                    self.entries[key].update(status=status, evidence=proof)
                self.assertEqual(seen, set(self.rows))
                result = self.result()
                score = result["score"]
                self.assertEqual((score["earned"], score["applicable"]),
                                 (47, 64) if case == "shift" else (56, 56))
                self.assertEqual(result["verdict"], "CHANGES REQUIRED" if case == "shift" else "MEETS")
                self.assertEqual(self.entries["A01"]["status"], "na" if case == "swap" else "pass")
        self.assertEqual(len(candidates), 1)

    def test_principle_counts_are_distinct_from_weighted_points(self):
        selected = {"C01", "C06", "V01", "V02", "V04"}
        for key, item in self.entries.items():
            item["status"] = "pass" if key in selected else "na"
        report = self.result()
        self.assertEqual(report["score"]["applicable"], 33)
        self.assertEqual(report["counts"], {
            "applicable": 5,
            "by_status": {"pass": 5, "fail": 0, "partial": 0, "unknown": 0, "na": 19},
        })
        for key, status in (("V01", "unknown"), ("V02", "fail"), ("V04", "partial")):
            self.entries[key]["status"] = status
        report = self.result()
        self.assertEqual(report["counts"]["applicable"], 5)
        self.assertEqual(report["counts"]["by_status"],
                         {"pass": 2, "fail": 1, "partial": 1, "unknown": 1, "na": 19})
        self.assertEqual(report["score"]["unknown"], 10)
        self.review["revision"] = "stale"
        self.assertIsNone(self.result()["counts"])
        self.review.update(revision="snapshot", complete=False)
        self.assertIsNone(self.result()["counts"])

    def test_exclusions_do_not_award_credit_and_gaps_are_half(self):
        for key in self.entries:
            if key not in grade.ALWAYS:
                self.entries[key]["status"] = "na"
        self.entries["C01"]["status"] = "partial"
        report = self.result()
        self.assertEqual(report["verdict"], "MINOR GAPS")
        self.assertEqual(report["meets_all_applicable"], "no")
        self.assertEqual(report["score"], dict(earned=17.5, applicable=20, unknown=0,
                                               coverage_pct=100, min_pct=87.5, max_pct=87.5))
        self.entries["V01"]["status"] = "unknown"
        report = self.result()
        self.assertEqual(report["verdict"], "INCONCLUSIVE")
        self.assertEqual(report["meets_all_applicable"], "no")
        self.assertEqual(report["score"], dict(earned=7.5, applicable=20, unknown=10,
                                               coverage_pct=50, min_pct=37.5, max_pct=87.5))

    def test_mixed_evidence_range_and_priority(self):
        self.review["revision"] = "rechecked"
        self.entries["V01"]["status"] = "unknown"
        self.entries["M01"]["status"] = "na"
        result = self.result()
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        self.assertEqual(result["meets_all_applicable"], "undetermined")
        self.assertEqual(result["score"]["coverage_pct"], 89.8)
        self.assertEqual(result["score"]["min_pct"], 89.8)
        self.assertEqual(result["score"]["max_pct"], 100)
        self.entries["A03"]["status"] = "fail"
        result = self.result()
        self.assertEqual(result["verdict"], "CHANGES REQUIRED")
        self.assertEqual(result["score"]["max_pct"], 94.9)

    def test_all_unknown_never_appears_as_a_pass(self):
        for item in self.entries.values():
            item["status"] = "unknown"
        result = self.result()
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        self.assertEqual(result["score"]["coverage_pct"], 0)
        self.assertEqual(result["score"]["min_pct"], 0)
        self.assertEqual(result["score"]["max_pct"], 100)

    def test_score_ranges_match_resolved_ledgers(self):
        rng = random.Random(218)
        for _ in range(256):
            for key, item in self.entries.items():
                states = ["pass", "partial", "fail", "unknown"]
                if key not in grade.ALWAYS:
                    states.append("na")
                item["status"] = rng.choice(states)
            result = self.result()
            counts = result["counts"]
            self.assertEqual(sum(counts["by_status"].values()), 24)
            self.assertEqual(counts["applicable"], 24 - counts["by_status"]["na"])
            for status, count in counts["by_status"].items():
                self.assertEqual(count, sum(item["status"] == status for item in self.entries.values()))
            report = result["score"]
            unresolved = [k for k, v in self.entries.items() if v["status"] == "unknown"]
            applicable = sum(weight for k, (_, weight) in self.rows.items()
                             if self.entries[k]["status"] != "na")
            pending = sum(self.rows[k][1] for k in unresolved)
            self.assertEqual(report["applicable"], applicable)
            self.assertEqual(report["unknown"], pending)
            coverage = Fraction(100 * (applicable - pending), applicable)
            self.assertEqual(report["coverage_pct"], float(round(coverage, 2)))
            for status, endpoint in (("fail", "min_pct"), ("pass", "max_pct")):
                for key in unresolved:
                    self.entries[key]["status"] = status
                resolved = self.result()["score"]
                self.assertEqual(resolved["coverage_pct"], 100)
                self.assertEqual(resolved["min_pct"], report[endpoint])
                self.assertEqual(resolved["max_pct"], report[endpoint])
                points = {"pass": 2, "partial": 1, "fail": 0, "na": 0}
                halves = sum(points[self.entries[k]["status"]] * weight
                             for k, (_, weight) in self.rows.items())
                self.assertEqual(report[endpoint], float(round(Fraction(50 * halves, applicable), 2)))

    def test_stale_or_incomplete_never_issues_numeric_score(self):
        self.review["complete"] = False
        self.assertEqual(self.result()["verdict"], "INCONCLUSIVE")
        self.assertIsNone(self.result()["score"])
        self.entries["V01"]["status"] = "fail"
        self.assertEqual(self.result()["verdict"], "CHANGES REQUIRED")
        self.assertIsNone(self.result()["score"])
        self.review["complete"] = True
        for revision in ("unverified", "stale"):
            self.review["revision"] = revision
            self.assertEqual(self.result()["verdict"], "INCONCLUSIVE")
            self.assertEqual(self.result()["meets_all_applicable"], "undetermined")
            self.assertIsNone(self.result()["score"])

    def test_withheld_scores_retain_revision_scoped_evidence_via_cli(self):
        self.entries["V01"].update(status="fail", evidence="archive.py returns True on OSError")
        self.entries["V04"].update(status="fail", evidence="test_archive.py asserts a literal")
        for revision, complete, verdict, answer in [
            ("rechecked", False, "CHANGES REQUIRED", "no"),
            ("stale", True, "INCONCLUSIVE", "undetermined"),
        ]:
            with self.subTest(revision=revision):
                self.review.update(revision=revision, complete=complete, file_count=3 if complete else 2,
                                   scope_evidence="Head changed twice" if complete else "Guide unavailable")
                result = cli("-", data=json.dumps(self.review).encode())
                self.assertEqual(result.returncode, 0, result.stderr)
                record = json.loads(result.stdout)
                self.assertEqual((record["verdict"], record["meets_all_applicable"]), (verdict, answer))
                self.assertIsNone(record["score"])
                self.assertIsNone(record["counts"])
                for field in ("revision", "head", "base_tip", "file_count", "complete", "scope_evidence"):
                    self.assertEqual(record[field], self.review[field])
                evidence = {row["id"]: {"status": row["status"], "evidence": row["evidence"]}
                            for row in record["ledger"]}
                self.assertEqual(evidence, self.entries)

    def test_empty_inventory_cannot_pass_or_fail_even_with_distinct_commit_ids(self):
        self.review.update(file_count=0, scope_evidence="Inventory shows no changed files")
        for complete in (True, False):
            for status in ("pass", "fail", "partial"):
                self.review["complete"] = complete
                self.entries["V01"]["status"] = status
                outcome = self.result()
                self.assertEqual(outcome["verdict"], "INCONCLUSIVE")
                self.assertEqual(outcome["meets_all_applicable"], "undetermined")
                self.assertIsNone(outcome["score"])

    def test_missing_file_count_names_the_required_field(self):
        del self.review["file_count"]
        with self.assertRaisesRegex(ValueError, "missing file_count"):
            self.result()

    def test_require_one_reason_per_principle_and_exact_status(self):
        for key in grade.ALWAYS:
            self.entries[key]["status"] = "na"
            with self.assertRaises(ValueError):
                self.result()
            self.entries[key]["status"] = "pass"
        for entry in ({"status": "pass", "evidence": "  "}, {"status": "ok", "evidence": "x"},
                      {"status": "pass", "evidence": "ok", "weight": 0}, None, []):
            self.entries["C02"] = entry
            with self.assertRaises(ValueError):
                self.result()
        del self.entries["C02"]
        with self.assertRaises(ValueError):
            self.result()

    def test_invalid_metadata(self):
        for field, value in (("subject", ""), ("base_tip", "a" * 12), ("head", "0" * 40),
                             ("head", "A" * 40), ("head", "a" * 64), ("complete", "true"),
                             ("complete", 1), ("revision", "current"), ("scope_evidence", False),
                             ("file_count", True), ("file_count", -1), ("file_count", "1"),
                             ("file_count", 1.5), ("file_count", None)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                grade.grade({**self.review, field: value}, self.rows)

    def test_cli_rejects_ambiguous_or_incomplete_ledgers(self):
        good = json.dumps(self.review)
        repeated_id = good.replace('"C08":', '"C08": {"status":"unknown","evidence":"pending"}, "C08":', 1)
        duplicate = good.replace('"status": "pass"', '"status": "fail", "status": "pass"', 1)
        ambiguous = good.replace('"evidence":', r'"evid\u0065nce": "conflict", "evidence":', 1)
        for payload in (b"{}", b"not a ledger", duplicate.encode(), ambiguous.encode(), repeated_id.encode(),
                        cli("--template").stdout):
            proc = cli("-", data=payload)
            self.assertEqual(proc.returncode, 2)
            self.assertIn(b"grade:", proc.stderr)
            self.assertFalse(proc.stdout)
            self.assertNotIn(b"Traceback", proc.stderr)

    def test_invisible_fields_cannot_supply_proof(self):
        for target, key in [(self.review, "subject"), (self.review, "scope_evidence"),
                            (self.entries["V01"], "evidence")]:
            original = target[key]
            for value in ("\u200b", "\ufeff\t\u2060", "\u200d\u0301", "\0", "\x1b", "a\ud800"):
                with self.subTest(key=key, value=ascii(value)):
                    target[key] = value
                    with self.assertRaises(ValueError):
                        self.result()
            target[key] = original
        self.entries["V01"]["evidence"] = "\u200b"
        proc = cli("-", data=json.dumps(self.review).encode())
        self.assertEqual(proc.returncode, 2)
        self.assertIn(b"V01", proc.stderr)
        self.assertFalse(proc.stdout)

    def test_multilingual_text_and_bom_are_preserved(self):
        self.review["subject"] = "área/日本語 #5"
        self.review["scope_evidence"] = "مراجعة\nملفّ واحد"
        self.entries["V01"]["evidence"] = "Cafe\u0301\t\U0001f469\u200d\U0001f4bb"
        proc = cli("-", data=json.dumps(self.review, ensure_ascii=False).encode("utf-8-sig"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["subject"], self.review["subject"])
        self.assertEqual(result["scope_evidence"], self.review["scope_evidence"])
        row = next(row for row in result["ledger"] if row["id"] == "V01")
        self.assertEqual(row["evidence"], self.entries["V01"]["evidence"])

    def test_rubric_rejects_drift_but_supports_rebalancing(self):
        original = grade.SKILL.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "SKILL.md"
            for broken in (original.replace("| C02 |", "| C01 |"), original.replace("| C03 |", "| C11 |"),
                           original.replace("| 10 |", "| 11 |"), original.replace("| 10 |", "| 0 |")):
                path.write_text(broken, encoding="utf-8")
                with self.assertRaises(ValueError):
                    grade.rubric(path)
            path.write_text(original.replace("| 10 |", "| 9 |").replace("| 5 |", "| 6 |", 1),
                            encoding="utf-8")
            self.assertEqual(grade.rubric(path)["V01"][1], 9)
            self.assertEqual(grade.rubric(path)["C01"][1], 6)
