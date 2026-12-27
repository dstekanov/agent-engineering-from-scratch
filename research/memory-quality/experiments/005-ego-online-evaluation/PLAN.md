# Experiment 005 · EGO online evaluation

## Question and prior evidence

Can a consumer associate a live score with the exact behavior and evidence judged, including after later telemetry? Can an autonomous memory writer use it as independent verification? Decide whether a small upstream contribution is warranted. Do not assume a defect. Experiment 005 follows [004](../004-relation-aware-memory-refutation/README.md) in the [register](../../00-home/index.md). No new OSS number. Research 035/036 (December 23–24) are owner-reported antecedents. No original reports or runs identified in this repository, recent accessible research chat titles or targeted Drive filenames. Treat the supplied code fragments and late-root scenario as leads only. Earlier [discovery](../../knowledge/patterns/typed-links-and-maintenance/README.md) and [OSS-018C](../../knowledge/patterns/typed-links-and-maintenance/oss-018c-design-review.md) leave actual learning unmeasured.

## Baseline before execution

2026-12-27 UTC. Research main and origin/main at 1cafbec3e2a8f7519b3e9b534241d78845569893, clean. Independently resolved [EGO main](https://github.com/triageagent-dev/ego/commit/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1) and [release v0.11.0](https://github.com/triageagent-dev/ego/releases/tag/v0.11.0) to fdbc73d32bfe246192941e6fba7fc374e4cdd0d1, identical to the historical reference. Detached pristine source, build outside. macOS 26.7.3 arm64, Go launcher 1.23.5 resolves go1.27.5, Python 3.12.4 standard library. Freeze generator, OTLP bytes, profile and driver by Git and SHA-256 before measurement. Run existing Go tests separately. [Growth intent](https://github.com/triageagent-dev/ego/commit/20f75d8134061c07857520983e1650fd60b4945e) and [plain session test](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/plain_sessions_test.go#L72-L111) suggest count-based cost control. Jev [details](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/decision/eval.go#L396-L448) may already identify the judged subset. Check all accessible metadata.

## Preregistered predictions

|ID|Testable expectation and disconfirmation|
|---|---|
|H1|Re-exposing equivalent completed input does not send a second request. Count a second request against it only after proving equivalent input.|
|H2|A delayed tool result can change the exact request at equal invocation count. Raw span growth alone fails this test.|
|H3|A valid delayed parent can collapse two reconstructed invocations into one. Require actual conversion at both times.|
|H4|At least one changed request at equal or lower count retains a score and records already_seen. A changed raw trace with equivalent requests is a negative control.|
|H5|Five turns capped at two send only the newest two but persist five in the online evaluation row. Compare to actual request order and run details.|
|H6|Competing explanation. Existing metadata identifies the exact judged evidence or reliably indicates continued applicability. Look for per-turn IDs, judge identity, bodies, snapshots, hashes, labels, replay versions, change flags and immutable links. Reject sufficiency only for demonstrated ambiguity.|
|H7|Determining a change need not schedule another judge. Check if supported conversion distinguishes the tested changes locally with no new calls, validate against isolated real requests. Scope any surrogate to matching fixtures. No claim of a general native detector.|

## Matrix and gates

One unit is a synthetic plain session in a fresh server and archive. Use one matched fresh server per updated state, with identical batches delivered before first completion. Match session, IDs, event times and profile. Compare full ordered decision request bodies, their SHA-256 and independent conversion exports. The mock only answers EGO's own requests. A negative marker lowers the probability, without claiming judge quality. Use one fixed jev_grounded profile, cap two, ample hourly and daily headroom, trivial filter disabled. No remote inference. Run three repetitions per arm and a separate clean replay. Repetitions measure repeatability only.

|Arm|Manipulation|Expected calls in original server by phase and deciding check|
|---|---|---|
|A|One root, model with final text and call, matching tool execution. Redeliver identical root.|1 then 0. Check revival, conversion, matched bytes and skip counter.|
|B|Late contradictory execution for the requested call.|1 then 0. Same invocation, result present only in updated control.|
|C|Write accepted. Late verify then read-back tool executions, both positive and both negative.|1 then 0 then 0. Require each step to reach the matched provider. G supplies the unsupported-span control.|
|D|Two model children with distinct inputs and one missing common agent root. Add root.|2 then 0. Check actual roots, first input, final output and invocation IDs.|
|E|New root and model in a second trace of the same session.|1 then 2. Track replacement, history and actual budget separately.|
|F|Five turns. Delay one tool result on turn 5 or 1 separately.|2 then 0. Only the inside change should alter selected requests. Check excluded context too.|
|G|Duplicate export, reversed delivery order, extra non-tool verification telemetry, same-count tool change.|Compare conversion, raw spans and actual bytes. Expect identical requests except the tool change. Record any non-idempotence.|
|H|Hold first decision request. Ingest negative execution, read current conversion and check persistence before releasing.|1 then 0. Require request A, observed B before response, saved A and later decision. No timer-only inference.|

Observe HTTP acknowledgements, summaries before and after quiet, span trees, ADK exports, status counters, budget, explain, runs/results and read-only SQLite online rows. Never equate queue depth with attempts. Require final decision or report timeout. A completed discriminating test is PASS even if it refutes a prediction. FAIL denotes a failed experimental check, INCONCLUSIVE ambiguous evidence, BLOCKED inaccessible mechanism. Track failures, changes and retries separately. Require repeat agreement for a positive timing claim. Judge a narrow contribution only on material mismatches after checking native evidence and public prior work. Exclude real agents, deployed inference, segment generalization, private traces, and all upstream writes. No automatic retry policy proposal.
