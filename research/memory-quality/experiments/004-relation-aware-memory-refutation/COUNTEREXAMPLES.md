# Cases worth keeping

IDs below address [graphs](fixtures/graphs.json), [judgments](fixtures/oracle.json), [decisions](results/decisions.json) and the case field in [raw traces](raw/README.md). The same structure appears in each domain.

|Proposed shortcut|Measured counterexample|Simulated consequence|
|---|---|---|
|Retire all incoming associations|g003. B cites a verified half-hour schedule and disputes A. Both claims became stale. The schedule remained active.|D keeps the correction.|
|Always keep a contradiction|g019. CSV is wrong. That does not establish PDF. A pure guess and an actual correction can have the same relation. Stock retired both.|D trusts the guess. E holds it. A weak lead in g004 warrants review.|
|A causal label is enough|g007 and g009. A recorded delay and an inferred suspension each point to A with caused_by. Both retired. Only the former had separate evidence.|C retires both. D keeps both when the inference lacks its citation.|
|Any second source rescues B|g021 vs g022. A separate dispatch record suffices alone. Editorial approval cannot replace missing data approval. Both have refs [a,c] and both retired.|D rescues both. E holds both. A copy in g024 is traceable back to A and D rejects that inference.|
|All references are cell references|g046. A is evidence for B's edge to C. The cell did not cite A and remained active despite its omitted warrant.|Even E leaves B trusted.|
|One hop always suffices|g036. Only the first step after feed arrival retired. Four unsupported steps remained active.|D retires all five steps. In g038 an independent record establishes totals, so retirement should stop before D.|
|Reverse the edge to save the claim|g025–027. Merely reversing a correlation changed retirement. A causal reversal could change the assertion itself.|Direction is a storage choice for a symmetric association. Do not misencode facts to manipulate lifecycle.|
