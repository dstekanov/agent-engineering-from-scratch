# 002-B · Results

**The guarded operation solved the two demonstrated stale-snapshot failures on the persisted object.** It did so by rejecting stale intent. Clients needed to reread and check applicability to recover valid additions. A caller using ordinary fetch could see older evidence. An unguarded payload could still replace the result.

[Reporting metrics](results/reporting.json) · [Original metrics](results/original.json) · [Raw inventory](ARTIFACTS.md) · [Executed notebook](notebooks/002b.ipynb) · [Independent replay receipt](verification/receipt.json)

## Identity and counting

- **A** used [stock cd5df3b178e24072ab28e3f93d65213ed31087e4](https://github.com/triageagent-dev/x-ray/commit/cd5df3b178e24072ab28e3f93d65213ed31087e4). Upstream main remained there on 23 December 2026.
- **B** used identical legacy operations on [5a5057e05a40fc668aa3f39f95b26dc6b66476fd](https://github.com/dstekanov/x-ray/commit/5a5057e05a40fc668aa3f39f95b26dc6b66476fd), the direct child of A. **C** used the same binary with persisted fetch and conditional append.
- The [original freeze](https://github.com/dstekanov/agent-engineering-from-scratch/commit/ddc692eb46a37196608b08a245a632334d0ff192) predates the Aster Quay observations. The [reporting freeze](https://github.com/dstekanov/agent-engineering-from-scratch/commit/c34675bc6613c66f6b3bdd0af07d950d5abb6677) predates all new reporting-service observations. Both are retained. [Controls and limitations](LIMITATIONS.md)
- **700 primary case-runs** comprise 90 individual stores, 480 fresh-object rounds in six additional stores, and 130 legacy stores in 65 matched pairs. That is **226 distinct completed primary stores**. New execution supplied 570 cases. Reused S07 supplied 130. The original controls below add 385 functional observations, for 1,085 completed functional observations including controls. The 12,000 serial workflow samples and 60 warm-ups are a different unit. Thirteen incomplete attempts and 20 other excluded benchmark stores remain inventoried separately.

## Requested matrix

| ID | A · stock | B · legacy on fork | C · guarded | Runs |
|---|---|---|---|---:|
| S01 fresh reads | 9/9 refs | 9/9 | 9/9 | 9 |
| S02 shared snapshot | 20/30 refs | 20/30 | 30/30 after retry | 30 |
| S03 one attempt | 160/920 refs | 160/920 | 160/920 | 240 |
| S03 recovery | 920/920 refs | 920/920 | 920/920 | 240 |
| S04 corrected claim and E2 intact | 0/10 | 0/10 | 10/10 | 30 |
| S05 retired refs edited | 3/3 | 3/3 | 0/3 | 9 |
| S06 ordered, duplicate-free final set | 3/3 | 3/3 | 3/3 | 9 |
| S07 historical replay | 65 | 65 | outside comparison | 130 |
| S08 graceful restart | outside comparison | outside comparison | 3/3 preserved | 3 |

### Two writers and corrections

S01 gave E1, E2, E3 in order on the unchanged daily claim in every store. In S02 both reads returned E1. Each A and B workflow received 20/20 successful SDK responses. The independent CR read confirmed E1+E2 before the stale request. Both paths then saved E1+E3, losing **10/10 confirmed E2 additions per arm**, or 10 of 20 acknowledged contributions. C returned ten successes, ten conflicts leaving E1+E2, then ten successful new requests. Loss was 0/10 for E2 and 0/20 overall. S02 retention was 66.7%, 66.7% and 100%. No unexpected claim change in S01–03. [Traces and sequence diagrams](ANALYSIS.md)

In S04 each legacy path rolled back 10/10 confirmed 30-minute corrections to 60 minutes, removed E2 and attached obsolete E3. C returned 10/10 conflicts, rolled back 0/10 and attached obsolete evidence 0/10. No one retried. S05 preserved all nine corrected successors with E2 and a link to the superseded original. Neither legacy arm reactivated history, but both edited it. C rejected all three old tokens. Across S02, S04 and S05, C detected 23/23 stale attempts and each legacy workflow reported 0/23. This supports reporting H1–H4 within the authoritative path.

### S03 · independent client sessions

Every row covers 20 rounds per arm **per policy**, split over two stores. All clients read before release. Each first wave stored one contribution plus E1. Each A/B SDK acknowledged every attempt. C acknowledged one per round. Single-attempt missing counts below include rejected requests. Only SDK successes count toward acknowledged loss.

| Writers | Requested per policy per arm | C first conflicts / attempts | First refs kept / expected | Missing contributions | Retry writes per arm | Final refs with recovery |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 40 | 20/40 | 40/60 | 20 | 20 | 60/60 |
| 5 | 100 | 80/100 | 40/120 | 80 | 80 | 120/120 |
| 10 | 200 | 180/200 | 40/220 | 180 | 180 | 220/220 |
| 25 | 500 | 480/500 | 40/520 | 480 | 480 | 520/520 |
| Total | 840 | 760/840 | 160/920 | 760 | 760 | 920/920 |

The first-attempt contribution rate was 80/840 persisted (9.5%) per policy per arm. Retention including E1 was 17.4%. Across both policies C detected 1,520/1,520 stale first-wave attempts, 90.5% of all 1,680 first attempts. A and B exposed zero. There were zero extra duplicate occurrences in all 480 final sets.

| Arm | Single SDK successes | Acknowledged refs absent | Confirmed persisted then absent | Storage PUT 409s | Recovery successes / attempts | Final complete rounds |
|---|---:|---:|---:|---:|---:|---:|
| A | 840 | 760/840 | 1/81 | 759 | 1,600/1,600 | 80/80 |
| B | 840 | 760/840 | 0/80 | 760 | 1,600/1,600 | 80/80 |
| C | 80 | 0/80 | 0/80 | 760 | 840/1,600 | 80/80 |

The first four columns describe single-attempt rounds. In [A store 2](raw/reporting/S03-2-A.jsonl.gz), race2-25-false stored W23 and then replaced it with W8. Most missing legacy acknowledgements lacked any confirmed persistence. C surfaced rejections explicitly. The small A/B difference is an observed interleaving, with no attribution to the patch.

Recovery used 1,600/840 = 1.90 attempts per requested addition in every arm. **760/760** initially missing contributions returned in each arm. Explicit same-contributor retries accounted for 693/760 in A, 689/760 in B and 760/760 in C. A stale ordinary view could carry a missing ref through another writer's union and lead the original winner to resubmit. All 760/760 retry writes per arm succeeded. Only C gave the caller an explicit rejection to trigger recovery. No retry exceeded one extra write per contributor.

**Readback qualification.** In single-attempt rounds ordinary fetch differed from storage through the two-second polling window in 70/80 A, 67/80 B and **77/80 C**. The separate retry series had first-wave mismatches in 67/80, 71/80 and 77/80 respectively. All 240 final recovery mirrors matched. C's persisted fetch matched the independent read at the recorded checkpoints. Additional C intermediate mismatches occurred at S01 after A (3/3), S02 after A and after rejection (4/10 each), S06 after the first E2 and its repeat (1/3 each), and S08 before shutdown (1/3). Final ordinary reads in these four cases agreed. The next write or restart may change what the mirror sees. Eventual convergence without another write remains unresolved.

### S06 and S08

In each arm all 18 S06 requests succeeded. The six inputs per store caused 0, 1, 0, 1, 1, 0 revision transitions, nine spec changes and nine confirmed PUTs per arm. All ended E1, E2, E3, E4 with unchanged text, zero order errors and no duplicates. A/B used caller-side union. C received duplicate input directly. Original S07 separately rejected a repeated old token. H6 holds for resulting state. S08 stopped cleanly on SIGTERM 3/3 times. All three restarts preserved the full observed object, active state, revision and E1+E2 on both read paths.

### S07 · compatibility and reporting H5

Both arms completed 17 historical variants with three repetitions each and seven extra each for E07 and E08-correct. The 12 common tool schemas matched after excluding the optional fetch flag. The candidate adds one tool. Ordinary responses omit revision. All 656 normalized SDK tool response pairs matched, including six denials per arm. No stable shared-object spec differed.

| Case | Matched behavior in each arm |
|---|---|
| E01 exact and paraphrase | Each dedup-on variant kept incoming E2 only 3/3. Each off variant kept both claims 3/3. |
| E02 explicit ID | Omission retained E1, replacement E2, caller union E1+E2. Repeat kept state 3/3. |
| E03 consolidation | Report unchanged 3/3. Apply retained 3/6 direct and 6/6 through history. |
| E04–06 conditions, correction, lifecycle | Same condition loss with dedup, same correction and linked supersession, same immediate refutation cascade. |
| E07–08 stale operations | Both lost E2 10/10, both restored obsolete text 10/10. Retired originals were editable without reactivation. |
| E09–10 negatives and restart | Duplicate input stored an extra occurrence 3/3. Same denials and invalid associations. Stable fields survived 3/3 restarts despite timestamp precision differences. |

**Qualified compatibility.** Whole CR lists agreed in 151/160 comparisons and 61/65 run pairs. Only A contained e1 at E02-r2 after_union, e1/e2 at E08-correct-r5 and e1/e2/ec at E08-supersede-r1 (original, after_b and after_a in each). Only B contained e1/e2/eo at E09-r1 after_add and after_retry. These ancillary notes were outside the [target-specific barrier](../002-evidence-preservation/harness/main.go#L153-L180). Their absence was observed, including at the last E08 checks. Asynchronous persistence is plausible. The evidence cannot distinguish delay from permanent omission or establish a regression. Full inventory equivalence remains unproven. Generated timestamp values, UID, revision values and set iteration were excluded as planned. [Detailed differences](results/original.json)

## Latency

Reporting contribution calls, including rejected attempts. Excludes creation, correction, supersession and observer calls. These pooled distributions mix schedules and client counts. All times below are milliseconds. [Per-size, per-policy timings, read times and recovery overhead](results/reporting.json) use microseconds.

| Arm | Calls | Median | p95 | Maximum | Retry calls | Retry median |
|---|---:|---:|---:|---:|---:|---:|
| A | 2,497 | 0.987 | 5.370 | 209.290 | 760 | 0.502 |
| B | 2,497 | 1.037 | 6.250 | 62.436 | 760 | 0.499 |
| C | 2,510 | 9.751 | 17.974 | 30.885 | 770 | 2.968 |

Median S03 elapsed from release through final readback in ms, single / recovery (20 per cell per policy). Mirror polling often consumed the full two seconds. The legacy waiting rule adds 45 ms per checkpoint. These times do not isolate server performance.

| Clients | A | B | C |
|---:|---:|---:|---:|
| 2 | 79 / 159 | 55 / 2,160 | 2,013 / 2,032 |
| 5 | 2,062 / 2,330 | 2,060 / 2,330 | 2,018 / 2,055 |
| 10 | 2,062 / 2,604 | 2,061 / 2,610 | 2,020 / 2,104 |
| 25 | 2,075 / 3,438 | 2,077 / 3,431 | 2,025 / 2,190 |

Original S17 ran on the candidate only. Each entry below is a median from 1,000 samples after five warm-ups. A legacy acknowledgement can precede storage. The observed workflow includes the polling interval. Retry starts with a deliberate stale append, reread and verification. The last column is the difference of workflow medians, not a paired measurement.

| Starting refs | Legacy ack | Guarded ack | Legacy workflow | Guarded workflow | Retry workflow | Extra ms |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.318 | 2.293 | 14.127 | 4.074 | 4.569 | 0.495 |
| 10 | 0.332 | 2.065 | 14.022 | 3.692 | 4.527 | 0.835 |
| 100 | 0.365 | 2.374 | 14.147 | 4.222 | 4.933 | 0.711 |
| 1,000 | 0.679 | 6.354 | 16.353 | 11.227 | 12.405 | 1.178 |

[Original timing distributions](results/original.json) include nearest-rank p95, p99 at n ≥ 1,000, maximum, rejection time, API counts and process CPU. The per_second field is the reciprocal mean workflow duration excluding inter-sample setup. It does not represent sustained throughput.

## Additional evidence from the earlier schedule

The following IDs use the [original numbering](SCENARIOS.md). These observations are separate from the reporting matrix.

- S02 and S04 each reproduced ten guarded conflicts on Aster Quay. All ten valid retries preserved the union. All ten corrections survived. Ten D controls rejected stale administrative writes.
- S03 ran 30 rounds per mode at 2, 5, 10, 25 and 50 writers on admin-seeded targets. 150 single-wave winners and 2,760 recovery-series successes survived. Across the 300 rounds there were 5,220 rejected attempts in 8,130 calls. All final mirrors matched. The different seeding path matters for interpreting reporting S03.
- S05–10 covered supersession, inactive targets, invalid inputs, recreation, scope/origin limits and abrupt restart. Three recovered S05 and two additional completed initial S05 stores protected the original. Three stores each passed the other cases. The handler supplement also denied 10/10 member and 10/10 reader writes.
- S11 used two real processes sharing one local store with leader election in each of three runs. One initial winner, successful retry and both ordinary mirrors agreed in each. S12 initial scheduling produced 3/12 stale conflicts. Holding the index PUT produced 12/12, with recovery. Evidence survived three scheduled overlaps. These are bounded schedules.
- S13 delayed a legacy PUT after version selection. All ten storage conflicts preserved the guarded addition but ordinary reads still differed through two seconds. A subsequent unguarded replacement removed it 10/10. In ten independent handler runs a queued legacy payload released before selecting its base overwrote the confirmed addition 10/10. All ten delayed deadline checks also allowed a write crossing expiry. [Boundary records](raw/boundary/)
- S14 gave zero false confirmations in 15 fault cases. All three lost replies hid successful writes. S16 accepted nonexistent and conditionally irrelevant refs and accepted old evidence on a corrected claim with a fresh token in 3/3 stores. Revision agreement does not establish support.
- S15 is counted once in S07 above. S17 is reported separately. [Failures and exclusions](LIMITATIONS.md) and [source assessment](ARCHITECTURE-REVIEW.md) explain why these results support **NO-GO for this implementation**.
