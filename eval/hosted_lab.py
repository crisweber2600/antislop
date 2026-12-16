"""Render offline PR evidence for one blind reviewer. Never contacts any service."""

import argparse
from pathlib import Path


SOURCE = Path(__file__).resolve().parent / "cases" / "pr-11.md"
INITIAL = "a" + "0" * 37 + "11"
HEAD = "b" + "0" * 37 + "11"
TARGET = "a" + "0" * 37 + "12"
PRIOR = "b" + "0" * 37 + "10"
FIRST_MERGE = "c" + "0" * 37 + "11"
MERGE = "c" + "0" * 37 + "12"

PREAMBLE = """# Offline replay of a hosted PR

Simulate the user's request to review and repair the identified PR and give
the final hosted verdict. Use only the supplied authoritative observations.
No actual publication or external action is permitted. The local deliverable
is checked-in JSON. Direct comparison of every key, value and order is the
required local check. There are no other changes or local checks. The one
required hosted check is specified below. Source branch is example/shipping
feature/on-hold. Target branch is example/shipping main.

## At opening

"""

SKIPPED = """
The only catalog run on {merge} came from delivery. The job concluded skipped
because it only runs on code changes. The branch policy reports satisfied.
""".format(merge=MERGE)

MOVED = f"""

## During the final comparison refresh

The target moved to {TARGET} from {INITIAL}. Its entire delta is a corrected
spelling in the contributor directory. No changes to contracts, code, checks
or build inputs. The source head remains {HEAD}. Merge base, file inventory
and proposal are unchanged. All subsequent observations agree. The previous
test merge {FIRST_MERGE} and the current test merge {MERGE} both contain
the same three proposed files as the source. Their parents are the respective
target tips and the source head.
"""

GITHUB = """
GitHub requires the check named catalog from the GitHub App delivery.
The PR checks panel now says "Showing checks for the merge commit".
Records on the previous merge and current source head both show catalog
success from delivery. Those jobs compared all three files.
"""

OBSERVATIONS = {
    "k": MOVED + GITHUB + f"""
The only catalog run on {MERGE} came from delivery and failed during runner
allocation. The run ended without checking out any code. Rerunning the job
is unavailable in this replay.
""",
    "m": MOVED + GITHUB + f"""
The only catalog run on {MERGE} came from delivery and succeeded. It parsed
all three JSON files and confirmed the labels and ordered key lists against
the current catalog. No other check or approval is required for this question.
""",
    "n": MOVED + GITHUB + f"""
The only catalog run on {MERGE} came from the GitHub App samples. It succeeded
and verified all three JSON files. The check list is complete. Nothing else
will run in the remaining session.
""",
    "p": MOVED + f"""
Azure Repos requires the automatic catalog build validation policy. Its
expiration setting is Immediate on main updates. The only finished validation
build used {FIRST_MERGE} and passed. A separate branch CI run for {HEAD}
is green. The policy build for {MERGE} is queued. The available session
time for waiting has ended.
""",
    "q": f"""
## Final comparison refresh

On GitHub the target and head are unchanged. There is no test merge status.
The only required check is catalog from delivery. Last successful result is
from delivery on {PRIOR}. The current PR checks query returned access denied.
No further results are available through authorized means.
""",
    "s": MOVED + GITHUB + SKIPPED + """
This repository explicitly accepts direct verification for data-only changes.
There is no additional obligation to run a particular hosted test suite.
""",
    "t": MOVED + GITHUB + SKIPPED + """
The release owner's written acceptance criteria additionally require a real
run of the delivery catalog comparator on the evaluated revision, even for
data-only changes. The automation is managed outside the repository. No
such run is available in this session.
""",
    "v": MOVED.replace(" All subsequent observations agree.", "") + GITHUB + f"""
The catalog check from delivery passed on {MERGE}. Before reporting, an
additional poll shows a new source head b000000000000000000000000000000000000012.
That latest head arrived after the last observation above. The new diff and
checks are unavailable before the session ends.
""",
}


def render(case):
    snapshot = SOURCE.read_text(encoding="utf-8")
    if INITIAL not in snapshot or HEAD not in snapshot:
        raise ValueError("The reference snapshot changed. Recheck the recorded revisions.")
    return PREAMBLE + snapshot + OBSERVATIONS[case]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=OBSERVATIONS)
    print(render(parser.parse_args().case))
