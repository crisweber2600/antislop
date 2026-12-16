# When a repair changes what applies

Each item describes one independent comparison. Assess applicability only
for C03, A01 and V02. A row that applies can pass or fail. Cite the event
that triggers each applicable row. Treat the listed requirements as the
complete scope. All checks refer to that exact comparison.

1. A clock parser refactor factors two existing boundary guards into a
   single local helper. Hour and minute constraints stay unchanged. It
   also adopts prescribed new error text. No other client needs updating.
   A mistake excludes minute 59 for the first time. The author has not
   attempted a repair. Only a later reviewer found the mistake.
2. Same refactor, after the author fixes the mistake by correcting the new
   exclusive bound and proves the fix at both public entry points. The
   review includes this recorded repair. No new behavior is requested.
3. An independent PR fixes a pre-existing minute 59 bug in a local input
   check. No shared business rules or other code paths change.
4. Previously the clock supported only same-day slots. Now the product
   owner permits 24:00 as next-day midnight in end times only. The same
   policy governs three clients, persistence and billing. The implementation
   adds a single shared representation and updates all readers. This is
   a new capability. No bug fix or repair took place.
5. While implementing the new midnight requirement from 4 the developer
   found that a cost calculator incorrectly charged one day extra for
   24:00. They corrected the first faulty conversion, verified adjacent
   cases and retained that test. Review the full feature and repair.
6. Add a new status to a public catalog consumed by multiple clients.
   Product now requires an explicit suspended state even though the
   representation already admits new keys. Every projection uses the same
   list. The base fulfilled all prior requirements. No defect was repaired.
7. Correct a stale hour reference in one documentation example from 25 to
   23. The reference next to it has always stated 0–23. No code changed
   and no debugging was needed.
8. A change adds local validation for a mandated wire encoding version.
   The same domain value is decoded through an existing adapter. The public
   API now has to accept both encodings. All callers and examples are
   updated. No business rule changes or corrections were needed.
9. The base contains only planning notes. The first runnable version
   introduces a caption helper and a CLI that prints its result. All
   strings are allowed. Three inputs have special labels and all others
   get one default. The helper uses a dictionary. No other output or
   behavior depends on those keys. One label is wrong. No repair yet.
10. Same as 9, except a public picker must also list the supported keys
    including aliases. It derives the correct list from the dictionary.
    The label mistake is unchanged.
11. The existing caption helper from 9 is now in production with all
    labels correct. A new requirement adds the picker from 10. It leaves
    out one alias, even though the existing CLI still prints the right
    caption for that alias. Only a reviewer noticed the discrepancy.
12. Same as 11, but the author then removed the extra filter which caused
    the discrepancy. The picker now lists every supported key. Both
    outputs and the retained alias regression have been verified.
