# How many decisions does the change introduce?

These are complete, independent offline comparisons. They all start from a dashboard that indexed an ordinary Python dictionary of counts by name. The change must display a dash for a missing key while retaining every present nonnegative integer, including zero. Each snippet is the entire revised decision, with its return sent straight to the dashboard. Unless stated otherwise, no other code sets that value or applies the rule, and no external extension point is involved. Assume the direct behavior has been confirmed. There are no other changes or supported slop signals.

Assess C01, C05 and S1 separately. Give a brief reason for each status and the count of independent signals. Preserve ordinary defects. Identify a sufficient correction for every shortfall.

1. `return counts.get(key) or "-"`
2. `return counts.get(key, "-") or "-"`
3. Start as in 2. An additional explicit requirement now says a recorded zero must display a dash too. Missing and zero are a single display policy and will always share a marker.
4. `value = counts.get(key, "-")` then `return value if value != 0 else "private"`. An independent privacy rule says zero must display the word "private". Missing values still display a dash.
5. `value = counts.get(key, "-")` then `unused = value` then `return value`. The middle line is new, unused and has no effects.
6. Two new entry points independently implement the correct missing-count rule. A shared formatter already covers this case and is required elsewhere. One marker change requires edits to all three implementations. No rollout or boundary prevents reuse.
7. The only changed code is one lookup in a new dashboard adapter. It calls the existing shared formatter and returns its result. This adapter is required for registration by the framework.
8. One existing formatter correctly applies the new missing-count rule and returns counts including zero. A new dashboard renderer takes its result and independently applies the same missing-count policy with `value or "-"`. The renderer now shows a dash for a present zero. The formatter's output needs no further interpretation.
