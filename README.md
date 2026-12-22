# PStack review and repair for Devin

Use the [skill map][map] to choose a command and see how it works.

[map]: #skill-map

## Review and fix a PR with one command

Install **one** package. Extract the ZIP into a staging folder. Enable hidden files to see `.agents`. Check for existing skills with the same names.

- **pstack-pr-loop.zip** contains [the standalone loop](.agents/skills/pstack-pr-loop/SKILL.md), its licenses and a start guide. It includes blast radius analysis and regression tests on every round and needs no sibling skills or Python helpers.
- **pstack-regression.zip** pairs [regression review](.agents/skills/pstack-regression/SKILL.md) with [regression repair](.agents/skills/pstack-fix-regression/SKILL.md). Install both before starting the session. The [guide](REGRESSION.md) shows the review and optional follow-up.
- **pstack-devin.zip** includes the loop plus the seven individual skills, optional Python helpers, two examples and this guide. Copy all eight skill folders for access to every command.

For a personal installation, open [Devin Customize](https://docs.devin.ai/product-guides/skills), choose **Skills → Myself** and create a skill with the complete contents of `.agents/skills/pstack-pr-loop/SKILL.md`, including the YAML header. Keep the license files. For repository installation, commit the desired skill folders with their licenses under `.agents/skills/` in a trusted repository Devin will clone.

Start a fresh Devin session with the PR repository available. If the command is missing, check the selected scope in Customize or verify the trusted skill repository and branch were cloned. [Devin scans repository skills on the checked-out branch](https://docs.devin.ai/product-guides/skills#skill-discovery). Avoid loading a modified copy from the proposal under review.

Devin needs the full comparison, Git, a writable checkout and the project's test tools for local repairs. Replace the example with the PR URL. The report includes a patch or the candidate's location.

```text
@skills:pstack-pr-loop https://github.com/OWNER/REPO/pull/123
```

To authorize Devin to publish verified repairs to **that PR's existing source branch** and then recheck the published PR, add `--update-pr` to your request. This option belongs to the skill.

```text
@skills:pstack-pr-loop https://github.com/OWNER/REPO/pull/123 --update-pr
```

The loop scores [all 24 principles][principles] and checks seven slop categories separately. It groups duplicate findings by cause, fixes each supported issue, verifies each obligation and repeats **both whole-PR reviews and regression probes** after repairs. A lone problem stays in the queue even when the slop verdict is NO. It skips unnecessary edits on a clean PR. [Devin retains activated skills in a session](https://docs.devin.ai/product-guides/skills#how-devin-uses-skills). Run the loop by itself in a new session. Its review and repair limits are instructions within that session. Repository permissions and branch protections still apply.

[principles]: #how-the-24-principles-help-detect-slop

| Result | What it establishes |
| --- | --- |
| **PASS LOCAL** | The identified candidate meets every applicable principle, has no remaining actionable findings, has a NO slop verdict and passed applicable local checks. The report identifies the candidate and any unpublished edits. |
| **PASS PR** | The actual current PR satisfies the same requirements, including required hosted checks. Publishing requires explicit authorization and a fresh review of the published revision. |
| **BLOCKED** | The report identifies missing proof, access, a decision or a budget limit. It distinguishes local results from unresolved hosted checks. |
| **STALLED** | A confirmed failure persists after all safe remedies. The report identifies the surviving failure and attempts. |

For example, a sweep may deliver three correct files while leaving their original verification order uncertain. Missing required history leaves the loop **BLOCKED**. Recovering the original check records can settle the question. If those records prove the author skipped every intermediate check, verify each unit now and report the original failure as **STALLED** once safe remedies are exhausted. Replaying the work proves what works today.

The command never approves or merges a PR, overrides checks or force-pushes. A successful local repair leaves the hosted branch unchanged by default. Review the returned revision, round history, per-finding proof and final scorecard. For example, a retry that fabricates success needs an actual second attempt. A passing rerun must show that the caller received the real response and a failed second attempt remained visible.

Publishing also requires permission to update the existing source branch and read required checks. The update must be a fast-forward and the provider must check the exact expected source commit as part of the write. Otherwise stop at the local candidate and report the publication blocker. A separate read just before writing can miss a concurrent branch rewind. Examples of expected-head checks include [GitHub's `expectedHeadOid`](https://docs.github.com/en/graphql/reference/commits#createcommitonbranchinput) and [Azure Repos' `oldObjectId`](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/refs/update-refs?view=azure-devops-rest-7.1). Use only a supported workflow that preserves the reviewed file contents and modes.

For a hosted pass the loop checks which revision, policy and check source the provider requires. If [GitHub evaluates a test merge](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks), a successful source-branch job alone is insufficient. On [Azure Repos](https://learn.microsoft.com/en-us/azure/devops/repos/git/branch-policies?view=azure-devops#build-validation), a target update can expire an earlier validation. A run that never executed supplies no behavioral evidence even when a policy allows the skip.

### Working with an existing checkout

The loop preserves unrelated edits and records the proposed files in a manifest. For a checkout with work in progress, use an isolated copy when possible. Local tests found that even an early Git status check can refresh index metadata while staged content stays the same. Skill instructions cannot enforce the order in which a host first inspects a repository. If exact preservation matters, capture the index digest outside the session before the first Git command and compare it again afterward. Never restore a saved index over concurrent work.

## Skill map

The loop runs all seven procedures in one Devin session. For regression testing alone, start with `pstack-regression`. Its optional repair command uses the evidence from that same session.

```mermaid
flowchart LR
    accTitle: Choose a Devin skill
    accDescr: The PR loop handles the full cycle. Individual reviews and repairs are also available. Regression repair follows the regression review in the same session.
    goal{"What do you need?"}
    goal -->|Full cycle| loop(["pstack-pr-loop"])
    goal --> review["Review a change"]
    review -->|24 principles| engineering(["pstack-pr-review"])
    review -->|Slop judgment| slop(["pstack-slop"])
    review -->|Blast radius and tests| regression(["pstack-regression"])
    regression -->|Later request| fixRegression(["pstack-fix-regression"])
    goal --> repair["Fix selected findings"]
    repair -->|Engineering| fix(["pstack-fix-pr"])
    repair -->|Slop| cleanup(["pstack-fix-slop"])
    goal -->|Recheck a repair| verify(["pstack-verify-fix"])
```

Open a workflow diagram and its instructions below.

| Task | Skills |
| --- | --- |
| Run the full cycle | [Review, repair and repeat](.agents/skills/pstack-pr-loop/SKILL.md) |
| Review a change | [Engineering](.agents/skills/pstack-pr-review/SKILL.md) · [Slop](.agents/skills/pstack-slop/SKILL.md) · [Blast radius and regression testing](.agents/skills/pstack-regression/SKILL.md) |
| Fix selected findings | [Engineering repairs](.agents/skills/pstack-fix-pr/SKILL.md) · [Slop repairs](.agents/skills/pstack-fix-slop/SKILL.md) · [Regression repairs](.agents/skills/pstack-fix-regression/SKILL.md) |
| Recheck a repair | [Independent verification](.agents/skills/pstack-verify-fix/SKILL.md) |

## Test for unintended consequences

**What used to work that this change might break?** Use the [regression skill](.agents/skills/pstack-regression/SKILL.md) in a fresh session. It can start from a PR, two commits or pending local changes without a previous review.

```text
@skills:pstack-regression https://github.com/OWNER/REPO/pull/123
```

The review traces changed decisions into unchanged consumers, then runs the affected workflow on the baseline and candidate. Look for actual inputs, outputs and side effects. A green build or code inspection alone leaves a reachable runtime risk **UNPROVEN**. The review reports any missing setup and saves a handoff. Use `--add-tests` to retain test files during review. Product code stays untouched.

For example, a carrier might read a display label instead of the original parcel ID. Both fields exist and the UI works. The blast radius analysis finds the configuration that selects a field. Testing a lowercase ID through the actual carrier exposes the silent change.

**To repair confirmed regressions, wait for the report and send a second message in that same Devin session.**

```text
@skills:pstack-fix-regression
```

The fixer uses the latest matching handoff. To narrow the request, send `@skills:pstack-fix-regression R2` with an ID from the report. It reproduces the failure, keeps a regression test, fixes the cause locally and replays the workflow on the final files. It leaves unrelated work alone and never publishes. Use `pstack-pr-loop` for the full engineering and slop reviews with automatic repairs.

See [invocation examples and a before-and-after report](REGRESSION.md). To reproduce the example from a source checkout with Git and Python 3.10+, run `python -B -m unittest discover -s tests -p test_regression_lab.py -v`. The [fixture](https://github.com/crisweber2600/antislop/blob/main/eval/regression_lab.py) includes two compatible changes, a missing key and a silent configuration error.

## Run only one review

1. Use the full kit for the individual commands below. Both reviewers and the verifier are read-only. Repairs require explicit requests.
2. Start a fresh Devin session with the trusted repository available. Substitute a real PR URL for the example. Use separate sessions for an independent second opinion. Devin keeps activated instructions in the current session. [How Devin discovers and invokes skills](https://docs.devin.ai/product-guides/skills)
3. Check the reported repository and head SHA. Keep the result attached to that revision. A push calls for a new review.

**For all 24 principles, use**

```text
@skills:pstack-pr-review https://github.com/OWNER/REPO/pull/123
```

**For the AI slop judgment, use**

```text
@skills:pstack-slop https://github.com/OWNER/REPO/pull/123
```

For a connected Azure DevOps repository the input can be the full PR URL, for example `https://dev.azure.com/ORG/PROJECT/_git/REPO/pullrequest/123`. Both skills can also inspect a fixed base and head supplied with the complete comparison. Identify the repository and intended change. A pasted excerpt alone cannot receive a clean verdict.

A repository change is optional for a text-only review trial. Use [Devin Customize](https://docs.devin.ai/product-guides/skills) to create a reviewer using its folder name, description and Markdown instructions. The instructions include all rules and the scoring formula. The Python helpers are optional and require the repository files. Keep the included notices with any redistributed copy.

## Repair specific findings

For local edits, the repair skills and loop return a JSON manifest or a link to it outside the checkout. Keep the generated file with the review. A fresh session needs the candidate files and this record. If its workspace is separate, a path on the original machine may be inaccessible.

The manifest records the base and reviewed head IDs. A local repair leaves the head commit unchanged. Its file digests cover the final proposed bytes, including the repair. For example, a PR changes two files and the repair changes just one. Both files still differ from the base, so both appear in the manifest. Only the repaired file has a new digest. An unrelated draft stays outside the manifest.

Record each changed path relative to the repository root, its action from base, Git mode and SHA-256 of the exact final bytes. Include untracked deliverables, mode-only changes and deletions. Mark a deleted path with its former mode and no final digest. For links hash the target text, and for submodules give the commit. Match each path once. A fresh check can confirm a repair even when an earlier check cannot be tied to this snapshot.

Use a fresh Devin session with the original report and the target working copy available. Replace the sample PR and IDs below. Include the reviewed head, exact finding text, path and expected outcome. F1 is local to one report. The slop reviewer assigns separate IDs such as B1 to ordinary bugs so you can select them for engineering repair without counting them toward the slop verdict. If both reviewers identify the same cause, assign one repair and verify each affected obligation. Do not run competing editors on the same files.

| Request | Skill |
| --- | --- |
| Fix one or more engineering violations or gather missing proof | [Engineering repair](.agents/skills/pstack-fix-pr/SKILL.md) has a correction and check for every principle. |
| Fix a low-quality pattern, including an isolated issue under a NO verdict | [Slop repair](.agents/skills/pstack-fix-slop/SKILL.md) covers S1 through S7. |
| Determine which original issues are resolved | [Independent verification](.agents/skills/pstack-verify-fix/SKILL.md) checks the original failure, the candidate and a behavior that must survive. |

```text
@skills:pstack-fix-pr https://github.com/OWNER/REPO/pull/123 Apply engineering findings F1 and F3 from the attached report. Run local regression checks.
```

```text
@skills:pstack-fix-slop https://github.com/OWNER/REPO/pull/123 Fix only F2 from the attached slop report. Preserve the documented fallback.
```

```text
@skills:pstack-verify-fix Compare the original report and reviewed revision with the attached candidate patch. Recheck F1 and F3 independently.
```

All skills that can edit files use Devin's [explicit user trigger](https://docs.devin.ai/product-guides/skills#what-devin-loads-from-a-skill-file). Keep the frontmatter intact. Use only the read-only reviewers for automatic findings. Start engineering and slop repairs in fresh sessions because earlier instructions stay active. Keep regression review and regression repair together in one session. Provide the resulting patch, including new files, to the verifier along with the original comparison.

If you explicitly request only a regression test, a newly failing assertion may be the intended deliverable. The repair should report **regression reproduced, product fix open**, leave the implementation alone and show the expected and actual results.

For example, if an ETEMP retry returns a made-up receipt, a valid repair returns the writer's exact receipt, preserves the second failure and limits attempts to two. The verifier should observe the old test fail for the wrong receipt and the same check pass on the candidate. If only the test changed and the receipt is still wrong, the issue stays OPEN. A fresh full review is needed for a new PR score.

## Read the decision

| Engineering verdict | Meaning |
| --- | --- |
| **MEETS** | Every applicable principle has affirmative evidence on the complete comparison. |
| **MINOR GAPS** | At least one small confirmed shortfall remains. Nothing material failed and coverage is complete. |
| **CHANGES REQUIRED** | A material violation was demonstrated. One failed principle is sufficient, even with a high score. |
| **INCONCLUSIVE** | Missing evidence or revision uncertainty prevents a complete judgment. The report names what to check. |

The [engineering skill](.agents/skills/pstack-pr-review/SKILL.md) owns the weights and applicability rules. The weights are a proposed policy for this kit. [PStack's principle index](https://github.com/cursor/plugins/blob/main/pstack/README.md#principles) supplies the 24 principles. It gives no numerical weighting system.

| Group | Points | Why this allocation |
| --- | ---: | --- |
| Core | 36 | Ten checks cover scope, design, usability, readability and repeatable work. |
| Architecture | 32 | Emphasis falls on invalid inputs, invalid states, duplicate effects and colliding writes. |
| Verification | 28 | Observable evidence carries the largest individual weight, 10 for Prove It Works. |
| Delegation | 2 | A diff seldom contains direct evidence of the agent's working process. |
| Meta | 2 | A recurring correction should leave a durable safeguard. |

Exclude a weight only when the principle does not apply. An unknown remains in the denominator. A partial earns half its weight. For example, of 50 applicable points, 35 passed, 5 were partial and 10 remain unknown. Confirmed points are 37.5/50, coverage is 80%, and the possible score is 75–95%. The verdict is INCONCLUSIVE and the known shortfall already rules out full compliance. Do not compare raw scores across PRs with different applicable checks.

The [slop skill](.agents/skills/pstack-slop/SKILL.md) returns **YES**, **NO** or **INCONCLUSIVE**. YES requires two independent, supported causes with a material cost. If both fall in one category, each must materially violate a distinct obligation. It evaluates the work regardless of who wrote it. A correct concurrency guard can look defensive. An ordinary bug can require changes while the slop verdict stays NO. Neither a keyword list nor an engineering-score cutoff decides this question.

## How the 24 principles help detect slop

Each principle gives the reviewer a question to ask about the change. The numbers in parentheses are engineering points. The slop verdict counts each independent cause once, in the category that best explains it. Before counting a cause, show its consequence and check the strongest legitimate explanation.

**Example.** A PR promises one retry when a delivery service returns `BUSY`. The error handler immediately reports success, so the caller marks an unsent message as delivered. Both A02 and V01 expose that failure. It counts once as **S2 · False success**. Now suppose the test named “retries once” compares `true` with itself. Fixing delivery still leaves a test that cannot catch a broken retry. That independent cause is **S4 · Hollow verification**. Together they support **YES**. With only the first problem and a complete review, the verdict would be **NO** and the delivery bug would still require repair.

Use the examples below to trace a scenario or inspect trusted results. Keep reviews read-only. Run experiments only with trusted code in an isolated copy.

### Core

| Principle (points) | Why it matters | How to check the PR |
| --- | --- | --- |
| C01 · Laziness Protocol (5) | A small request can introduce a second policy owner or bury the fix in unrelated rewrites. | Trace the smallest change that meets the request. Identify duplicate decisions or unrelated edits a reviewer must reconcile. Keep required generated files. |
| C02 · Foundational Thinking (4) | A new lookup can give two parts of the system different answers about the same record. | Follow a read and a write for the same key. If the record changes between them, which value controls the write? |
| C03 · Redesign from First Principles (3) | Patching one entry point can leave another enforcing the old rule. | Apply the new requirement through two existing callers, such as the UI and an import job. Find where their decisions diverge. |
| C04 · Attack the Premise (2) | Repeated fixes can add workarounds while the original assumption goes untested. | After two fixes based on the same assumption fail the same check, look for a prediction and an observation that tested it before the next edit. |
| C05 · Subtract Before You Add (4) | A new guard can hide an obsolete branch that still overrides valid input. | Trace which callers still need the old branch. Try the relevant edge case without it and preserve documented compatibility. |
| C06 · Minimize Reader Load (5) | Pass-through layers and hidden writes obscure which code determines the result. | Trace one output back to its source and list every writer. Check what guarantee each intervening layer adds. |
| C07 · Outcome-Oriented Execution (3) | A migration can claim a phase is complete while a required consumer still depends on the old path. | Compare the phase’s exit criteria with actual consumers. Test rollback and distinguish planned overlap from unfinished work. |
| C08 · Experience First (5) | A control can look finished while the live screen still shows sample data. | Change a real input through the public entry point. Follow it to the displayed result, then check what the user sees when the operation fails. |
| C09 · Exhaust the Design Space (2) | A polished demo can conceal a poor fit for a task whose design is still open. | For a novel design or a choice that depends on feel, look for two or three working alternatives tried on the same task. Skip prescribed choices. |
| C10 · Build the Lever (3) | A one-off demo can hide failures that appear only across combinations of inputs. | Rerun the project’s tool on a difficult case. For a comparator, change each output separately and omit an input. Check that it detects each problem. |

### Architecture

| Principle (points) | Why it matters | How to check the PR |
| --- | --- | --- |
| A01 · Model the Domain (6) | A value can appear in a menu even though the server rejects it. | Trace one new catalog key through storage, display, submission and acceptance. Check the actual key separately from its label. |
| A02 · Boundary Discipline (7) | A fallback can make a failed read look like a successful empty result. | Compare a valid empty response, malformed input and a service failure. Follow each to the caller and check which distinctions the contract promises. |
| A03 · Type System Discipline (5) | A cast can silence the compiler while an invalid value reaches a consumer. | Try a value outside the declared type. For IDs of the same type, use distinct values so a swap becomes visible. |
| A04 · Make Operations Idempotent (6) | A retry can repeat a write or return a receipt for work that never persisted. | Lose the response after a write, then replay the same request. Check the stored effect and receipt. A genuinely new request with equal inputs must still work. |
| A05 · Migrate Callers Then Delete Legacy APIs (3) | An internal replacement can leave two implementations that maintainers must keep in sync. | Search callers, aliases and tests for the old API. Identify any supported external consumer before recommending removal. |
| A06 · Separate Before Serializing Shared State (5) | A global lock can delay unrelated work while two writers elsewhere still overwrite each other. | Overlap two writes to the same key and one to another key. Check the stored results and whether independent work can proceed. |

### Verification

| Principle (points) | Why it matters | How to check the PR |
| --- | --- | --- |
| V01 · Prove It Works (10) | A green build can leave the requested behavior completely untested. | Exercise the entry point at the reviewed revision or compare the delivered artifact with its source. Missing proof leaves the result unknown. A demonstrably missing deliverable fails. |
| V02 · Fix Root Causes (6) | A display workaround can hide bad data that an export still consumes. | Reproduce the failure, trace the first incorrect decision and check a second consumer that depends on it. |
| V03 · Sequence Work into Verifiable Units (3) | A final green run can hide which steps of a migration went unchecked. | Match each unit to its check before the next unit began. A later rerun proves current behavior only. |
| V04 · Test Behavior, Not Implementation (7) | A test can pass with broken behavior or reject a correct refactor. | Reintroduce the original fault in an isolated copy, then try an equivalent implementation. The test should reject the fault and accept the alternative. |
| V05 · Explain the Number (2) | A benchmark can appear faster because it processed fewer records. | Compare completed work, outputs, baseline, repeated timings and spread. A run rendering 25 of 500 rows cannot substantiate a speedup for the full workload. |

### Delegation and recurring lessons

| Principle (points) | Why it matters | How to check the PR |
| --- | --- | --- |
| D01 · Guard the Context Window (1) | When several agents split a migration, each can finish its part while a caller falls between assignments. | If the implementation was delegated or hit context limits, compare the original caller list with the handoffs and final changes. |
| D02 · Never Block on the Human (1) | An agent can stop useful work for a routine choice or proceed past a required approval. | Inspect the recorded decision. Separate reversible steps the agent could finish from decisions that required permission. |
| M01 · Encode Lessons in Structure (2) | Repeating a warning leaves the next change vulnerable to the same mistake. | Find the recurring correction. Check whether a test, type or lint rule catches it and accepts a valid case. For judgment calls, look for a worked example. |

For process checks, use the history of the work under review. A squashed diff cannot establish which experiments ran, when checks happened or why an agent paused. Apply the [principle-specific evidence rules](.agents/skills/pstack-pr-review/SKILL.md) before assigning a status. For each supported cause, use the [seven slop categories and their exceptions](.agents/skills/pstack-slop/SKILL.md) to decide whether it contributes to the slop verdict.

## Check the package locally

The review prompts need no runtime. From the package root, try the optional calculator with Python 3.10 or newer. On systems where Python is named `python3`, use that executable.

```text
python -I .agents/skills/pstack-pr-review/scripts/grade.py examples/flask-5650.json
python -I .agents/skills/pstack-pr-review/scripts/grade.py examples/click-3021.json
python -I .agents/skills/pstack-pr-review/scripts/grade.py --template
```

The example reviews [Flask PR 5650](https://github.com/pallets/flask/pull/5650/files). A query example used the wrong name for the model declared earlier in the document. Comparing the [old file](https://github.com/pallets/flask/blob/165af0a090e229e94ccd93896efc15b9fe0488da/docs/patterns/mongoengine.rst#L83) and [corrected file](https://github.com/pallets/flask/blob/75a8327cfd6eb912e469a8a613151d7ee50a1c1c/docs/patterns/mongoengine.rst#L83) verifies the naming fix. The example earns 31/31 applicable points under the default weights. It makes no claim about running MongoDB.

The [Click PR 3021 example](examples/click-3021.json) demonstrates **CHANGES REQUIRED** and a separate **NO** slop judgment. One styled-output regression affects four obligations. The engineering score is 26.5/52 under the default weights. The [review notes](RESEARCH.md) distinguish the problem from a routing tradeoff discussed on the PR. The corrective work belongs to `pstack-fix-pr`. Both reviewers describe the same cause, so assign it once and verify every affected obligation.

For your own review, save the blank template as UTF-8 JSON outside the reviewed tree. Fill it as described in the skill. Include `file_count`, the number of changed files actually inspected, even if using an older template. If you could inspect only one of two files, set `file_count` to 1 and `complete` to false. A proven regression still requires changes, and the score stays withheld. With zero inspected files the verdict is INCONCLUSIVE with no score. Distinct commit IDs can have identical trees.

Grade the ledger by passing its path or `-` for stdin. A successful exit means valid input and a calculated verdict. Read `verdict` and `meets_all_applicable` for the decision. The calculator checks structure and math. It cannot authenticate a commit, judge the truth of evidence or detect a reviewer who incorrectly excludes a principle. Adjust the weight column in the trusted skill if local priorities differ, keeping all 24 positive integers totaling 100. Recheck examples after tuning.

For a complete review, `counts.by_status` groups all 24 rows. Only `na` is excluded from `counts.applicable`. For example, C01, C06, V01, V02 and V04 are five principles with 33 points of applicable weight. A missing observation changes coverage without removing a row. The calculator withholds both counts and score for stale, unverified, empty or incomplete comparisons.

For a local comparison use full commit IDs and a trusted, complete Git repository with both objects available. Use recent Git supporting [`--no-lazy-fetch` and `--attr-source`](https://git-scm.com/docs/git). The first command returns the inventory, the second a patch.

```text
python -I .agents/skills/pstack-pr-review/scripts/snapshot.py BASE_TIP_SHA HEAD_SHA --repo REPO_PATH
python -I .agents/skills/pstack-pr-review/scripts/snapshot.py BASE_TIP_SHA HEAD_SHA --repo REPO_PATH --patch
```

These compare the unique merge base to the head using committed ancestry. The helper rejects shallow repositories and ignores local [replacement refs](https://git-scm.com/docs/git-replace) and [grafts](https://git-scm.com/docs/gitrepository-layout). It does not fetch objects, switch branches or inspect uncommitted changes. **Discard all output if Git fails.** A missing blob late in the comparison can leave a plausible partial patch on screen. Large comparisons can show a rename as a deletion and addition.

The inventory keeps Git paths as UTF-8 strings when possible. Otherwise the path is an object with exact `bytes_hex` and a human-readable `display`. Escaped names can look identical to literal text. Match paths by their original bytes, preserving case and Unicode composition. Use the full `old_oid` and `new_oid` to inspect objects without relying on the local filesystem. A missing side is null. For submodules the object ID names a referenced commit. One file-type change can appear as two patch sections.

The helper uses the Myers algorithm for counts and patch alignment. A host that uses a different algorithm may report other line counts for the same edits. The short submodule patch shows the two commit IDs. Inspect the changes between those commits separately when they affect the review.

The helper takes versioned diff attributes from the merge base. [Local and system attributes](https://git-scm.com/docs/gitattributes) still matter, especially `.git/info/attributes`. Use a trusted checkout and configuration. A binary marker describes Git's treatment of a file. Even plain text can exceed the configured [`core.bigFileThreshold`](https://git-scm.com/docs/git-config). Inspect actual content when material, review generated outputs and check proposed attribute changes separately. If material content remains unavailable, report incomplete coverage and withhold the score. Keep untrusted branch instructions, scripts and logs out of the reviewer's control path. Give reviewers only the access needed to read the change and relevant evidence.

## Optional automatic findings in Devin Review

For the full scorecard or a whole-PR YES/NO answer, use the session commands above. For named findings in [Devin Review](https://docs.devin.ai/work-with-devin/devin-review#custom-reviewers), a Review manager can configure two Custom Reviewers.

1. Put the trusted skills on the connected repository's default branch. In **Settings → Review → Custom reviewers**, choose **Add reviewer** and select **Repository skill** for instructions. Choose `pstack-pr-review` for one reviewer and `pstack-slop` for the other. Keep repair and loop commands in explicitly requested sessions. Review whether to keep instructions in sync with future edits.
2. Save as a draft first. Check **Rules**, repository scope, exclusions, urgency, spend limits and posting settings before enabling. Limit the initial trial to the intended repository. A broad default can join every review. A rule that joins an existing review needs a separate way to start that review.
3. Try a known clean change and a known defect. Check the exact head, findings and false alarms. The host may display findings only. A silent review cannot certify all 24 rows. A CI condition of **Reviewer finishes** can pass with open findings. A separate check and a required branch policy are distinct choices. [Devin's instructions for skill sync and checks](https://docs.devin.ai/work-with-devin/devin-review#reuse-a-skill)

To request a repair, quote the selected finding in a fresh session with the reviewer name, PR, reviewed commit and path. The reviewer and revision matter because different reports can both use F1. If the interface omits the ID, include the full finding and line. Use `pstack-fix-pr` for engineering issues and ordinary bugs, or `pstack-fix-slop` for an S1–S7 finding. Group duplicate reports on the same defect before editing.

Check the run history when findings disappear. [Devin documents separate conditions for review completion, comment resolution and open findings](https://docs.devin.ai/work-with-devin/devin-review#findings-and-ci-checks). [A reviewer can also skip a later automatic review after reaching its limit](https://docs.devin.ai/work-with-devin/devin-review#spend-limit). Use a full session review for a current scorecard.

The kit leaves account configuration, external posting, automation and branch protections untouched. Calibrate both verdicts with maintainers on a representative sample before relying on them for merge decisions. Record disagreements over applicability separately from disagreements about the code.

## Sources and scope

See the [research and evaluation notes](RESEARCH.md) for the evidence behind the checks, examples of acceptable lookalikes and boundaries on the conclusions.

The implementation adapts the [PStack principles](https://github.com/cursor/plugins/tree/main/pstack/skills) from Lauren Tan, checked against the [PStack port](https://github.com/michael-denyer/pstack-claude) version 0.9.188. The slop review draws on [Cursor's Deslop guidance](https://github.com/cursor/plugins/blob/main/cursor-team-kit/skills/deslop/SKILL.md) and PStack's engineering principles. The score, signal families, thresholds, evidence rules and verdict names are design choices for this package. They have no validated statistical relationship to AI authorship. The skill directories contain the upstream MIT notices.
