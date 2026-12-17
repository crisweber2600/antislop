# Regression testing for Devin

Use [pstack-regression](.agents/skills/pstack-regression/SKILL.md) to investigate the effects of a change before merging or while working locally. It can write and run probes in disposable copies. It leaves the checkout unchanged by default.

## Install

Extract the package and show hidden folders to see `.agents`. In [Devin Customize](https://docs.devin.ai/product-guides/skills), open **Skills → Myself**, create a skill named `pstack-regression` and paste the complete `SKILL.md`, including its YAML header. For a shared repository installation, commit the skill folder with its license under `.agents/skills/` on a trusted branch Devin will clone. Choose one installation method.

## Run one of these requests

Start a fresh session with the repository, Git history and project test tools available. Replace placeholders with the actual URL or full commit IDs. Add the intended change and the behavior you care most about preserving.

```text
@skills:pstack-regression https://github.com/OWNER/REPO/pull/123

@skills:pstack-regression Compare BASE_SHA to HEAD_SHA. Check old clients and retry after a lost reply.

@skills:pstack-regression Check my local changes including untracked files. A zero fee must still mean free.

@skills:pstack-regression Check staged changes only.

@skills:pstack-regression https://github.com/OWNER/REPO/pull/123 --add-tests
```

`--add-tests` requests local test files only. A regression test should stay red while the defect exists. If the checkout does not match or a local edit overlaps, the skill returns a patch. It never publishes changes.

## What proof looks like

In this synthetic PR, the operator wants a trimmed, uppercase ID on screen. The carrier still needs the original string in the exported `parcel_id` field. Two candidate versions pass both project tests. Only one remains compatible.

| Probe | Baseline | Broken candidate | Compatible candidate |
| --- | --- | --- | --- |
| Display the string `"  zx-21 "` | `"Parcel   zx-21 "` | `"Parcel ZX-21"` | `"Parcel ZX-21"` |
| Pass an export of `"zx-21"` to the unchanged carrier | `"zx-21"` | `KeyError: 'parcel_id'` | `"zx-21"` |
| Calculate volume for 2 × 3 × 4 | 6 instead of 24 | 6 instead of 24 | 6 instead of 24 |

**REGRESSION FOUND** on the broken candidate. The export in `parcel.py` renames the field to `display_id`. The carrier reads its field name from `carrier_profile.json`. Searching for callers of the display function alone would miss that dependency.

The summary change is intentional. The volume defect predates the PR and has unchanged impact. It makes the independent suite exit with a failure on **every** version. Comparing exit codes alone misses both the regression and its correction.

This is the focused check to retain in the synthetic project. Run it with the same carrier profile in each clean snapshot.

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

Keep the revision IDs, test or patch, rerun instructions and observations with the result. After a repair, replay the same probe against the original broken version and the corrected one. A finite set of passing tests cannot establish the absence of every possible regression.
