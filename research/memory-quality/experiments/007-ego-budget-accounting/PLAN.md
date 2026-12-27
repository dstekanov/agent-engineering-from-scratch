# 007 · Preregistration, 2026-12-27 UTC

Does a restart preserve EGO's daily evaluation consumption and admission decisions? Does the current score have a different lifetime from its cost? Decide whether a small, independent upstream contribution is warranted. [005-S2 and S2b](../005-s2b-ego-budget-restoration/README.md) motivate the question. [006](../006-ego-golden-case-provenance/README.md) supplies a replay control only. No change to their records.

## Predictions fixed before new measurements

|ID|Hypothesis and discriminating evidence|
|---|---|
|B1|Independent scored sessions restore settled consumption in the same UTC day. Any missing unit in the clean UTC controls counts against this.|
|B2|A growing session can replace its previous cost. Compare each committed row with each pass and cumulative spend.|
|B3|History can survive without the spend. Require stable result identities across a deficient restart.|
|B4|More than one daily spend dimension is affected. Require both Jev and judge-token discrepancies with provider evidence.|
|B5|A restart can admit otherwise refused work. Require equal prehistory, a named budget refusal and extra wire dispatch in its twin.|
|B6|Scope or profile rules can alter accounting behavior. Distinguish estimate, sample gate, sender share and shared caps.|
|B7|Failed or interrupted work may count differently. Compare attempts, responses, metric success and durable settlement.|
|B8|Existing safeguards may prevent the gap or its operational effect. Test cold reservation floors, additive storage, separate spend and controls even if B2 holds. Distinguish partial from full protection.|
|B9|Restoration preserves UTC daily semantics across supported period boundaries. Compare the same archive and day under differing process time zones. Require real transitions for claims about rollover.|

## Planned arms

1. BR-01 one scored session. BR-02 three singles, split 1+2 and heavier independent batches. BR-03 same-session 1+2. Hold the decision service, clocks and profile fixed. Compare request totals, rows, historical results and remaining capacity.
2. BR-04 one through four turns, with and without intermediate restart. BR-05 add a second session, a no-profile skip and a non-growing reopen. BR-06 repeat growth with a small trailing window.
3. BR-07 combine deterministic Gemini totalTokenCount and Jev. Compare native reservations with reported usage, including missing metadata. BR-08 separate profiles, two authenticated synthetic senders, share and perDay probes. No invented per-profile spend pool.
4. BR-09 non-retryable HTTP, retry then success, incomplete decision and refusal. BR-10 kill only a held local child during dispatch and after a completed pass. Do not infer exact internal phase ordering from sleeps. BR-11 hold the first response through concurrent submissions, compare serial admission. Check whether actual evaluators can overlap via another native route.
5. BR-12 UTC and offset process zones, historical event dates, stock clock tests and, if reachable, natural UTC midnight including a held response. No clock edits or database writes. BR-13 restart twice before and after additional work.
6. BR-14 paired uninterrupted and restarted histories. Use 1+2+3 at six calls so three missing units could fit a cold estimate. Test 1+2 at three to challenge that effect and separate-session controls. Also probe tokens and per-sender limits if feasible.
7. BR-15 golden replay, additive live extension, recalibration and separate interactive evaluations where supported. BR-16 isolated dry run and purge, including during scoring if observable. Separate removal policy from settlement.

## Measurement rules

Use detached EGO main fdbc73d32bfe246192941e6fba7fc374e4cdd0d1, stock readonly trimpath build, macOS arm64, Go 1.27.5 and Python 3.12.4. Freeze exact schedules, config, workload and driver hashes before dispatch. Use the 005 synthetic generator and new loopback-only endpoints in empty homes. Per arm aim for three independent processes and archives plus one new research and EGO checkout with fresh build cache. Same machine, no production inference. Preserve partial runs under new identities. Stop on unexpected provider, data, clock ambiguity or evidence failure. Retry corrections separately. Require successful stock checks and offline recalculation before a recommendation.

Primary measures per archive and checkpoint are wire requests by family, total reported judge tokens, HTTP and result status, global spent and reserved, cap minus both, stored costs by sender and tenant, incremental restoration difference (restored minus pre-stop) and historical difference (restored minus cumulative settled usage). Do not treat an estimate as a request or positive headroom as admission. Separate repeated trials from distinct arms. Use status, actual ingress acknowledgements, provider barriers, read-only archive projections and run histories. Missing sender counters and uncommitted writes are unknown. Compare with the [daily contract](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/online-evaluation.md#L51-L65). A clean completed same-day path should retain each settled unit once. Do not impose that expectation on documented exceptions, purges or in-flight reservations.

PASS means the primary comparison is observable, controls valid and repeatable. FAIL means a failed experimental check. INCONCLUSIVE means conflicting or insufficient evidence. BLOCKED means the interface or conditions did not permit the comparison. Apply these also to subtests. Hypotheses use SUPPORTED, REJECTED or INCONCLUSIVE separately. Recommend GO for a narrowly tested contract violation with operational impact absent matching prior work, CONDITIONAL GO if policy needs clarification, NO-GO if intentional, fixed or duplicated, BLOCKED if evidence cannot decide. No upstream action.
