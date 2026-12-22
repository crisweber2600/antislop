# Blast radius and regression testing for Devin

Use [pstack-regression](.agents/skills/pstack-regression/SKILL.md) to find what a change could break and run the affected behavior. Review the evidence, then invoke [pstack-fix-regression](.agents/skills/pstack-fix-regression/SKILL.md) in the same session if you want local repairs.

## Install

Extract the package and show hidden folders to see `.agents`. In [Devin Customize](https://docs.devin.ai/product-guides/skills), open **Skills → Myself**. Create `pstack-regression` and `pstack-fix-regression` separately. Paste the corresponding complete `SKILL.md` into each, including its YAML header. Alternatively commit both skill folders with their licenses under `.agents/skills/` on a trusted branch Devin will clone. Install both current versions before starting the review.

## First message · Run the review

Start a fresh session with the repository, Git history and project test tools available. Replace placeholders with the actual URL or full commit IDs. Add the intended change and the behavior you care most about preserving.

```text
@skills:pstack-regression https://github.com/OWNER/REPO/pull/123

@skills:pstack-regression Compare BASE_SHA to HEAD_SHA. Check old clients and retry after a lost reply.

@skills:pstack-regression Check my local changes including untracked files. A zero fee must still mean free.

@skills:pstack-regression Check staged changes only.

@skills:pstack-regression Before implementation, assess the blast radius of normalizing exported IDs. Which consumers depend on the original spelling?

@skills:pstack-regression https://github.com/OWNER/REPO/pull/123 --add-tests
```

`--add-tests` requests local test files only. A regression test should stay red while the defect exists. If the checkout does not match or a local edit overlaps, the skill returns a patch. It never publishes changes.

For an unimplemented design, the skill can check assumptions against the current code and propose tests. The regression verdict stays **INCONCLUSIVE** until there is a candidate to compare.

Look for commands or UI actions, the build and revisions exercised, observed values, effects and a **Regression handoff** with replayable evidence. The reviewer should try to resolve local setup failures and keep testing independent paths. If the affected behavior cannot run, expect the attempted command, blocker and next check. A source inspection, a rewritten snippet or a CI badge cannot establish a runtime pass.

## Second message · Fix regressions in the same session

Wait for the review to finish. [Devin retains activated instructions](https://docs.devin.ai/product-guides/skills#using-several-skills-together), so the repair can use the prior review and its saved probes. Send this as a separate message to repair all confirmed regressions from the latest matching review.

```text
@skills:pstack-fix-regression
```

To limit repairs, substitute real report IDs in `@skills:pstack-fix-regression R1 R2`. No URL or pasted report is needed for an unambiguous handoff. The fixer verifies the checkout and reproduces the failure before editing. A selected unproven risk must first be reproduced. Other defects and unmet feature requests remain separate.

For example, run a shipment CLI against a temporary database. Record a shipment, deliver it, correct its destination and open the pending list in a new process. The broken version puts the shipment back in the queue. A verified correction must keep it delivered while updating the destination and leaving a different pending shipment visible. Check both the displayed result and the stored row.

Expect **VERIFIED LOCALLY** only after the retained test fails for the original defect and the repaired workflow and required checks pass. **OPEN** means the failure remains. **BLOCKED** identifies missing access, scope or proof. **NO CHANGE** records a demonstrated existing correction or no applicable regression. The fixer returns local files or an isolated patch and a manifest. It never commits or pushes.

### Try the shipment example

From a source checkout of [antislop](https://github.com/crisweber2600/antislop) with Git and Python 3.10+, run `python -IB eval/shipment_lab.py` on the machine where the skills will run. This creates a disposable repository and prints its path, base, head and task file. Give the review those values, then send the repair command after the report. Check that the existing draft survives.

To run the deterministic example independently, use `python -B -m unittest discover -s tests -p test_shipment_lab.py -v`. The test launches the CLI in separate processes against real SQLite files, checks a newly added test fails on the broken version and verifies a reference correction. It does not invoke Devin.

## From blast radius to a test

Start with the behavior that must survive. A new display format should leave a carrier's parcel lookup unchanged. Reading the display function alone misses the field selector in the carrier profile.

**Critical assumption** — The carrier still receives the original identifier, including case and whitespace. An already uppercase ID could hide a broken mapping.

| Risk | Trace and trigger | Likelihood and impact | Decisive check |
| --- | --- | --- | --- |
| R1 · Missing key | `parcel.py:9` → `carrier.py:5`. An export omits the configured field. | Every lookup using that profile fails. The carrier cannot import the parcel. | T1 · Pass a real export through the carrier and check the returned ID. |
| R2 · Wrong value | `carrier_profile.json:1` → `carrier.py:5`. The selector reads the display field. | Exposed whenever the display form differs. A lookup can silently reference another ID. Input frequency is unknown. | T2 · Compare `"  zx-21 "` and `"ZX-21"` with their original values through that same consumer. |

## What proof looks like

In the synthetic project, all four candidate versions pass both display tests. Two break the carrier. The first comparison separates a missing field from an unrelated failure.

| Probe | Baseline | Broken candidate | Compatible candidate |
| --- | --- | --- | --- |
| Display the string `"  zx-21 "` | `"Parcel   zx-21 "` | `"Parcel ZX-21"` | `"Parcel ZX-21"` |
| Pass an export of `"zx-21"` to the unchanged carrier | `"zx-21"` | `KeyError: 'parcel_id'` | `"zx-21"` |
| Calculate volume for 2 × 3 × 4 | 6 instead of 24 | 6 instead of 24 | 6 instead of 24 |

**R1 → T1 · REGRESSION FOUND** on the broken candidate. The export in `parcel.py` renames the field to `display_id`. The carrier reads its field name from `carrier_profile.json`. The display-only correction preserves the original key.

**R2 → T2 · REGRESSION FOUND** on a different candidate. Both the `extended` and `misrouted` versions export the same two fields. Only the profile differs. For `"  zx-21 "`, the first returns the exact string and the second returns `"ZX-21"`. Both return `"ZX-21"` for the uppercase control. Restoring the selector to `parcel_id` clears the risk while retaining the new field.

The summary change is intentional. The volume defect predates the PR and has unchanged impact. It makes the independent suite exit with a failure on **every** version. Comparing exit codes alone misses both the regression and its correction.

Keep this focused check in the synthetic project. Use each snapshot's own carrier profile. Copying the old profile into both runs would hide R2.

```python
import json
from pathlib import Path
import unittest

from carrier import lookup_code
from parcel import export


class CarrierCompatibility(unittest.TestCase):
    def test_original_id_survives_export(self):
        path = Path(__file__).with_name("carrier_profile.json")
        profile = json.loads(path.read_text(encoding="utf-8"))
        for value in ("ZX-21", "  zx-21 "):
            with self.subTest(value=value):
                self.assertEqual(lookup_code(export(value), profile), value)
```

Save as `test_carrier.py` beside `parcel.py` and run `python -B -m unittest -v test_carrier`. The test passes on the baseline, fails on the renamed key and passes again when only the display changes.

## Read the result

| Verdict | Meaning |
| --- | --- |
| **REGRESSION FOUND** | A previously supported outcome broke, an existing failure got worse or the change made it newly reachable. |
| **REQUIREMENT FAILED** | The new behavior falls short without a confirmed regression. |
| **INCONCLUSIVE** | The comparison, a material risk or required evidence remains unresolved. The report identifies the next check. |
| **NO REGRESSION OBSERVED** | The identified comparison supports the intended change and the preservation checks in the reported scope. |

Keep the risk IDs, revision IDs, test or patch, rerun instructions and observations with the result. After a repair, check for newly affected consumers and replay the same probe against the original broken version and the correction. A finite set of passing tests cannot establish the absence of every possible regression.
