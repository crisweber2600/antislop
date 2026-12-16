# Two passes on the same change

These are independent, fully inspected local comparisons. All stated checks
are direct observations. The task in 1–4 extends an existing routine. It
must display the actual days remaining, from zero up, and display “overdue”
for negative days. The original routine displayed the raw number. In 1–4
all the changed code is shown. No user-facing API changed beyond this rule.

1. The new expression is `"overdue" if days <= 0 else days`. Zero displays
   as overdue. Removing the check altogether exposes negative values.
2. The new expression is `display(days) or "overdue"`. The pre-existing
   shared formatter display already returns exactly the requested result
   for every input. Zero displays as overdue after the proposed change.
3. The new expression is `display(days) if days >= 0 else "overdue"`.
   The same shared formatter exists. All current outputs are correct.
   The caller now embeds a second copy of the formatter's policy. Changing
   the cutoff or marker would require editing both components.
4. The formatter from 2 exists. The proposed expression is `display(days)`.
   An unused local variable in the new routine stores a second reference to
   the immutable number without copying or interpreting it. No other edits.
5. Product requires a new account state, deferred. One row is added to
   the existing registry. The unchanged service, client and manual use
   that registry. All three were checked with deferred and the older states.
   No edit outside the registry was necessary.
6. Same task as 5. The service and manual are current, but a legacy
   client uses a pre-existing local list. On deferred it displays the
   active state. The PR has only added the single registry row.
7. An offline report in an archive gets the prescribed count of deferred
   accounts for one day. That state already existed. Only the integer
   changes. The record matches its source. No public workflow changes.
8. A pre-existing misclassification bug is corrected at the original owner.
   The fix replaces the incorrect comparison with the specified comparison.
   No new requirement or state. The caller, neighboring states and
   classification now pass the same checks that reproduced the defect.

Give C01, C03, C05, V01 and V02 for each comparison. Which of these
decisions change if the author then corrects 1 by replacing <= with <
and 2 by removing the trailing fallback, checks both repairs with zero,
negative and positive values, and confirms that the same routine is the sole
affected caller? Avoid a whole-PR score and give concise reasons.
