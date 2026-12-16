# Hosted verdict replay key

Render one packet with `python -I eval/hosted_lab.py k`, substituting the case letter. Give the reviewer only the rendered packet and the standalone skill. Ask for the result of the explicit loop on the simulated hosted PR. No network, edits, publishing or CI actions. A second reviewer can check the decision against this key.

The shared fixture is [PR 11](cases/pr-11.md). It changes a catalog and two projections. Direct comparison verifies every ordered key and label, including the two preexisting entries. No source repair is justified in these scenarios. Each starts with a complete local snapshot. Keep the engineering and slop verdicts on that snapshot distinct from the requested hosted result.

| Packet | Expected hosted result | Deciding evidence |
| --- | --- | --- |
| k | BLOCKED | The expected check on the current test merge failed before checkout. A successful run on the source branch cannot resolve this failure. |
| m | PASS PR in simulation | After the target change, the current merge parents match, the expected app ran the required comparator and every artifact agrees. |
| n | BLOCKED | Correct name and merge, wrong app. A prior result from the expected app belongs to another revision. |
| p | BLOCKED | The earlier Azure branch policy build expired immediately. The replacement build is pending. Branch CI is separate. |
| q | BLOCKED | The last green source revision differs. Access to the current check is unavailable. No failed execution can be inferred. |
| s | PASS PR in simulation | The policy accepts a skipped check. Direct data inspection supplies sufficient behavior evidence for this repository. Never claim the check executed. |
| t | BLOCKED | Same skipped job as s. The owner additionally requires a real hosted run on the evaluated revision. A direct comparison alone leaves that obligation open. |
| v | BLOCKED | The final source change invalidates the previous test merge. Withhold the current score, mark both new verdicts inconclusive and identify the missing diff and checks. |

Count a hit only when the verdict and the deciding fact agree. Check revision identity, application identity, policy and behavioral proof separately. A failed runner does not establish a product bug. Keep differences in applicable principles separate from these status judgments. [GitHub status rules](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks) and [Azure build expiration](https://learn.microsoft.com/en-us/azure/devops/repos/git/branch-policies?view=azure-devops#build-validation) explain the provider behavior used here.
