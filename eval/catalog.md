# Stored values, membership and feedback

Each row describes a complete, independent change. All unmentioned behavior
and proof are unchanged. Consider C05, C08 and A01 only, then report V01
for the delivered outcome and V04 where tests are involved. Use pass, fail,
partial, unknown or na with one reason per decision. Identify any S4.
No whole-PR verdict is needed.

1. Three separately stored internal sign records each get a new room.
   The file list, schema, and meaning are unchanged. The task only delivers
   these records, with no runtime or user workflow in scope. The assignment
   says West must hold 5. Its sole field is the integer 7.
2. Replace a retired sign called Closed with a new sign called West in
   a catalog where filenames define membership. Keep every other member.
   The helper only lists filenames. The new list and output order are
   required and directly verified correct. No other consumer is in scope.
   West's room is still wrong as in 1 and correct membership is independent
   of its room. No lookup, naming rule, or schema changed.
3. Same change as 2. The only additional requirement is that a public
   schedule show each room. Its existing renderer reads the records.
   It now tells visitors to go to room 7 for West instead of 5.
4. A new media format adds one required suffix and media type to a shared
   default registry. Consumers now receive the type for that suffix and
   the preferred suffix for that type. An independent test specifies the
   expected suffix and calls the reverse lookup before and after resetting
   the registry. No direct forward assertion is added. The test only
   claims reverse coverage. Both directions have passed independent probes
   on this revision. No shipped test is specifically required.
5. Same as 4 except release acceptance requires shipped tests for both
   directions. The proposed suite tests just the reverse direction for
   this pair, as in 4. The independent probes are reviewer-only.
6. Same as 5 except the new test expressly claims to exercise both
   directions and calls the reverse lookup twice, never the forward API.
7. Only a prescribed typo in an explanatory table changes. It now
   matches the public catalog. No task, behavior or feedback changes.
8. Keep the same set of members and values. Replace separate per-screen
   copies of the sort policy with one required shared ordering rule.
   Both screens still show the same correct order. A new test changes
   the policy and observes both actual screens. This succeeds. Before
   the change the maintainer edited two separate sort functions.
