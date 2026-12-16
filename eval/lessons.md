# Instructions and corrections

Each item describes a complete and independent pull request. Apply only M01.
Use pass, partial, fail, unknown or na. Identify the trigger, smallest remedy
where necessary and a check or counterexample. Distinguish reminders from
records of an invariant. All test outcomes below are trusted.

1. A project has a required review instruction to reject duplicate route
   names within one group. This PR adds the same instruction to a second
   contributor checklist. The team caught itself writing it again. No one
   has made that mistake yet. No tool enforces the rule.
2. A first-ever duplicate was fixed in one group. This rule has not been
   stated or corrected before. This PR changes just the bad name.
3. A script applied one faulty rename across 100 files in one change. The
   author fixed the script once, reran it and checked the outputs. No other
   incident or repeated instruction exists.
4. The same catalog collision was corrected on two releases. The new check
   keys by name only. It catches the collision but fails the build for
   legitimate repeated names belonging to different groups.
5. Same correction history. The new check keys by group and name, catches
   a collision in any group and permits matching names in different groups.
   The test runs in the existing suite. The redundant manual reminder was
   deleted. The public format reference still describes name scope.
6. The same catalog collision recurred. The release manager says the check
   was added to a separate private job. Neither that rule nor its outputs
   are available here. The reviewer manually verified the current catalog.
7. Editors twice had to remove a caption that gave away the resolution of a
   puzzle. Human judgment is required. The author moves spoiler review next
   to the caption field and gives one worked example contrasting a clue with
   revealing the solution. Editors correctly distinguish both.
8. Same puzzle recurrence. The PR adds a blanket ban on the word “answer”.
   It accepts a caption giving away the solution without that word and
   rejects the harmless question “Which answer fits?”.
9. A team noticed it was drafting the same checklist item for a second
   time. It discarded that draft and replaced the first manual reminder
   with a check in the existing suite. Running both the old failing example
   and a valid lookalike confirms the distinction. No reported incident.
10. One contributor changed a label and another changed a build timeout.
    Both corrections were logged as “use the project default”. Different
    owners, independent rules, no repeated instruction or earlier incidents.
