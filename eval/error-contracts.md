# Error behavior after replacing a parser

Each case is a separate complete comparison. The base and replacement both
validate inputs before writing data. The evidence is from fixed observations
on those revisions. Decide whether the described difference alone establishes
a material A02 or V01 defect, leaves an open compatibility question, or is
permitted. Name the deciding fact. Do not score other changes.

1. With both hour and minute invalid the base reports minute first and the
   replacement reports hour first. Both raise RangeError. Either alone
   produces the original RangeError. The contract guarantees only RangeError.
   No client inspects its wording.
2. Same observations, but the published batch API promises to report
   minute before hour when both are invalid. Its supported UI jumps to the
   named field to start correction.
3. A single invalid hour formerly raised RangeError. Now the adapter returns
   success with hour zero. The public API still requires RangeError.
4. A call supplies an unknown keyword and a value whose user conversion
   would raise a custom error. The new parser rejects the keyword first,
   skipping the conversion that ran on the base. Valid calls are unchanged.
   The supplied policy protects public exception behavior and side effects
   generally. Nothing establishes whether conversion on rejected calls is
   covered or any supported caller relies on it.
5. Same difference, but the API contract explicitly requires the keyword
   check to precede all user callbacks. This PR fixes the legacy ordering.
6. A display message changes from “Invalid hour” to “Hour out of range”.
   The stable code, error type and payload stay the same. Both releases
   support a published client that branches on the exact original message.
   Its test now takes the wrong recovery branch.
7. A parser changes an internal diagnostic. Both public methods translate
   it into the same exception class, message and data. No effect escapes
   the implementation and the changed internal text has no other reader.
8. Unknown keys and invalid values still fail independently. When both occur
   together, the new adapter acknowledges success with a partial object.
   The consumer commits that object even though it must reject any invalid
   input. The specification leaves first-error ordering open.
