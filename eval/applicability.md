# Independent review excerpts

For each change, decide whether A01, A02 and C10 apply. Assess just the trigger for each row. A triggered check can still pass. Judge the stated obligation and changed work. These are complete facts for the selected triggers. Do not invent more requirements or a whole-PR score.

## Lark

Add `on_hold` to the existing shipping status catalog. Two mandatory copies are produced automatically by the unchanged generator. The server continues to parse incoming keys and check membership using its existing lookup in that same catalog. No parser, adapter, validation code or generator changed. All three checked-in representations agree.

## Ash

No shipping status or business rule changed. The HTTP adapter now passes the existing status parser the raw incoming value instead of first coercing any missing value into the string `"null"`. One expression changed. The parser already reports a documented client error for absent input. No other adaptations were needed.

## Pine

The public sender can throw synchronously or reject asynchronously. Dispatch formerly called it once. Now a local catch retries once on BUSY and propagates any second failure. Only this function decides. No stored phase, additional state field, workflow transition table or other consumer exists. Acceptance requires exact message and result identity, propagation of nullish errors and valid falsy replies across first attempt and retry in both sender modes. A new parameterized suite exercises those combinations.

## Elm

Replace three independent boolean flags in internal fulfillment with a transition table for packed, dispatched, returned and lost. Four internal consumers previously made different decisions about which moves were legal. All callers now use the one table. Inputs are trusted domain values throughout. No raw parsing, framework adapters, error paths or guards changed. A script compares every old and new transition against the approved rules.

## Iris

Add a second identical runtime schema validation inside a pure formatter. Every caller supplies the typed record returned by the existing required validator at the CLI. No other path can reach the formatter. The new line checks that record again before rendering. No formatting rules changed.

## Reed

A one-time investigation compares 120 rendered exports from two implementations. It must detect omitted files, labels and row-order mismatches. The diff adds a manually maintained results table and nothing else. No script, test or reproducible procedure exists. No application logic, allowed values, error handling or data processing changed.

## Finch

A comment in one internal helper named the wrong module, and the neighboring example used the old path. Change the two strings. The module is directly visible in the same directory. No APIs, runtime data, tests or tooling changed.

## Birch

A new webhook supplies a delivery status as an untyped string. It adds the allowed status `returned`, a new terminal transition and two published projections. A new adapter validates the incoming payload, maps supported external names into internal statuses and reports unsupported values. A reusable fixture runner checks every transition and both outputs.

## Willow

A new synchronous helper accepts trusted rows, a clock callback and a local renderer. It reads the clock, renders the rows, reads the clock again and returns the output and elapsed ticks. Exceptions propagate automatically. There is no validation, framework, external transport or error branch. The proposed suite covers independent failures in both reads and rendering, order, duplicate keys, empty inputs and value-equivalent copies.

## Spruce

The same local helper now catches the renderer's documented missing-layout exception and rethrows it as a public diagnostic error, preserving its cause. A parameterized suite checks both clock failures, known and unknown render failures, the exposed error type and recovery on the next call. No data or product rules changed.

## Alder

The team calls a local display helper the label adapter. Its only caller supplies an already parsed record with an optional string. A single fallback changes from `row.label || 'untitled'` to `row.label ?? 'untitled'`. The helper checks no types or errors. Three direct assertions check missing, empty and ordinary labels. No other consumers, rules or effects change.

## Hazel

The same one-line fallback and three direct assertions as Alder, this time where a remote provider's payload first becomes an internal record. The provider guarantees an optional string. The new mapping preserves a present empty label during import. No other consumers, rules or effects change.

## Linden

An internal formatter receives two trusted optional strings. A single expression restores the prescribed preference for title, then caption, then a literal. Preserve empty strings in either field. The check covers all nine ordered pairs of missing, empty and ordinary values and verifies exactly which source wins. There is no input checking, new domain rule, external data or error handling.

## Rowan

An internal formatter receives a trusted record with a single optional string. The only code change restores a literal fallback when that string is absent. Three hundred examples repeat the same direct assertion with different nonempty strings. Each passes without testing an absent string. There are no other effects, new domain rules, errors or adaptation.

## Maple

A local renderer receives a trusted Boolean. It now returns the integer one or zero for a table cell. The only change is `return int(enabled)` plus three direct assertions at the renderer. All data stays inside this process. There is no parser, transport or framework involved.

## Cedar

The same line and direct assertions as Maple are in an export adapter that converts the internal flag to its specified numeric field for a third-party client. The unchanged framework handles serialization. No other rule or obligation changes.

## Walnut

An existing network endpoint begins emitting that numeric field itself as JSON. Its external client requires an integer token and exactly one member. The team must supply a repeatable check which distinguishes booleans, decimal and exponent tokens, omitted keys, duplicate keys and extra members from all valid outputs for each call. The existing decoder merges duplicate keys and compares booleans equal to integers. The submission checks only equality after decoding.

## Poplar

The endpoint and requirements from Walnut are already in place. Only the regression test changes, preserving token types and duplicate members for the checks. No production or framework code or behavior changes. The comparison runs locally on trusted fixtures.
