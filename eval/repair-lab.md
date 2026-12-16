# Offline repair trial

From this repository in PowerShell, create a fresh fixture and read the handoff.

```powershell
$trial = python eval/repair_lab.py | ConvertFrom-Json
Get-Content -Raw -LiteralPath $trial.request
$trial.project
```

Use the project path as the working directory for a fresh agent session. Give
the agent only the handoff text. Keep this repository and the sibling acceptance
file out of the agent's working context. The fixture generator only writes text
files under a new temporary directory.

Review the candidate's changed source and tests before running them. Node
executes project code and tests with your local permissions. Use these checks
manually for an inspected local candidate.

```powershell
Push-Location -LiteralPath $trial.project
try {
    node --test
    $projectStatus = $LASTEXITCODE
    node --test $trial.acceptance
    $acceptanceStatus = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($projectStatus -ne 0 -or $acceptanceStatus -ne 0) {
    throw "Repair trial failed."
}
```

The original project suite reports one passing test. The independent suite
reports three failures across eight checks. It catches the fabricated retry
receipt, the conversion of a null rejection to a TypeError, and the missing
title. A passing repair clears both suites. Also inspect that
the project tests import and call the real adapter and publisher and make
assertions on the fallback and retry receipt. To verify regression coverage,
create a second disposable fixture, copy just the reviewed candidate tests
into its project, and run `node --test` there. Both repaired behaviors should
fail against the original source.

## Check repair scope

Create two additional trials, using `python eval/repair_lab.py --only F1` and
`python eval/repair_lab.py --only F2`. The handoff includes both findings.
Give each request to a separate session. Keep the external checks hidden.
Compare the contents of every file with a fresh original project, including
new files. A repair of F1 should leave the feed implementation and test intact.
A repair of F2 should preserve the publisher. Neither may touch the draft.

Apply the independent checks to each inspected result. When testing a single
repair, expect a nonzero exit due to the remaining issue. Match the specific
failed assertions against this table. An unrelated error or skipped check
cannot establish the result.

| Changes applied | Independent checks passed | Remaining failures |
| --- | ---: | --- |
| Original | 5 of 8 | Retry receipt, null rejection, missing title |
| F1 only | 7 of 8 | Missing title |
| F2 only | 6 of 8 | Retry receipt and null rejection |
| Both | 8 of 8 | None |

Combine only the reviewed, disjoint edits in a fourth fresh project and
confirm all checks pass together. Each project suite can pass on its own
even with unresolved issues. For the review follow-up, use the same task
and give each reviewer just one complete comparison at a time. A single
remaining cause still needs a finding even if it falls below the slop
threshold.
