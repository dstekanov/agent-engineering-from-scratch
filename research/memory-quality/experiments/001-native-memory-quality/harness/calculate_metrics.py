#!/usr/bin/env python3
"""Calculate deterministic query and performance metrics from raw MCP JSONL."""
import csv,json,math,statistics
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
raws=sorted((ROOT/'results/arms').glob('*/retrieval_results.jsonl')); gtfile=ROOT/'datasets/ground_truth.jsonl'
if not raws: raise SystemExit('missing results/arms/*/retrieval_results.jsonl')
gt={x['query_id']:x for x in map(json.loads,gtfile.read_text().splitlines())}
rows=[json.loads(x) for raw in raws for x in raw.read_text().splitlines() if x.strip()]
by=defaultdict(list); latency=defaultdict(list)
for row in rows:
 by[(row['arm'],row['k'])].append(row); latency[(row['arm'],row['k'])].append(row['latency_ms'])
CONDITION_QUERY_IDS={'Q03','Q04'}
TEMPORAL_QUERY_IDS={'Q05','Q07'}
EXCEPTION_QUERY_IDS={'Q04','Q09','Q18'}
MULTIHOP_QUERY_IDS={'Q10'}
def one(row):
 g=gt[row['query_id']]; ids=row.get('ids') or []; K=row['k']; top=ids[:K]
 relevant=set(g['relevant_ids']); essential=set(g['essential_ids']); support=set(g['acceptable_support_ids']); conflicts=set(g['conflicting_ids'])
 if row.get('error'): return None
 hit=bool(set(top)&relevant) if relevant else None
 p=sum(x in relevant for x in top)/max(1,len(top)) if top else 0.0
 rec=sum(x in relevant for x in top)/len(relevant) if relevant else None
 rr=next((1/(i+1) for i,x in enumerate(top) if x in relevant),0.0) if relevant else None
 allreq=float(essential.issubset(top)) if essential else None
 gains={x:(3 if x in essential else 2 if x in relevant else 1 if x in support else 0) for x in set(essential)|relevant|support}
 dcg=sum(gains.get(x,0)/math.log2(i+2) for i,x in enumerate(top))
 ideal=sorted(gains.values(),reverse=True)[:K]
 idcg=sum(x/math.log2(i+2) for i,x in enumerate(ideal));ndcg=dcg/idcg if idcg else None
 qid=row['query_id']
 return {'hit':hit,'precision':p,'recall':rec,'rr':rr,'all_required':allreq,'ndcg':ndcg,'condition_query':qid in CONDITION_QUERY_IDS,'condition_mismatch_rank1':bool(top and top[0] in (conflicts-relevant-support)) if qid in CONDITION_QUERY_IDS else None,'condition_mismatch_within_k':bool(set(top)&(conflicts-relevant-support)) if qid in CONDITION_QUERY_IDS else None,'temporal_query':qid in TEMPORAL_QUERY_IDS,'temporal_mismatch':bool(set(top)&(conflicts-relevant-support)) if qid in TEMPORAL_QUERY_IDS else None,'misleading_exposure':bool(set(top)&(conflicts-relevant-support)),'required_exception':float(bool(set(top)&essential)) if qid in EXCEPTION_QUERY_IDS else None,'multi_hop_complete':allreq if qid in MULTIHOP_QUERY_IDS else None,'empty':not ids,'error':False,'n':1}
metric_rows=[]; latency_rows=[]
for (arm,k), items in sorted(by.items()):
 scores=[]
 for r in items:
  s=one(r)
  if s is not None:scores.append(s)
 def mean(key):
  vals=[x[key] for x in scores if x[key] is not None]
  return sum(vals)/len(vals) if vals else None
 succ=[r for r in items if not r.get('error')]
 m={'arm':arm,'k':k,'attempts':len(items),'successes':len(succ),'tool_errors':sum(bool(r.get('error')) for r in items),'tool_error_rate':sum(bool(r.get('error')) for r in items)/max(1,len(items)),'empty_result_rate':sum(not r.get('ids') for r in succ)/max(1,len(succ)),'hit_at_k':mean('hit'),'precision_at_k':mean('precision'),'recall_at_k':mean('recall'),'mrr':mean('rr'),'all_required_evidence_recall':mean('all_required'),'ndcg_at_k':mean('ndcg'),'condition_query_observations':sum(x['condition_query'] for x in scores),'condition_correct_hit_at_k':sum(bool(x['hit']) for x in scores if x['condition_query'])/max(1,sum(x['condition_query'] for x in scores)),'condition_mismatch_rank1_rate':sum(x['condition_mismatch_rank1'] for x in scores if x['condition_query'])/max(1,sum(x['condition_query'] for x in scores)),'condition_mismatch_within_k_rate':sum(x['condition_mismatch_within_k'] for x in scores if x['condition_query'])/max(1,sum(x['condition_query'] for x in scores)),'temporal_query_observations':sum(x['temporal_query'] for x in scores),'temporal_mismatch_rate':sum(x['temporal_mismatch'] for x in scores if x['temporal_query'])/max(1,sum(x['temporal_query'] for x in scores)),'misleading_evidence_exposure_rate':mean('misleading_exposure'),'required_exception_query_observations':sum(x['required_exception'] is not None for x in scores),'required_exception_retrieval_rate':sum(x['required_exception'] for x in scores if x['required_exception'] is not None)/max(1,sum(x['required_exception'] is not None for x in scores)),'multi_hop_observations':sum(x['multi_hop_complete'] is not None for x in scores),'multi_hop_completion_rate':sum(x['multi_hop_complete'] for x in scores if x['multi_hop_complete'] is not None)/max(1,sum(x['multi_hop_complete'] is not None for x in scores))}
 metric_rows.append(m)
 l=[r['latency_ms'] for r in items if not r.get('error')]
 latency_rows.append({'arm':arm,'k':k,'n':len(l),'median_ms':statistics.median(l) if l else None,'p95_ms':sorted(l)[math.ceil(.95*len(l))-1] if len(l)>=20 else None,'p99_ms':sorted(l)[math.ceil(.99*len(l))-1] if len(l)>=100 else None,'min_ms':min(l) if l else None,'max_ms':max(l) if l else None})
(ROOT/'results/metrics.json').write_text(json.dumps({'metric_definitions':'docs/METRICS.md','groups':metric_rows},indent=2,sort_keys=True)+'\n')
with (ROOT/'results/metrics.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=metric_rows[0].keys());w.writeheader();w.writerows(metric_rows)
with (ROOT/'results/latency.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=latency_rows[0].keys());w.writeheader();w.writerows(latency_rows)
print(json.dumps(metric_rows,indent=2))
