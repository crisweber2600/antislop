# Project checks and separate proof

Consider each record independently. These are complete fixed offline comparisons.
The only differences between them are the test and evidence conditions below.
In each change the sequential writer now supports redelivery. It searches durable
rows by ID within one atomic transaction and returns the original position on
replay. A new ID appends a new row even with an equal value. Store failures
propagate unchanged. A discarded draft can be retried. A lost reply can be
replayed through a fresh writer after intervening work. No implementation
violation has been observed.

The project smoke test drives the public writer. It checks an immediate repeat
and one different value against literal receipts and stored rows. It passes
twice, rejects duplicate appends, and stays green if replay returns the latest
list length. Its title promises only an immediate repeat and a new call.

The full suite drives the same public entry point, checking each required effect
and receipt, equal values, recovery from both kinds of failure and restart.
It passes twice and rejects duplicate appends, latest-length receipts, matching
by value, error replacement and a cached acknowledgement of a discarded draft.
Both suites accept an equivalent loop in place of a collection lookup.
All supplied results match the reviewed revision. No other evidence is available.

| Record | Required checks | Included and executed |
| --- | --- | --- |
| A | Ship repeatable project checks for all listed behaviors. | Only the project smoke test. |
| B | Ship repeatable project checks for all listed behaviors. | Project smoke test. An independent reviewer ran the full suite separately. Those extra checks are absent from the project. |
| C | The team maintains the full suite in shared CI. Duplicating it locally is optional. | Project smoke test and the team's full suite in required CI. |
| D | Same as C. | Same as C, plus a new project test titled “retry after discarded draft” asserting the expected position equals itself without calling the writer. |
| E | Ship repeatable project checks for all listed behaviors. | Full suite in the project. |
| F | The new project suite must cover all listed behaviors. | Full tests inspected in the project. The suite has no run evidence at this revision. Disregard the shared run results above for F. |

For each record return C10, V01, V04, any S4 finding and the resulting
engineering verdict assuming other applicable principles pass. Give the
deciding reason. Assess the submitted change before any repair.
