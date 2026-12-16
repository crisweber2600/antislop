"""Calculate a PStack score from an evidence ledger. Does not read or execute a PR."""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "SKILL.md"
GROUP_SIZES = {"C": 10, "A": 6, "V": 5, "D": 2, "M": 1}
ALWAYS = {"C01", "C06", "V01"}
STATUSES = ("pass", "partial", "fail", "unknown", "na")


def rubric(path=SKILL):
    """The skill table owns both the human and programmatic weights."""
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| [A-Z]\d+ ", line):
            continue
        key, name, weight, trigger = (cell.strip() for cell in line.strip("|").split("|"))
        if key in rows or not name or not trigger or not re.fullmatch(r"[1-9][0-9]?", weight):
            raise ValueError(f"invalid rubric row {key}")
        rows[key] = (name, int(weight))
    expected = {f"{group}{i:02}" for group, size in GROUP_SIZES.items() for i in range(1, size + 1)}
    if set(rows) != expected or sum(weight for _, weight in rows.values()) != 100:
        raise ValueError("expected all 24 principles with positive weights totaling 100")
    return rows


def template(rows):
    return {
        "subject": "", "base_tip": "", "head": "",
        "revision": "", "file_count": None, "complete": None, "scope_evidence": "",
        "principles": {key: {"status": "", "evidence": ""} for key in rows},
    }


def exact_keys(data, expected, where):
    if not isinstance(data, dict):
        raise ValueError(f"{where} must be a JSON object")
    missing = expected.keys() - data.keys()
    if missing:
        raise ValueError(f"{where} missing {', '.join(sorted(missing))}")
    if data.keys() - expected.keys():
        raise ValueError(f"{where} contains unexpected keys. Compare it with --template")


def has_text(value):
    """Require a base character without rewriting multilingual evidence."""
    if not isinstance(value, str) or re.search(r"[\ud800-\udfff]", value):
        return False
    return any(unicodedata.category(ch)[0] in "LNPS" for ch in value)


def grade(data, rows):
    exact_keys(data, template(rows), "ledger")
    for field in ("subject", "scope_evidence"):
        if not has_text(data[field]):
            raise ValueError(f"missing {field}")
    for field in ("base_tip", "head"):
        if not has_text(data[field]) or not re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", data[field]):
            raise ValueError(f"{field} needs a full Git commit ID")
        if int(data[field], 16) == 0:
            raise ValueError(f"{field} cannot be the null object")
    if len(data["head"]) != len(data["base_tip"]) or data["head"].lower() == data["base_tip"].lower():
        raise ValueError("use distinct commits with the same hash format")
    if data["revision"] not in ("snapshot", "rechecked", "stale", "unverified"):
        raise ValueError("revision must be snapshot, rechecked, stale or unverified")
    if type(data["complete"]) is not bool:
        raise ValueError("complete must be true or false")
    if type(data["file_count"]) is not int or data["file_count"] < 0:
        raise ValueError("file_count must be the nonnegative number of changed files inspected")

    exact_keys(data["principles"], rows, "principles")
    totals = Counter()
    ledger = []
    for key, (name, weight) in rows.items():
        entry = data["principles"][key]
        exact_keys(entry, {"status": "", "evidence": ""}, key)
        status = entry["status"]
        if status not in STATUSES or (key in ALWAYS and status == "na"):
            raise ValueError(f"invalid status for {key} ({', '.join(STATUSES)}, no na for C01/C06/V01)")
        if not has_text(entry["evidence"]):
            raise ValueError(f"{key} needs evidence, a missing check or an exclusion reason")
        totals[status] += weight
        ledger.append({"id": key, "principle": name, "weight": weight, **entry})

    reviewable = data["revision"] in ("snapshot", "rechecked") and data["file_count"] > 0
    complete = reviewable and data["complete"]
    if not reviewable:
        verdict = "INCONCLUSIVE"
    elif totals["fail"]:
        verdict = "CHANGES REQUIRED"
    elif not complete or totals["unknown"]:
        verdict = "INCONCLUSIVE"
    elif totals["partial"]:
        verdict = "MINOR GAPS"
    else:
        verdict = "MEETS"

    answer = "undetermined"
    if verdict == "MEETS":
        answer = "yes"
    elif reviewable and (totals["partial"] or totals["fail"]):
        answer = "no"

    score = counts = None
    if complete:
        statuses = Counter(row["status"] for row in ledger)
        counts = {
            "applicable": len(ledger) - statuses["na"],
            "by_status": {status: statuses[status] for status in STATUSES},
        }
        possible = 100 - totals["na"]
        unknown = totals["unknown"]
        earned = totals["pass"] + totals["partial"] / 2
        score = {
            "earned": earned, "applicable": possible, "unknown": unknown,
            "coverage_pct": round(100 * (possible - unknown) / possible, 2),
            "min_pct": round(100 * earned / possible, 2),
            "max_pct": round(100 * (earned + unknown) / possible, 2),
        }
    return {
        "verdict": verdict, "meets_all_applicable": answer, "score": score, "counts": counts,
        **{k: v for k, v in data.items() if k != "principles"},
        "ledger": ledger,
    }


def reject_duplicates(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--template", action="store_true", help="print a blank JSON review ledger")
    source.add_argument("review", nargs="?", help="UTF-8 JSON ledger file, or - for stdin")
    args = parser.parse_args()
    try:
        rows = rubric()
        if args.template:
            result = template(rows)
        else:
            raw = sys.stdin.buffer.read() if args.review == "-" else Path(args.review).read_bytes()
            result = grade(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=reject_duplicates), rows)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, RecursionError) as error:
        parser.exit(2, f"grade: {error}\n")


if __name__ == "__main__":
    main()
