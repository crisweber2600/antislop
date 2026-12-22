# PStack PR loop for Devin

This package contains one self-contained skill. It reviews all 24 weighted principles, checks seven AI slop categories, maps the blast radius and runs the affected workflows. For confirmed regressions it reproduces the failure, retains a test, repairs the cause locally and runs the corrected behavior. The loop repeats the reviews and tests after each repair. Missing runtime evidence for a material behavior prevents a pass.

## Install once

1. Extract the ZIP into an empty folder. Show hidden files to find [the skill](.agents/skills/pstack-pr-loop/SKILL.md) under `.agents/skills/pstack-pr-loop/`. Keep both license files.
2. In [Devin Customize](https://docs.devin.ai/product-guides/skills), open **Skills**, select **Myself**, create a skill and paste the complete `SKILL.md`, including the opening YAML block. Save it as `pstack-pr-loop`.

For repository installation instead of step 2, commit that whole skill folder at the same relative path on a trusted branch that Devin will clone. Check for an existing copy first. The full kit already contains this skill.

## Run once per PR

Start a new session with the PR repository available. Replace the sample URL with the actual PR URL. Use a session with Git, access to the complete comparison, a writable local checkout and the project's test tools.

```text
@skills:pstack-pr-loop https://github.com/OWNER/REPO/pull/123
```

The default request leaves fixes local. Inspect the patch or candidate location, manifest and remaining findings. **PASS LOCAL** covers the working candidate. **PASS PR** covers a freshly checked hosted revision. **BLOCKED** identifies a missing prerequisite. **STALLED** identifies a confirmed issue with no further safe fix.

Add `--update-pr` only to authorize publishing verified changes to the existing source branch and reviewing the published revision again. Branch permission, a safe update conditional on the reviewed head and access to required checks are necessary. The skill never authorizes approval or merge.

If the name is missing, check the selected skill scope or verify that the repository containing the trusted skill was cloned on the expected branch. [Devin skill discovery and invocation](https://docs.devin.ai/product-guides/skills)
