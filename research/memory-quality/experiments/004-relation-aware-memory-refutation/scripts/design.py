"""Materialize frozen graphs and a physically separate adjudication file."""
import json
from pathlib import Path

# Each column supplies a different pair of propositions for a specific domain.
domains = ["reporting", "orders", "releases", "weather", "lending"]
pairs = """
01|Summary emailed,Archive signed|Basket sealed,Refund posted|Build uploaded,Docs approved|Snow fell,Wind peaked|Desk opened,Book returned
02|Job failed,Failure fee due|Payment bounced,Default fee due|Tests failed,Release ineligible|Gauge offline,Offline alert due|Loan overdue,Late fee due
03|The reporting service runs every 60 minutes.,The reporting service runs every 30 minutes.|Parcel delivered to North,Parcel delivered to South|Live version is 7,Live version is 8|Station uses Fahrenheit,Station uses Celsius|Copy 8 is on shelf A,Copy 8 is on shelf B
04|Output is CSV,Output is PDF|Delivery is by rail,Delivery is by road|Target OS is Linux,Target OS is BSD|Front moved east,Front moved west|Only loan term is 14 days,Only loan term is 21 days
05|Queue length doubled,Delivery latency doubled|Traffic rose,Returns rose|Diff size grew,Build time grew|Humidity rose,Fog hours rose|Visits fell,Loans fell
06|Export finished,Mail sent|Invoice printed,Parcel collected|Image signed,Canary started|First frost arrived,Leaves fell|Hold registered,Copy collected
07o|Disk filled,Report delayed|Sorter broke,Dispatch delayed|Builder crashed,Promotion delayed|Ice formed,Sensor stopped|Gate jammed,Return delayed
07i|Quota exceeded,Job suspended|Fraud flag raised,Shipment blocked|Signature expired,Install rejected|Battery drained,Station silent|Fine unpaid,Account blocked
08o|Clock drifted,Daily digest duplicated|Scanner failed,Order count doubled|Cache poisoned,Artifact mismatch detected|Lightning struck,Telemetry dropped|Loan database rebooted,Notice duplicated
08i|Cron disabled,Weekly digest missing|SKU withdrawn,Cart line removed|Token revoked,Publish failed|Antenna damaged,Forecast missing|Patron opted out,Reminder suppressed
09o|Midnight tick occurred,Snapshot created|Payment captured,Receipt issued|Tag pushed,Pipeline started|Threshold crossed,Siren sounded|Due date reached,Notice sent
09i|Month closed,Rollup will run|Return accepted,Refund will issue|Review passed,Deploy will start|Gale detected,Mast will retract|Hold expired,Book will be released
10a|All extracts ready,Report ready|All boxes sealed,Order ready|All checks passed,Build eligible|All gauges calibrated,Network ready|All loans returned,Account clear
10c|Backup says mail sent,Dispatch complete|Vendor says item delivered,Delivery complete|Bot says tag exists,Tag created|Observer reports hail,Hail occurred|Clerk reports return,Return complete
10j|Data approved,Report publishable|Order paid,Order shippable|QA approved,Release permitted|Wind severe,Storm rule satisfied|Address verified,Card issuable
10p|All shards finished,Export complete|Whole order scanned,Order complete|All regions updated,Rollout complete|Full day dry,Day rain free|All volumes located,Set complete
10r|Monitor reports upload,Upload complete|Vendor reports cancellation,Cancellation complete|Dashboard reports rollback,Rollback complete|Bulletin reports snow,Snow recorded|Ledger reports renewal,Renewal complete
11|Report volume rose,Storage usage rose|Discounts rose,Orders rose|Commits fell,Builds fell|Pressure fell,Rainfall rose|Fines fell,Renewals rose
12|Feed arrived,Ingest finished|Stock arrived,Inventory updated|Patch landed,Binary built|Reading arrived,Series updated|Donation arrived,Copy catalogued
13|Exports spiked,CPU rose|Sales peaked,Queues grew|Diff count rose,Tests slowed|Rain intensified,River rose|Visitors surged,Queue length grew
14|Mail volume grew,Latency rose|Baskets grew,Spend grew|Bundles grew,Load time grew|Temperature rose,Humidity fell|Visits grew,Checkouts grew
15|Daily audit passed,Dispatch confirmed|Packing audit passed,Pickup confirmed|Security audit passed,Signing confirmed|Instrument audit passed,Reading confirmed|Shelf audit passed,Stock confirmed
16|Only channel is fax,Only channel is email|Only carrier is Elm,Only carrier is Oak|Only branch is blue,Only branch is green|Only sensor is west,Only sensor is east|Only desk is main,Only desk is annex
17|Mail failed,Failure recorded|Return denied,Denial recorded|Deploy paused,Pause recorded|Gauge froze,Freeze recorded|Copy lost,Loss recorded
""".strip()
facts = {r[0]: r[1:] for r in (s.split('|') for s in pairs.splitlines())}
chains = ['Totals computed;Chart rendered;Digest sent;Delivery logged',
          'Pick started;Box sealed;Truck left;Arrival recorded',
          'Tests started;Image signed;Canary deployed;Traffic switched',
          'Mean computed;Anomaly flagged;Alert raised;Broadcast sent',
          'Label printed;Copy shelved;Copy reserved;Loan issued']
joint = ['Editor approved','Stock reserved','Security approved','Rain severe','Identity verified']
partial = ['Shard one finished','One package scanned','One region updated','First hour dry','Volume one located']
third = ['Memory rose','Staff hours rose','Test costs rose','Runoff rose','Wait time grew']
records = ['scheduler journal','fulfilment register','signed CI log','field recorder','circulation ledger']
K,T,U='KEEP_ACTIVE','RETIRE','REQUIRES_REEVALUATION'
graphs=[]; answers={}; design={}
for i,domain in enumerate(domains):
    def make(code,mode,relation='',direction='BA',weight=.9,variant='',depth=1,origin='derived'):
        a,b=facts[code][i].split(',')
        if variant=='withdraw_effect':
            a,b=b,a
        n=len(graphs)+1
        case=f'g{n:03}'
        nodes={}; gold={}
        def node(x,claim,refs,label,why,source='',independent='',sufficient=False,role='claim',o='derived',prior='accepted'):
            nodes[x]=dict(content=claim,evidenceRefs=refs,links=[],origin=o)
            gold[x]=dict(role=role,before=prior,after={K:'supported',T:'withdrawn or unsupported',U:'unsettled'}[label],
                         original=source or refs,independent=independent,sufficient=sufficient,expected=label,reason=why)
        node('a',a,['event:initial'],T,'Audit withdraws the initial assertion.','initial record',role='target')
        source='Independent '+records[i]+' confirms '+b
        if code=='03' and i==0: source='Verified schedule for every hour with executions at minutes 00 and 30 only.'
        if mode=='partial': source='Sample only. '+partial[i]
        if mode=='joint': source='Second required condition. '+joint[i]
        if mode=='copy': source='Transcription of initial record. '+a
        if mode=='alone': source='Unverified hint about readiness from a separate observer.'
        if mode=='uncertain': source='Unconfirmed suggestion. '+b
        if code=='15': source='Related audit volume peaked during processing.'
        if mode not in ('sole','prediction','chain','implicit','mixed','backup') and code!='12':
            node('c',source,(['a'] if mode=='copy' else []),K,'Preserve the source as a record of what it says, even if derivative.',source,role='record',o='observed')
        label,refs,why= {
            'independent':(K,['c'],'The separate record directly establishes B.'),
            'redundant':(K,['a','c'],'The second route establishes B on its own.'),
            'sole':(T,['a'],'Only A licenses the conclusion under the local rule.'),
            'implicit':(T,[],'Only A licenses the inference. The writer omitted its derivation reference.'),
            'prediction':(T,['a'],'No other basis for this forecast survives.'),
            'uncertain':(U,['c'],'Other alternatives remain possible. The suggestion needs checking.'),
            'alone':(U,['a','c'],'A alone certified readiness. The unverified hint needs follow-up.'),
            'partial':(U,['a','c'],'A sample cannot settle the full claim. Inspect the rest.'),
            'joint':(T,['a','c'],'Local eligibility requires both conditions and the first failed.'),
            'copy':(T,['a','c'],'The second document repeats the withdrawn record.'),
            'location':(T,['a'] if variant in ('cell','both') else [],'Audit A was the only warrant. The writer may omit that dependency.'),
            'chain':(T,[],'Every downstream step requires its predecessor.'),
            'mixed':(T,[],'The first inference requires A.'),
            'backup':(K,[],'Separate observation at the first step restores support.'),
        }[mode]
        if code=='04' and mode=='implicit': why='The sole warrant was a forced binary choice in a domain with more than two alternatives. Withdraw the inference.'
        node('b',b,refs,label,why,refs or 'initial inference from A',
             'c' if 'c' in refs and mode!='copy' else '',label==K,o=origin)
        def edge(x,y,r=relation,ev=None):
            nodes[x]['links'].append(dict(toId=y,relation=r,weight=weight,evidenceRefs=ev or []))
        if code=='12':
            prev='a'; good=False
            for j,x in enumerate('bdefg'[:depth]):
                claim=([b]+chains[i].split(';'))[j]
                independent=mode=='independent' or (mode=='backup' and j==0) or (mode=='mixed' and j%2==1)
                if independent:
                    good=True
                    witness='hijkl'[j]
                    node(witness,'Independent '+records[i]+' entry. '+claim,[],K,'Direct record survives.',records[i],role='record',o='observed')
                    ref=[witness]+([prev] if mode=='backup' else [])
                else: ref=[prev]
                node(x,claim,ref,K if good else T,'Direct record breaks the dependency.' if independent else 'Only the preceding step licenses this step. '+('Its support survives.' if good else 'Its support fails.'),
                     independent=witness if independent else ('via '+prev if good else ''),sufficient=good)
                if independent and mode!='backup': edge(x,prev,'correlates_with')
                prev=x
        elif code=='13':
            node('d',third[i],['event:meter'],K,'Independent meter observed the third trend.',independent='event:meter',sufficient=True)
            edge('b','a');edge('a','d');edge('d','b')
        elif code=='15': edge('b','c','correlates_with',['a'] if variant in ('link','both') else [])
        elif relation:
            if direction in ('BA','both'):edge('b','a')
            if direction in ('AB','both'):edge('a','b')
        if code=='16':
            for x in 'yz':
                node(x,'Old draft. '+a,['a'],T,'Withdrawn before the intervention.',role='history',prior='stale' if x=='y' else 'superseded')
            # A fresh correction is generated by Supersede from z. B is a separate current citation.
            node('u','Correction. '+b,['c'],K,'Register independently confirms correction.',independent='c',sufficient=True,role='successor')
        query=' '.join(b.strip('.').split()[-3:])
        graphs.append(dict(id=case,cells=nodes,query=query,repeat=code=='13',prepare=code=='16'))
        answers[case]=gold
        design[case]=dict(domain=domain,facts=code,scenario='S'+code[:2],evidence=mode,
             relation=relation or ('correlates_with' if code=='15' or (code=='12' and mode in ['mixed','independent']) else 'none'),
             direction=('BC' if code=='15' else 'cycle' if code=='13' else 'chain' if code=='12' else direction if relation else 'none'),
             depth=depth,origin=origin,variant=variant,weight=weight if any(x['links'] for x in nodes.values()) else None)
    make('01','independent');make('02','sole')
    make('03','independent','contradicts');make('04','uncertain','contradicts')
    make('05','independent','correlates_with');make('06','independent','precedes','AB')
    for k,r,d in [('07','caused_by','BA'),('08','explains','AB'),('09','triggers','AB')]:
        make(k+'o','independent',r,d)
        make(k+'i','prediction' if k=='09' else 'sole',r,d)
        make(k+'i','implicit',r,d)
    for k,r in [('06','precedes'),('08o','explains'),('09o','triggers')]:
        make(k,'independent',r,'BA',variant='withdraw_effect')
    make('04','implicit','contradicts')
    for suffix,m in zip('acjpr',['alone','redundant','joint','partial','copy']):make('10'+suffix,m)
    for d in ['AB','BA','both']: make('11','independent','correlates_with',d)
    for depth in [2,3,5]:
        for m in ['chain','independent','mixed','backup']:make('12',m,depth=depth)
    make('13','independent','correlates_with')
    for w in [.1,.5,.9,1.]:make('14','independent','correlates_with',weight=w)
    for v in ['cell','link','both','neither']:make('15','location',variant=v)
    make('16','independent','contradicts')
    for o in ['derived','human','verified','observed']:make('17','sole',origin=o)
for name,data in [('graphs',graphs),('oracle',answers),('design',design)]:
    Path('fixtures/'+name+'.json').write_text(json.dumps(data,indent=2)+'\n')
print(len(graphs),len({(x['domain'],x['facts']) for x in design.values()}))
