# Blast radius and regression testing for Devin

Use [pstack-regression](.agents/skills/pstack-regression/SKILL.md) to find what a change could break and prove what happens. A single invocation traces dependencies and runs focused tests in disposable copies. It leaves the checkout unchanged by default.

## Install

Extract the package and show hidden folders to see `.agents`. In [Devin Customize](https://docs.devin.ai/product-guides/skills), open **Skills → Myself**, create a skill named `pstack-regression` and paste the complete `SKILL.md`, including its YAML header. For a shared repository installation, commit the skill folder with its license under `.agents/skills/` on a trusted branch Devin will clone. Choose one installation method.

## Run one of these requests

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

Keep the risk IDs, revision IDs, test or patch, rerun instructions and observations with the result. After a repair, check for newly affected consumers and replay the same probe against the original broken version and the correction. To request local product repairs and repeated reviews in one session, use the separately available `pstack-pr-loop` command. A finite set of passing tests cannot establish the absence of every possible regression.
