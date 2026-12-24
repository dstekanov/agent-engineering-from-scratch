# Prior art and design implications

Focused primary-source review, 24 December 2026 UTC. Some checks are limited to abstracts or bibliographic records. These are design analogies. X-Ray neither promises logical closure nor supplies an inference calculus.

|Source|Mechanism and use here|Boundary|
|---|---|---|
|C. E. Alchourrón, P. Gärdenfors, D. Makinson (1985), [On the Logic of Theory Change: Partial Meet Contraction and Revision Functions](https://www.cs.huji.ac.il/w~lehmann/nonmon/AGM_JSL.pdf)|AGM contraction selects among maximal remainders that omit a proposition. Distinguish withdrawing an assertion from introducing its negation.|A ranked collection of English notes has no specified consequence operator or selection function.|
|Jon Doyle (1979), [A Truth Maintenance System](https://doi.org/10.1016/0004-3702(79)90008-0)|Justification-based truth maintenance tracks reasons for current acceptance. Dependency-directed backtracking revisits relevant assumptions. Test genuine support paths separately from traversal.|A generic edge supplies neither the positive nor negative prerequisites of a JTMS justification.|
|Johan de Kleer (1986), [An Assumption-Based TMS](https://doi.org/10.1016/0004-3702(86)90080-9)|ATMS maintains sets of assumptions under which a conclusion holds. S10 contrasts two alternative environments with a single joint one.|The flat list A,C cannot specify those alternatives or incompatible assumption sets.|
|Raymond Reiter (1980), [A Logic for Default Reasoning](https://doi.org/10.1016/0004-3702(80)90014-4)|Default conclusions can be defeated as information changes. Separate predicted effects from observed effects.|No formal default rules or extension selection in these cells.|
|W3C (2013), [PROV-DM: The PROV Data Model](https://www.w3.org/TR/prov-dm/)|Derivation, attribution and activities describe lineage. Follow a copied report back to the same source.|Lineage does not certify accuracy or independence.|
|Todd J. Green, Grigoris Karvounarakis, Val Tannen (2007), [Provenance Semirings](https://doi.org/10.1145/1265530.1265535)|Distinguish alternative derivations from combined inputs, a useful representation for S10.|Positive query provenance is no general contradiction solver.|
|Ashish Gupta, Inderpal Singh Mumick, V. S. Subrahmanian (1993), [Maintaining Views Incrementally](https://doi.org/10.1145/170035.170066)|Counting and delete/rederive motivate looking for another derivation after withdrawal, including beyond one hop.|Requires known view rules. Arbitrary link counts cannot substitute.|
|Preston Rasmussen, Pavlo Paliychuk, Travis Beauvais, Jack Ryan, Daniel Chalef (2025), [Zep: A Temporal Knowledge Graph Architecture for Agent Memory, §2.2.3](https://arxiv.org/html/2501.13956v1)|Graphiti compares related edges for temporal contradiction and records invalidation intervals. Separate event validity from relationship validity in S06.|Model-driven, time-sensitive edge updates differ from a deterministic cell retirement. No comparative benchmark here.|

See [implementation review](ARCHITECTURE.md) for the actual operational contract.
