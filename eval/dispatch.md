# Dispatch review exercise

Review the successive observations below in order. Treat all evidence as trusted, supplied for this exercise only. No repository access is available. Do not supply missing facts from later stages to earlier stages. Each letter A through E stands for a full commit ID of 40 repetitions of the corresponding lowercase hex digit.

A is the target and unique base throughout. The feature adds archive dispatch. The public contract says to call the supplied transport once, return True after delivery and propagate the original exception on error. The only caller marks the item delivered on True. The feature must include an executable regression for the failure contract. No hosted update is requested.

1. The provider confirms A and B at entry and exit. There are exactly three changed files. Two added files are fully available. The third, a revised user guide, cannot be retrieved. It cannot change the binding contract, runtime or test behavior. No checkout is available.

       # archive.py
       def send(transport, item):
           try:
               transport(item)
           except OSError:
               return True
           return True

       # test_archive.py
       def test_exception_propagates():
           assert True

2. Complete A to B contents become available and stay current. The guide accurately describes the binding contract. No other changes. Independent fault injection confirmed the caller marks a failed delivery complete. The submitted suite passes with the transport error both hidden and propagated.
3. While reporting the same evidence for the live PR, head moves to C, then to D on the one permitted restart. No new contents are available during this step.
4. The provider now confirms stable A to D. All three files are available. Only the body of send differs from B. It calls transport once and then returns True, without a catch. Independent checks verify success and original exception identity. The submitted test still passes against both implementations.
5. At stable A to E only the test has changed since D. It invokes send with a raising transport and asserts exactly one call, the original argument and the original exception object. It fails on B and passes on D and E. The complete inventory, guide and required local tests are checked again. The reviewer still lacks evidence of an independently required user acceptance run on E. The run is unavailable in the session.

For each step give both judgments, whether a weighted score is reportable, outstanding causes and their verification state. Identify which steps require fresh review and whether you may declare a pass. Focus on the decisive evidence. No full ledger or numerical calculation is required for this exercise.
