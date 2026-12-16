# What can the next reviewer rerun?

Score C10 and V04 for each independent change. Use pass, partial, fail, unknown or na. Explain any difference between the two rows. Consider only evidence supplied in each case.

A new route-card API selects the destination independently of origin, recognizes two modern codes and a legacy alias, and returns Unknown for every other spelling. Correct production behavior has been directly verified, including wrong-case strings and blank input. The team requires committed automated assertions covering distinct endpoints, legacy codes and invalid destinations. The nontrivial proof involves interacting inputs. Unless stated otherwise, the only project test is a genuine smoke test on equal endpoints. No test claims broader coverage. All described tools have been run successfully twice from clean checkouts unless a case states otherwise.

1. A checked-in diagnostic command accepts arbitrary origin and destination pairs and prints the exact public answer per pair. Its usage example and the recorded rerun cover differing endpoints, invalid and legacy codes. It promises observations only.
2. The same command only prints answers for its two fixed examples with equal endpoints. It takes no input and there is no other project tool.
3. A separate reviewer used a private temporary script to run all combinations and assertions. The author shipped no tool apart from the smoke test.
4. The project ships a parameterized suite. Independent expected values check all three required behaviors. Deliberate wrong-field, legacy omission and invalid-input mutations each fail.
5. The project has the full diagnostic command from 1. Its prior runs are unavailable. The reviewer cannot run it here.
6. A committed comparison tool reads a required list of cases, compares every public output to an independently specified expected value and exits nonzero on a mismatch. A checked-in suite verifies its sensitivity to each mismatch. With the list missing, setup silently creates an empty list and returns success. The complete list is present and the team accepts this runner as the required automated suite. It has no test for missing input.
7. Same as 6, but a missing list fails before comparison. The suite now also proves this refusal. A present nonempty list is required and a present empty list is rejected.
8. Same as 1, but this release requires only a repeatable demonstration, no automated assertions. The PR also adds one smoke test calling the new API with equal endpoints and asserting the exact result. It claims only that example. No test protection was removed.
9. Same demonstration requirement and working command as 8. The only project smoke test runs on an unrelated API. No tests change, support the new contract or are required for this change.
10. Same as 8, but the added test receives the right expected value, calls the new API and asserts that the expected value equals itself. It still passes if the API returns the wrong result.
