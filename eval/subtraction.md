# Scope of subtraction

For each independent change, decide whether C05 applies. Assume the stated
facts are complete. Assess the change against the original base. When it
applies, say what evidence supports or violates the principle.

1. Correct the spelling of one static caption. No workflow, prompt,
   executable behavior, logic, structure or consumer changes.
2. Switch an editor from the legacy engine and loose motion to the existing
   timeline engine and steady motion by replacing two values in one settings
   file. This changes runtime behavior. There are no new keys, other changes
   or remaining legacy settings in this editor.
3. Add a standalone diagnostic file to a library that lacked diagnostics.
   It measures one call to an unchanged renderer. The renderer, callers,
   existing surfaces and flows are untouched. No existing mechanism serves
   this need. During review a mistaken cap was removed from the proposed
   file before the final comparison.
4. Replace the batch export path with a streaming one. Both ship behind
   a documented temporary switch because the old path is required for
   rollback during this release. No unused switch or other obsolete code.
5. Same change as 4, after the rollout and retirement of the rollback
   requirement. The old export path and switch are unreachable and retained
   without any other consumers.
6. Replace a recurring manual check with a test. Remove the manual reminder
   from the review checklist. The public reference keeps the rule it
   documents. The checklist and reference have separate audiences.
7. Add one new item to a supported menu. Existing callers use an unchanged
   lookup. The menu has one additional destination and all other items are
   still required. There was no shortcut or placeholder for it.
8. Extend an existing reviewer prompt with two copies of the rule already
   stated in the same prompt. No additional example or guidance. All
   three instructions must be kept in sync.
