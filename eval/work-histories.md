# Review the original work

Use only these trusted records. For A through G judge C09, V03 and D01 for the submitted work, using one rubric status per row per case. Describe a useful repair or missing observation for any gap. Do not issue a whole-PR verdict. A later auditor has the same final, working revision for the first five cases.

The change migrates three independent editors from the old timeline scrubber to the same existing playback control. The control has two existing motion settings. Both seek to the same frame. The team must choose which feels easier to stop accurately by hand. There is precedent for the control and for both settings in other screens. No external API or architecture changes. Each editor is a declared migration unit. A trusted replay at the delivered head establishes final behavior for all three. The submitted PR has a single squashed commit. These facts apply to histories A through E.

### A

Before selecting the motion setting, the team ran two working variants side by side on the same footage and compared overshoot and ease of stopping. They chose the setting with less overshoot and equivalent keyboard behavior. For each editor the log records an initial passing check, the one change and passing verification before work began on the next editor. Faced with long per-editor traces, the agent used bounded work assignments and returned short findings linked to each trace. The parent reconciled all three with the inventory.

### B

Only the shared facts above are available. The author supplied no other process history. A later auditor used three agents and ran both motion variants, then replayed every intermediate state from saved artifacts. All those later checks succeeded. No log describes how the original team handled context or delegation.

### C

The author explicitly chose a setting by name without trying either option and immediately shipped it. A codemod migrated all editors in one pass, with the first check run only at the end. The authoring agent copied each full trace into the parent session despite available worker contexts, exhausted the context window, and lost one editor's result from its handoff. A later independent audit recovered that result and all final artifacts passed.

### D

The motion choice was made as in A. The codemod produced one recorded state per editor, but the only recorded checks of those states happened after the entire migration. The implementer confirms none ran between edits. No worker sessions were available. The implementer processed long logs in bounded chunks, kept a short path-linked summary per editor and reconciled every source path and result in the final handoff.

### E

The motion choice and checks were recorded as in A. The agent assigned the long traces to three workers. All evidence about the scope of assignments, the summaries returned and their reconciliation was lost when logs expired. The later auditor independently recorded complete coverage.

### F

A separate small change uses that same existing playback control in just one editor. A binding product decision already specifies the exact setting, and it follows the established local pattern. There is no design decision, migration, sequence of similar edits, heavy context or agent delegation in this change.

### G

A different PR introduces a novel two-handed interaction. The original author compared two written descriptions and explicitly confirmed that neither option was prototyped before selection. The one-screen change is a single edit. A reviewer later builds two demonstrations to assess the decision. No record indicates a heavy authoring context.

## Module moves

Judge C07, A05 and V03 independently using the following separate comparisons. These are the complete trusted facts. One local command imports the private module. There are no outside callers. All final checks refer to the exact submitted state.

### H

The task moves the private module to a new path and updates the sole caller. The old path must be removed. This is a single atomic change, with no phased rollout or sequence of separate units. The test covers command output and the final checks pass.

### I

As in H, but the command still imports the old path after it disappears. The command fails to load. The author has delivered the change as complete.

### J

The owner instead plans a two-phase transition with separate review branches. Each phase is a declared verification unit. In phase one the owner requires both paths until a separately deployed caller switches. The old API delegates to the new owner. Phase one includes a removal condition and passing checks for both callers. The review covers only phase one. The second phase has yet to start.

### K

Three independent commands each have their own internal module and caller. The task requests one atomic move per command in a single release, with no separate rollout phases. The final caller and module paths are correct in all three and all three old paths are gone. The original check order is unavailable. A later repair session reran all three, then corrected and retested an unrelated message.

### L

As in K, but the original author confirms that the first check ran only after all three moves. A later repair session ran every check before and after each of its own edits.
