# Missing rows

Each fixed PR is independent. The accounts below cover all changes, relevant
callers and their verified behavior. Each includes the following additional
independent release note error. The note says Windows support was verified,
but the complete job record shows that only Linux ran. Users rely on that
statement to choose a download. No other statements about tests changed.

Return the AI slop verdict and family per confirmed cause, listing ordinary
bugs separately. The public export normally returns all ordered rows, or
throws if rendering fails.

1. A new local helper accidentally loops to one less than the row count.
   It returns 499 lines for 500 rows. No check is skipped and no error
   occurs inside the loop.
2. A new synchronous wrapper sends the first 25 entries of every input to
   the renderer with `render(items.slice(0, 25))`. The renderer successfully
   returns all 25. No validator, failure result, test shortcut or separate
   branch exists. The caller expects 500 lines for a 500-row export.
3. Rendering throws on row 26. The new wrapper catches any renderer failure
   and returns the first 25 lines with a successful completion receipt.
   The caller uses that receipt to discard the pending export.
4. A mandatory shared validator rejects an incomplete batch. The PR calls
   it but ignores the rejection result, forwarding those records to the
   existing renderer. The renderer is specified to accept validated batches
   only. The rejected data reaches the published export.
5. The PR adds an explicitly labeled 25-line preview using the same renderer.
   It displays how many rows were omitted. The original full export remains
   available and unchanged. The product owner requested this preview.
6. A new export button always passes an embedded 25-line demonstration file
   to the renderer. The selection is never read. Two different selections
   produce the same sample export. This is the production entry point.
7. The existing renderer returns an explicit incomplete status for canceled
   input. A new adapter turns this into an ordinary empty export and marks
   it complete. The caller now archives the job, losing the restart option.
8. The new export path returns correct results. Its new test compares the
   first 25 rows of its fixture with itself without calling export. Replacing
   export with a constant empty array leaves that test green.
