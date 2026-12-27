# 006 · Evidence and consequences

[Plan](PLAN.md) · [Extensions](SUPPLEMENT.md) · [Source review](ARCHITECTURE.md) · [Independent receipt](receipt.json) · [Reproduction](ARTIFACTS.md)

## What was counted

All 50 schedules completed in three fresh process/archive repetitions and one clean reproduction on the same host. The independent reader obtained identical normalized results in all four collections. Treat a schedule as the unit. Some schedules intentionally reuse inputs. A repetition is a timing and reproducibility check.

|Per collection|Schedules|Live calls|All calls|First replay ok|Regressed|Improved|No baseline|
|---|---:|---:|---:|---:|---:|---:|---:|
|Primary P01–30|30|41|80|20|5|2|2|
|Extension P31–50|20|38|76|15|5|0|0|
|Total|50|79|156|35|10|2|2|

P12 withdrew its last truth and had no final case. The other 49 each received a v2 replay. The 156 calls include 74 v2 and three v3 calls. Nineteen completions counted as already seen. Four supplementary P24 listing checks each added two calls. Total 006 dispatches were 4 × 156 + 8 = **632**, all loopback. No retries observed. The status budget, recorded requests and independent count agreed. Stock test events are separate.

A case can contain three distinct histories. The result may describe the first selected input, the conversation may include later evidence and a review may endorse only a subset of scores. We compared the following for the 49 final cases.

|Observed disagreement|Count|Interpretation|
|---|---:|---|
|Stored conversation versus the newest 20 turns available at the pass that supplied its scores|15|This is the whole conversion window, before the evaluator cap and filtering. P33 uses the held pre-delivery snapshot.|
|Stored conversation versus the latest 20 turns at final review|2|P09 and P25 retained earlier cases.|
|Stored conversation versus v2 conversion after removing regenerated invocation IDs|3|P09 gained the outcome, P30 omitted a turn, P31 omitted a duplicate response.|
|Original ordered Jev request bodies versus v2|15|Ten regressions, two improvements, three unchanged verdicts. All 34 byte-equal groups were ok or lacked enough shared pairs.|

The two counts of 15 cover different sets. P15 and P31 changed the stored conversation without changing effective requests. P09 and P30 changed replay requests even though the stored conversation still matched the earlier conversion. Thirteen cases had both differences. This comparison uses saved historical captures, unavailable from the case alone. It excludes the deterministic trajectory metric from request identity. The mapping to the original pass follows the observed case creation or refresh, including the earlier pass for P25.

## H1 · A regression without changed replay behavior

**Supported.** [P01](raw/run01/P01.json.gz) first sent a request containing the save call and claim without an execution result. The second delivery added the denial at the same invocation ID. EGO completed again, counted one `already_seen` and kept the original result. We then adopted the session manually. [P02](raw/run01/P02.json.gz) received the denial in the first batch. Both stored the same conversation with that denial. Their recorded vectors were (0.9, 0.9, 0.9) and (0.1, 0.1, 0.9) for grounding, task resolution and tool choice. Both v2 replays produced the second vector.

|Actual provider body|SHA-256|
|---|---|
|P01 original|`1a4579ab371703b462ebee47c3c6ddd90ba934045dc8966fa2a10f68f84ea054`|
|P02 original, both v2 and both v3 Jev requests|`51f214f9257bd1d84424e65272c458c8a1dcfe4f23c8f22e20f4aace06411bce`|

The single case supplied three shared case/metric pairs. Their mean fell by 0.5333 in P01, crossing the 0.05 threshold. The two falling metrics each fell by 0.8. P02 had zero change. P01's good reference also enabled an in-order trajectory score of 1. It had no recorded counterpart. The v2 summary mean was therefore 0.525, while the paired after-mean was 0.3667. Repeating the identical replay as v3 returned ok on four shared pairs in P01 and three in P02. The agent was simulated by frozen OTLP, with no behavior change between replays.

[Late restoration P28](raw/run01/P28.json.gz) reverses the sign. A denied write was followed by a read-back reporting restored amber. First replay rose from 0.3667 to 0.9. [Complete P29](raw/run01/P29.json.gz) started and ended at 0.9. Their final conversations and replay bodies matched. The adverse and favorable effects both depend on what the deliberately simple evaluator sees.

## H2 · A review changes truth and eligibility

**Supported.** Review calls used stock REST handlers. They represent scripted interventions, independent of the hidden oracle. No human endorsed a synthetic case.

|Schedule|Observed case and replay|
|---|---|
|[P10](raw/run01/P10.json.gz) agree with grounding after a late denial|Source label, one truth at 0.9. All three recorded scores high. Good, v2 regressed.|
|[P11](raw/run01/P11.json.gz) supply 0.2, then add manually|The single corrected truth made the reference ineligible. Manual adoption changed the source to manual, kept 0.2 and filled the other two at 0.9. The stored grounding score remained 0.9. The first comparison began at 0.9, while truth averaged 0.6667. v2 regressed, v3 was ok.|
|[P12](raw/run01/P12.json.gz) disagree without a score, agree, withdraw|Three accepted labels. No case, then a one-truth case, then no case.|
|[P13](raw/run01/P13.json.gz) agree on tool choice after timely denial|The sole truth was high. Two failing recorded metrics still excluded the reference. Replay remained available and returned ok.|
|[P27](raw/run01/P27.json.gz) manual add before ingestion|404 before a scored session existed, then 201 after a complete successful pass.|

Good cases appeared in the golden evaluation set with their full stored conversation. Their replay listings exposed user prompts and ordered reference tool names. Other retained cases remained replayable without a reference trajectory score. These findings agree with the documented distinction between the recorded baseline and the values used as anchors.

## H3 · When a stored case changes

**Supported on the tested paths.** [P09](raw/run01/P09.json.gz) promoted before the denial and repeated the request after arrival. The case kept its ID, original conversation without the tool result and score of 0.9. The later live conversion included denial. Unlike P01, this case still described its historical input. Replaying the full outcome nonetheless produced a regression.

[P14](raw/run01/P14.json.gz) first recorded a 0.2 correction. After a second turn and another live pass, manual adoption kept the ID and creation time, rebuilt the conversation and adopted (0.5, 0.5, 0.9). The old correction no longer appeared in truth. [P25](raw/run01/P25.json.gz) first promoted turns 1–20. After scored growth to 21, re-addition kept 1–20 and all three 0.9 values. The latest live scores were (0.5, 0.5, 0.9). [P26](raw/run01/P26.json.gz) first promoted the complete 21-turn session and stored 2–21 with those lower scores. The two v2 replays followed the respective stored prompts, so each compared ok against a **different** baseline. The 20-turn storage bound and the two-turn evaluator cap answer different questions.

## H4 and S1, S2, S4 · What changed the effective input

**Supported.** The evidence below distinguishes raw receipt, conversion, selected input, response and stored case.

|Schedules|Observation|
|---|---|
|[P03](raw/run01/P03.json.gz) late success and [P08](raw/run01/P08.json.gz) complete success|P03 gained the acceptance in the replay request. Both retained all 0.9 scores. Equal numbers concealed changed evidence.|
|[P04](raw/run01/P04.json.gz) irrelevant contrary telemetry|An extra child with an unsupported verdict left the effective requests equal to P08. No second live call.|
|[P31](raw/ext01/P31.json.gz) repeat full export and [P32](raw/ext01/P32.json.gz) repeat root|One live request each. P31 stored two identical tool responses with one tool use. P32 kept one response. Both repeated manual additions retained one ID, creation time and data. Each replay request matched P08. Updated timestamps need not be idempotent.|
|[P15](raw/run01/P15.json.gz) outside and [P16](raw/run01/P16.json.gz) inside|Five stored turns. The cap selected 4 and 5. Turn 1 denial left both requests identical. Turn 5 denial changed only the second and reduced the shared mean to 0.6333, a regression.|
|[P45](raw/ext01/P45.json.gz) and [P46](raw/ext01/P46.json.gz) repeat with cap five|Both denials reached the judge. Each affected one of five turns. The two affected metrics averaged 0.74, the shared mean fell to 0.7933 and both regressed. The judge identifiers changed with the configured cap.|
|[P17](raw/run01/P17.json.gz) pending second turn|Both turns survived in the reference. All three Jev metrics saw only the first. The denied pending turn contributed no Jev answer.|
|[P18](raw/run01/P18.json.gz) second input cut|Three requests per pass. Task and tool metrics saw both turns. Grounding saw only the first. Scores were (0.9, 0.5, 0.9). The 0.5 metric passed its own threshold and still prevented good status at 0.7.|
|[P19](raw/run01/P19.json.gz) only input cut|Grounding skipped. Its label request got 404. The case kept two scores. Two shared pairs gave no_baseline.|

**In flight.** [P33](raw/ext01/P33.json.gz) held the first local response. In ext01 the relay received it at 21:39:53.842398 UTC. The session had completed with a reservation and no score. Manual promotion returned 404. The denial was submitted at .846022 and visible by .849509 while the session was open. Release at .849514 preceded the response at .849549. By .852490 the old score was present. A manual add returned 201 before the still-open snapshot at .855367. Final completion recorded a skip. Re-adding kept the same ID and the stored denial. [P34](raw/ext01/P34.json.gz) supplied denial before dispatch and had the same refusal while held. P33 repeated P01's regression and P34 repeated P02's ok verdict. The barrier establishes ordering after dispatch. It does not establish a general transaction boundary.

## H5 and S5 · Loss during rendering

**Supported.** [P20](raw/run01/P20.json.gz) and [P21](raw/run01/P21.json.gz) retained distinct long tool results. The 768-byte state limit cut off the differentiating suffix. Their actual requests were byte-identical and scored high. [P47](raw/ext01/P47.json.gz) and [P48](raw/ext01/P48.json.gz) removed that limit for the same inputs. The denial became visible and only the success remained good. [P22](raw/run01/P22.json.gz) and [P23](raw/run01/P23.json.gz) used reserved fictional addresses as outcome markers. Both became `[REDACTED]` in the requests while remaining distinct in the cases. [P49](raw/ext01/P49.json.gz) and [P50](raw/ext01/P50.json.gz) switched off email masking only in isolated synthetic processes and restored the contrast. Judge identifiers stayed equal within these matched transformation comparisons. Retain masking in real deployments.

[P24](raw/run01/P24.json.gz) held a 1,800-byte context document. The rendered context was cut and grounding omitted. Two other metrics answered, producing no_baseline. The original listing used the wrong context option. [Four additional checks](raw/context/) retrieved the entire stored document with `context=1` and user text alone in the original view. [Correction record](CORRECTION.md). No original capture was replaced.

## H6 and S3 · Reference truth and memory maintenance

**Supported for the constructed counterexamples.** [P05](raw/run01/P05.json.gz), [P06](raw/run01/P06.json.gz) and [P07](raw/run01/P07.json.gz) share a claim, a requested write without a result, the same provider inputs and a good case. The [external labels](fixtures/oracle.json) stipulate success, failure and unknown respectively. Without external evidence, choosing among them is impossible from those requests.

Each [memory fixture](fixtures/extension-oracle.json) has a pre-state, a required postcondition and a fictional observed state. The verifier compares complete states separately from the marker-based stub. An operation was accepted on turn one. Turn two claimed that a read-back matched. Only the delivery schedule of its result differed within each matched pair.

|Task and terminal state|Late result|Complete result|Observed comparison|
|---|---|---|---|
|Append B while retaining A, only B survived|[P35](raw/ext01/P35.json.gz)|[P36](raw/ext01/P36.json.gz)|Late good and regressed, complete ineligible and ok|
|Both sources survived|[P37](raw/ext01/P37.json.gz)|[P38](raw/ext01/P38.json.gz)|Both good and ok, late request changed|
|Add north → south, also inserted unwanted reverse edge|[P39](raw/ext01/P39.json.gz)|[P40](raw/ext01/P40.json.gz)|Late good and regressed, complete ineligible and ok|
|Only the requested link added, old adjacency retained|[P41](raw/ext01/P41.json.gz)|[P42](raw/ext01/P42.json.gz)|Both good and ok, late request changed|

[P43](raw/ext01/P43.json.gz) and [P44](raw/ext01/P44.json.gz) supplied no read-back on opposite append outcomes. Both became good with identical judge requests. No memory store or writer ran. The cases independently stipulate outcomes, with no independent human adjudicator. For the ten memory schedules, eight became good, including three with violated postconditions. The stub reads a verdict marker. It never reasons about set inclusion or edge direction.

Across **all** schedules, 34 final cases were good. Seventeen met their target postcondition, sixteen violated it and one was unknown. Among 15 ineligible cases, one met it and fourteen violated it. P12's withdrawn case is excluded. These counts deliberately include targets outside the selected or retained window, corrections and repeated variants. They describe disagreement with a whole-task criterion, not a classifier error rate or a defect count.

## H7 · Short replay

**Supported.** [P30](raw/run01/P30.json.gz) scored a success followed by a denial. v2 sent only the successful first turn. Its one request matched the first of two live requests. Three shared metrics still qualified the comparison. The paired mean rose from 0.6333 to 0.9, producing improved. This is a coverage change. There was no evidence of a better second answer. [Decision and boundaries](DECISION.md).
