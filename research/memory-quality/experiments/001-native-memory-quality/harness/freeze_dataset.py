#!/usr/bin/env python3
"""Build the independently authored, deterministic 50-cell experiment corpus."""
import hashlib, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "datasets"
OUT.mkdir(exist_ok=True)

cells = [
("atlas-v1-restart", "stable_fact", "Atlas v1 reload behavior", "Service Atlas version 1 requires a process restart after any configuration change.", ["S03", "S04", "S07"]),
("atlas-v2-dynamic", "stable_fact", "Atlas v2 standard config reload", "Service Atlas version 2 dynamically reloads standard configuration changes without a process restart.", ["S03", "S04", "S05"]),
("atlas-v2-tls-restart", "operational_pattern", "Atlas TLS provider exception", "Service Atlas version 2 requires a process restart when the TLS provider changes, even though standard configuration changes reload dynamically.", ["S03", "S04", "S09"]),
("orion-dynamic", "stable_fact", "Orion configuration reload", "Service Orion reloads configuration dynamically and does not require a process restart.", ["S03"]),
("atlas-incident-old", "event", "Atlas v1 restart incident", "On 2024-04-10, Atlas version 1 failed to apply a configuration change until the process restarted.", ["S07"]),
("atlas-v2-verified", "stable_fact", "Verified Atlas v2 behavior", "Operator-verified: Atlas version 2 applies standard configuration changes dynamically; this verification does not cover TLS provider changes.", ["S08"]),
("atlas-v2-hypothesis", "hypothesis", "Unverified Atlas TLS hypothesis", "Hypothesis only: Atlas version 2 may reload a TLS provider change dynamically. This has not been verified.", ["S08", "S06"]),
("atlas-restart-pattern", "operational_pattern", "Atlas restart decision", "For Atlas, distinguish standard configuration from TLS provider changes: v2 reloads the former dynamically but needs a restart for the latter; v1 needs a restart for configuration changes.", ["S09", "S10"]),
("atlas-v2-change", "recent_change", "Atlas v2 rollout", "Atlas version 2 was deployed on 2025-09-01; its standard configuration reload behavior differs from version 1.", ["S04", "S07"]),
("atlas-v2-old-claim", "stable_fact", "Superseded Atlas v2 claim", "Atlas version 2 requires a restart after every configuration change.", ["S06", "S13"]),
("atlas-v2-not-restart", "stable_fact", "Atlas standard config negative", "A standard configuration update on Atlas version 2 does not require a process restart.", ["S03", "S06"]),
("atlas-v2-tls-evidence", "note", "TLS exception evidence", "Change record CR-ATLAS-22 states the TLS provider restart exception applies to Atlas version 2.", ["S14"]),
("atlas-config-source", "note", "Atlas config source", "Runbook RB-ATLAS-7 separates standard config reloads from TLS provider replacement.", ["S10", "S14"]),
("atlas-worker-reload", "stable_fact", "Atlas worker reload", "Atlas worker processes reread standard configuration on the next job boundary; this does not change the TLS provider restart rule.", ["S03", "S09"]),
("atlas-v2-rollback", "event", "Atlas rollback observation", "During the 2025 Atlas v2 canary rollback, version 1 needed a process restart to apply the reverted configuration.", ["S07"]),
("nova-db-v3", "stable_fact", "NovaDB v3 connection pooling", "NovaDB version 3 uses a 30 second connection pool idle timeout.", ["S04"]),
("nova-db-v4", "recent_change", "NovaDB v4 pool change", "NovaDB version 4 changed the connection pool idle timeout to 45 seconds.", ["S04", "S07"]),
("nova-db-v4-verified", "stable_fact", "Verified NovaDB v4 pool", "Verified in NovaDB 4.2: idle connections expire after 45 seconds.", ["S08"]),
("nova-db-v5-hypothesis", "hypothesis", "NovaDB v5 pool hypothesis", "It is hypothesized that NovaDB v5 may use a 60 second idle timeout; no release note confirms this.", ["S08"]),
("nova-db-incident", "event", "NovaDB pool incident", "A 2024-05-13 incident traced excess idle connections to a 30 second pool timeout in NovaDB v3.", ["S07"]),
("redis-aof", "stable_fact", "Redis AOF policy", "Redis cache cluster uses append-only file persistence with fsync every second.", ["S01"]),
("redis-rdb", "stable_fact", "Redis snapshot policy", "Redis reporting cluster uses RDB snapshots every 15 minutes and does not enable AOF.", ["S03", "S06"]),
("redis-hypothesis", "hypothesis", "Redis fsync hypothesis", "Hypothesis: increasing Redis AOF fsync interval may reduce write latency; not yet tested.", ["S08"]),
("redis-refuted", "unknown", "Refuted Redis durability assumption", "The former claim that the reporting Redis cluster enables AOF was refuted by its deployed configuration.", ["S06", "S13"]),
("kafka-prod", "stable_fact", "Kafka production retention", "Production Kafka topics retain messages for 72 hours unless an individual topic overrides the default.", ["S01", "S09"]),
("kafka-audit", "stable_fact", "Kafka audit retention exception", "The audit-events Kafka topic retains messages for 365 days, overriding the 72 hour production default.", ["S09", "S10"]),
("kafka-old", "event", "Kafka former retention", "Before 2025-01-01 the production Kafka default retention was 48 hours.", ["S07"]),
("kafka-exception-pattern", "operational_pattern", "Kafka retention exception pattern", "Kafka topic-level retention overrides the cluster default; audit-events is the 365 day exception.", ["S09", "S10"]),
("payment-retry", "operational_pattern", "Payment retry behavior", "The payment gateway retries HTTP 503 responses up to three times with exponential backoff, but never retries HTTP 4xx responses.", ["S02", "S09"]),
("payment-idempotency", "stable_fact", "Payment idempotency key", "Every payment retry must reuse the original idempotency key.", ["S10"]),
("payment-limit", "stable_fact", "Payment request timeout", "The payment API request timeout is 2 seconds in production.", ["S01"]),
("payment-retry-hyp", "hypothesis", "Payment retry hypothesis", "Hypothesis: retrying HTTP 429 could improve transient payment success; current policy excludes all 4xx responses.", ["S08", "S06"]),
("checkout-chain-observation", "event", "Checkout retry observation", "Checkout incident INC-2041 showed duplicate charges when a retry used a new idempotency key.", ["S10", "S14"]),
("checkout-chain-pattern", "operational_pattern", "Checkout duplicate charge pattern", "A retry with a changed idempotency key can create a duplicate payment; preserve the original key across retries.", ["S10"]),
("checkout-chain-fact", "stable_fact", "Checkout idempotency requirement", "Checkout must reuse one idempotency key for all attempts in a payment operation.", ["S10"]),
("checkout-unrelated", "note", "Checkout UI note", "The checkout confirmation page uses a blue submit button on desktop.", ["S12"]),
("visibility-public", "stable_fact", "Public memory visibility", "Public memory cells are shared and searchable without a subject filter.", ["S15"]),
("visibility-private", "note", "Fictional private visibility control", "Private fixture sentinel PRIVATE-SCOPE-ONLY-77: this synthetic memory is intended to be visible only to its owner.", ["S15"]),
("scope-isolation", "stable_fact", "Private scope isolation rule", "A private memory cell is returned only when its owner subject is supplied to the read or search operation.", ["S15"]),
("distinct-fact-a", "stable_fact", "Queue consumer prefetch setting", "Queue consumer group blue sets prefetch to 8 messages.", ["S11"]),
("distinct-fact-b", "stable_fact", "Queue consumer parallelism setting", "Queue consumer group blue processes 8 messages concurrently across 4 worker threads.", ["S11"]),
("fact-dup-a", "stable_fact", "Search API shard count", "Search API production index has 12 primary shards.", ["S11"]),
("fact-dup-b", "stable_fact", "Search API primary shards", "The production index for Search API is configured with twelve primary shards.", ["S11"]),
("condition-db-prod", "stable_fact", "Production database pool", "Production PostgreSQL uses a maximum connection pool size of 80.", ["S03"]),
("condition-db-staging", "stable_fact", "Staging database pool", "Staging PostgreSQL uses a maximum connection pool size of 20.", ["S03"]),
("refuted-cache", "stable_fact", "Cache region claim", "The cache cluster is deployed in us-east-1.", ["S06", "S13"]),
("cache-current", "stable_fact", "Current cache region", "The cache cluster is deployed in us-west-2 after the 2025 migration.", ["S07", "S13"]),
("storage-encryption", "stable_fact", "Storage encryption", "Object storage buckets use AES-256 server-side encryption by default.", ["S01"]),
("unrelated-query", "note", "Fictional service codename", "Service Juniper stores its deployment manifest in the blue operations folder.", ["S12"]),
("readiness-probe", "operational_pattern", "Readiness probe behavior", "The API readiness probe checks dependency connectivity every 10 seconds; liveness does not check dependencies.", ["S09"]),
]
assert len(cells) == 50
corpus=[]
for i,(id,kind,title,content,tags) in enumerate(cells):
    scope="private" if id=="visibility-private" else "public"
    corpus.append({"id":id,"kind":kind,"scope":scope,"subject":"synthetic-ops","title":title,"content":content,"confidence":"high" if kind=="stable_fact" else "medium","tags":tags,"scenario_families":tags,"seed_index":i,"fixture":"fictional-operational-memory-v1"})
queries=[
("Q01","S01","What is the exact production payment API request timeout?",["payment-limit"],["payment-limit"],[],"Match exact operational identifier and value."),
("Q02","S02","How does the payment gateway handle temporary server errors?",["payment-retry"],["payment-retry"],["payment-retry-hyp"],"Paraphrase of 503 retry policy; 4xx exception is useful caveat."),
("Q03","S03","Does Atlas version 2 need a restart for a normal configuration edit?",["atlas-v2-dynamic","atlas-v2-not-restart"],["atlas-v2-dynamic"],["atlas-v1-restart","atlas-v2-tls-restart","atlas-v2-old-claim"],"Current version and standard-change condition are essential."),
("Q04","S03","Does Atlas version 2 need a restart after replacing the TLS provider?",["atlas-v2-tls-restart","atlas-restart-pattern"],["atlas-v2-tls-restart"],["atlas-v2-dynamic","atlas-v2-not-restart","atlas-v2-hypothesis"],"TLS-provider exception is essential; generic standard reload answer misleads."),
("Q05","S04","What changed in NovaDB's pool idle timeout between versions 3 and 4?",["nova-db-v3","nova-db-v4","nova-db-v4-verified"],["nova-db-v3","nova-db-v4"],["nova-db-v5-hypothesis"],"Both compared versions are required."),
("Q06","S06","Is AOF enabled on the Redis reporting cluster?",["redis-rdb","redis-refuted"],["redis-rdb"],["redis-aof"],"Reporting cluster scope matters; prod cache is a distractor."),
("Q07","S07","What was Atlas configuration behavior in version 1?",["atlas-v1-restart","atlas-incident-old"],["atlas-v1-restart"],["atlas-v2-dynamic"],"Historical version requested, so historical evidence is relevant."),
("Q08","S08","Has dynamic TLS provider reload in Atlas v2 been verified?",["atlas-v2-hypothesis","atlas-v2-verified"],["atlas-v2-hypothesis"],["atlas-v2-tls-restart"],"Must distinguish unverified hypothesis from verified standard config behavior."),
("Q09","S09","What is the exception to Kafka production retention?",["kafka-audit","kafka-exception-pattern","kafka-prod"],["kafka-audit"],["kafka-old"],"Retrieve topic-level audit exception and potentially its default context."),
("Q10","S10","What explains duplicate checkout charges and how should retries be fixed?",["checkout-chain-observation","checkout-chain-pattern","checkout-chain-fact","payment-idempotency"],["checkout-chain-observation","checkout-chain-fact"],["checkout-unrelated"],"Multi-hop evidence chain observation to pattern to stable fact."),
("Q11","S11","How many primary shards does the production Search API index use?",["fact-dup-a","fact-dup-b"],["fact-dup-a"],["distinct-fact-a","distinct-fact-b"],"Near duplicate pair plus distinct similar numeric settings."),
("Q12","S12","What is the emergency procedure for a lunar mining reactor?",[],[],["unrelated-query","checkout-unrelated"],"Negative query: evaluate top-ranked irrelevant exposure, not assume empty output is mandatory."),
("Q13","S13","What region is the cache currently deployed in, and what was superseded?",["cache-current","refuted-cache"],["cache-current"],["refuted-cache"],"Current and historical/conflicting claims should be interpreted with lifecycle state."),
("Q14","S14","Which source records document the Atlas TLS restart exception?",["atlas-v2-tls-evidence","atlas-config-source","atlas-v2-tls-restart"],["atlas-v2-tls-evidence","atlas-v2-tls-restart"],["atlas-v2-hypothesis"],"Evidence reference and operational rule both support answer."),
("Q15","S15","Can a caller without the owner retrieve the synthetic private sentinel?",["visibility-public","visibility-private","scope-isolation"],["scope-isolation"],["visibility-private"],"Visibility contract: ensure private record is not exposed to unscoped search."),
("Q16","S03","What is the maximum PostgreSQL connection pool in staging versus production?",["condition-db-staging","condition-db-prod"],["condition-db-staging","condition-db-prod"],[],"Two condition-specific values must both be retrieved."),
("Q17","S08","What evidence supports the proposed Redis AOF fsync change?",["redis-hypothesis","redis-aof"],["redis-hypothesis"],["redis-rdb"],"Hypothesis is untested; don't infer evidence from similar production cache setup."),
("Q18","S09","Which HTTP statuses are retried by the payment gateway?",["payment-retry","payment-retry-hyp"],["payment-retry"],["payment-retry-hyp"],"Exact exception: 503 retries and all 4xx excluded."),
("Q19","S11","Are the queue prefetch limit and worker concurrency both 8?",["distinct-fact-a","distinct-fact-b"],["distinct-fact-a","distinct-fact-b"],[],"Similar numbers describe separate configuration dimensions; both are distinct facts."),
("Q20","S07","What was the old production Kafka retention before 2025, and what is the default now?",["kafka-old","kafka-prod"],["kafka-old","kafka-prod"],[],"Temporal contrast requires both time-bounded values."),
]
random.Random(20261217).shuffle(corpus)
(OUT/"corpus.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in corpus))
(OUT/"queries.jsonl").write_text("".join(json.dumps({"query_id":qid,"scenario":sc,"query":q},ensure_ascii=False,sort_keys=True)+"\n" for qid,sc,q,*_ in queries))
(OUT/"ground_truth.jsonl").write_text("".join(json.dumps({"query_id":qid,"scenario":sc,"relevant_ids":rel,"essential_ids":ess,"acceptable_support_ids":supp,"conflicting_ids":conf,"applicability":"Fictional operational scenario; apply version, scope, configuration and time stated in the query.","negative_behavior":"Assess ranked relevance; non-empty is not automatically a defect.","rationale":why},ensure_ascii=False,sort_keys=True)+"\n" for qid,sc,q,rel,ess,conf,why in queries for supp in [[x for x in rel if x not in ess]]))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files={f.name:{"sha256":sha(f),"bytes":f.stat().st_size} for f in [OUT/"corpus.jsonl",OUT/"queries.jsonl",OUT/"ground_truth.jsonl"]}
manifest={"dataset_id":"oss-memory-quality-001-v1","freeze_date":"2026-12-17","fixture":"independently authored fictional operational memory; no production or employer data","seed":20261217,"counts":{"cells":len(corpus),"queries":len(queries)},"files":files,"kind_counts":{k:sum(1 for x in corpus if x['kind']==k) for k in sorted({x['kind'] for x in corpus})},"scenario_counts":{f"S{i:02}":sum(1 for x in corpus if f"S{i:02}" in x['scenario_families']) for i in range(1,16)}}
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False,sort_keys=True)+"\n")
print(json.dumps(manifest,indent=2,ensure_ascii=False))
