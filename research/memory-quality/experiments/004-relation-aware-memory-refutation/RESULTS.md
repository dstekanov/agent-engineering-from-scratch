# Measured results · stock X-Ray v2.22.2

**Completed all 18 scenario families.** [Protocol cfffad0](https://github.com/dstekanov/agent-engineering-from-scratch/commit/cfffad0ca4d3364b48f850c000806b9152e56655) preceded the driver and every measurement. [Source pins](sources.txt) · [complete counts](results/metrics.json) · [reconstructed counts](verification/receipt.json).

## Coverage and contract

Five fictional domains × 24 distinct fact pairs = 120 families. Direction, origin, missing citation, support, depth and weight variants give 265 graphs. Three independent resets × two real execution layers give 1,590 primary refutations. Five cycles × three resets × two layers add 30 repeat calls, for **1,620 total**. Native made 7,253 POSTs including 7,247 tool calls. The 24 exploratory observations are excluded. No incomplete measured attempts. The Go library used its own Store for every graph. The official SDK called the stock server over MCP with administrative CR seeding. See [environment](ENVIRONMENT.md).

All 795 paired primary interventions agreed on cascade IDs and all resulting statuses, including persisted lifecycle state. All three views satisfied the expected one-hop contract in 795/795 graphs each. The 15 paired cycle repeats caused zero further status changes. Identical ranked and context ID sequences across resets for 530 graph/phase combinations. Below, each graph counts once.

|B → A link, excluding direct A citations|B stale / eligible graphs|What changed|
|---|---:|---|
|triggers|5/5|Initiator retired when the asserted result was withdrawn|
|caused_by|10/10|Observed and inferred effects retired alike|
|correlates_with|55/55|Co-observations also retired|
|precedes|5/5|Earlier event retired when the later event was withdrawn|
|explains|5/5|Explanation retired when its target was withdrawn|
|contradicts|20/20|Strong and weak alternatives both retired|

These 100 observations isolate link eligibility, not truth labels. [Direct counts](results/incoming_only.json). The broader relation strata in metrics.json include other directions, chains and multiple claims per graph.

## Semantic utility

Among 415 initially active evaluated claims across the 265 graphs, A preserved **140/245 (57.1%)** supported claims, retired **105/245 (42.9%)** and retained **70/155 (45.2%)** unsupported claims. It retired all 15 claims labeled for re-evaluation. Precision was 85/205, retirement recall 85/155 and encoded dependency recall 75/125. There were 205 collateral retirements in 265 interventions, one each in 205 graphs and zero in 60. The target, records and history do not enter these rates. Rows are expected dispositions and columns observed ones.

|Expected|Active|Retired|Review|
|---|---:|---:|---:|
|Keep|140|105|0|
|Retire|70|85|0|
|Review|0|15|0|

## Scenario readout

|Test|Measured result on one reset|
|---|---|
|S01–02|Independent B active 5/5. Exclusive citation stale 5/5.|
|S03–04|5/5 independently evidenced contradictions retired. All five weak leads and five unsupported alternatives retired too. The wider contradiction graphs include five separately created successors, accounting for the 5/15 contradiction-stratum preservation statistic.|
|S05–06|Independent correlated B stale 5/5. A precedes B left B active 5/5. Refuting the later endpoint retired the earlier one 5/5. All ten temporal edges remained in exact and persisted history.|
|S07|All 15 effects retired, including five observed effects.|
|S08–09|Per family, 5/5 observed results survived an outgoing A → B link, as did 5/5 inferred results missing their citations. Explicit citations retired 5/5. Withdrawing the effect retired the linked antecedent 5/5.|
|S10|All five structures retired 5/5 each. This includes sufficient C, two ambiguous structures, a joint requirement and a copy.|
|S11|Matched symmetric correlation left B active 5/5 with A → B, 0/5 with B → A and 0/5 with both.|
|S12|Only one step propagated. Unsupported survivors by chain length were 5/15 at two, 10/20 at three and 20/30 at five. 30/135 supported steps retired.|
|S13|In each three-claim cycle A and B became stale, D stayed active. All 5/5 repeated calls returned an empty cascade.|
|S14|Weights .1, .5, .9, 1 produced context activation approximately .06, .30, .54, .60. B retired 20/20. No rank effect detected within matched domain queries.|
|S15|B citing A at cell level only or both locations retired 10/10. B linking to C with A as edge evidence only or neither stayed active 10/10.|
|S16|Prior stale Y and superseded Z stayed retired in 5/5. The linked B retired, the independently corrected successor U stayed active in all five.|
|S17|Derived B retired 5/5. Observed, human and verified B each stayed active 5/5, even in these deliberately unsupported scenarios.|
|S18|See retrieval below. Only Native ran the three MCP read operations.|

## Native retrieval before and after

|Measure|Before|After|
|---|---:|---:|
|Correction Recall@3, @5, @10, each|10/10|5/10|
|Supported claims by exact ID|245/245|245/245|
|Supported claims in ranked search|130/245|30/245|
|Supported claims active but absent from search / active supported|115/245|110/140|
|Unsupported-after claims in search|120/155|35/155|
|Unsupported-after claims in A/B context|120/155|35/155|
|Independent source IDs fetched, including partial evidence|205/205|205/205|
|Sufficient direct witness IDs fetched / searched|185/185 · 130/185|185/185 · 130/185|
|Sufficient witness IDs in A/B context|0/185|0/185|
|Union of A/B context over original reachable IDs|555/555|70/555|
|Link-bearing cells with original links still returned by ID|235/235|235/235|

The five S03 correction targets disappeared from ranking. All five S16 successors remained. The frozen lexical query targets B, so missing unrelated chain steps are not necessarily retrieval errors. Context follows links, not evidence refs. Its denominator is the original reachable graph, including withdrawn anchors. [All resets](results/retrieval_resets.json).

Across 795 primary calls per layer, median and nearest-rank p95 were 2.083 and 3.791 μs in Go, 295.166 and 728.500 μs through the SDK. These local call times exclude persistence waits. [Raw resource totals](raw/resources.json) · [per-intervention timing and alignment](results/runtime.json).
