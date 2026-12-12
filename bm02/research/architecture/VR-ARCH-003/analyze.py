"""Offline validation only. Takes a directory with reference/ and raw/."""
import json,sys
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
from hashlib import sha256

out=Path(sys.argv[1])
def read(p):
    return json.loads(p.read_bytes())
def write(name,obj):
    (out/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

references={d['index']['source']:d for d in map(read,sorted((out/'reference').glob('*.json')))}
trials={r['tag']:r for r in map(read,sorted((out/'raw').glob('*.json')))}
breakdown,parity,details={},{},[]
def core(r):
    return [r.get(k) for k in ('event','failed','hit','query_digest','catalog','roles','page','total','unknown','png','images','pts')]

def support(r):
    receipt=r.get('receipt',{})
    windows=[{k:v for k,v in w.items() if not k.endswith(('_ns','_bytes','_written','_read'))}
             for w in receipt.get('windows',[])]
    return [receipt.get('reason_digest'),windows,r.get('coverage',{}).get('output_pts')]

def verify(tag,data):
    name,arm,_=tag.split('-')
    ref=references[data['sha256']]['index']
    ordinal={p:i for i,p in enumerate(ref['pts'])}
    assert len(ordinal)==len(ref['pts']) and list(ordinal)==sorted(ordinal)
    base={'recover':'Short','bad':'Short','bare':'Short'}.get(name,name)+'-B-1'
    baseline=trials[base]
    orig={c['event']:c for c in baseline['calls']}
    assert data['png']==baseline['png'] and data['rgb']==baseline['rgb'] and all(c['equal'] for c in data['rgb'])
    all_ids,all_targets=set(),set()
    totals=Counter()
    qs=Counter()
    for r in data['calls']:
        event=r['event']
        if event in ('fail','cancel','fail_lookup','cancel_lookup'):
            assert r['failed'] or r['query_digest']==orig['lookup']['query_digest']
        else:
            gold=orig[event]
            assert core(r)==core(gold),(tag,event,'catalog/query')
            if arm!='A' and name!='fault':
                assert support(r)==support(gold),(tag,event,'logical')
        qs.update(dict(catalogs=int('catalog' in r),queries=int('query_digest' in r),receipts=int('receipt' in r)))
        if 'receipt' in r:
            assert digest(r['receipt'])==r['coverage']['partial_support']['digest']
            for w in r['receipt']['windows']:
                assert set(w['target']).isdisjoint(w['unknown'])
                assert set(w['reads'])<=set(w['support'])
                assert sorted(w['target']+w['unknown'])==list(range(w['count']))
        workers=r['workers']
        raw=[a for w in workers for a in w['reads']]
        pixels={}
        for a in raw:
            for i,h in zip(a['ordinals'],a['rgb'],strict=True):
                assert ref['rgb'][i]==h,(tag,event,i,'canonical RGB')
                pixels[i]=h
            qs['rgb_reads']+=len(a['rgb'])
        sessions=[s for w in workers for s in w['sessions']]
        runs=[s for s in sessions if s['name']=='ffmpeg']
        probes=[s for s in sessions if s['name']=='ffprobe']
        plan=r.get('plan',{})
        segments=plan.get('segments',[])
        if plan:
            assert set(pixels)==set(sum(plan['windows'].values(),[]))
            assert sorted(sum(plan['audit'].values(),[]))==sorted(pixels)
            assert plan['audit']['decoder_output']==[i for seg in segments for i in seg['targets']]
            for seg in segments:
                if seg['route']=='seek':
                    assert seg['time_base']==ref['time_base']
                    assert [ordinal[p] for p in seg['verified_pts']]==seg['targets']
                    qs['verified_seek_frames']+=len(seg['targets'])
        ids=[]
        startup,seek_prefix,tail=0,0,0
        jobs=[]
        for seg in segments:
            jobs.append(seg['targets'])
            if 'rejected' in seg:
                jobs.append(seg['targets'])
        for j,(d,session) in enumerate(zip(r['physical'],runs,strict=True)):
            frames=[ordinal[p] for p in d['pts']]
            assert d['frames']==len(frames),(tag,event,d['frames'],len(frames))
            assert d['seek']==session['seek']
            ids.extend(frames)
            if session['seek']:
                target=jobs[j]
                seek_prefix+=sum(i<target[0] for i in frames)
                tail+=sum(i>target[-1] for i in frames)
            startup+=session['spawn_ns']
        if plan:
            needed=set(plan['audit']['decoder_output'])
        else:
            needed=set(pixels)-all_targets
            if name!='fault':
                assert len(needed)==sum(v['emitted'] for v in raw),(tag,event,len(needed),sum(v['emitted'] for v in raw))
        assert needed<=set(ids)
        overlaps=len(ids)-len(set(ids)-all_ids)
        all_ids.update(ids)
        all_targets.update(pixels)
        row=dict(wall_s=r['wall_s'],cpu_s=r['cpu_s'],rss=r['peak_tree_rss_bytes'],
                 open_s=r['wall_s'] if event=='open' else 0,
                 output=len(r.get('coverage',{}).get('output_pts',[])),
                 support=len(r.get('coverage',{}).get('support_pts',[])),targets=len(pixels),
                 misses=len(needed),decoded=len(ids),duplicate=overlaps,overdecode=len(ids)-len(needed),
                 outside_request=sum(i not in pixels for i in ids),starts=len(runs),
                 seeks=sum(s['seek'] for s in runs),seek_prefix=seek_prefix,seek_tail=tail,
                 ffprobe_calls=len(probes),probe_ns=sum(s['elapsed_ns'] for s in probes),
                 spawn_ns=startup,decoder_ns=sum(s['elapsed_ns'] for s in runs),
                 first_read_ns=sum(s.get('first_read_ns',0) for s in runs),
                 source_read_bytes=sum(d['input_bytes'] for d in r['physical']),
                 raster_bytes=sum(v['bytes'] for v in raw),read_ns=sum(v['read_ns'] for v in raw),
                 rejected=sum('rejected' in s for s in segments),index_fallback=int('index_fallback' in plan),
                 rejected_ns=sum(s.get('rejected_ns',0) for s in segments),
                 recovery_ns=sum(s.get('sequential_ns',0) for s in segments if 'rejected' in s),
                 verify_ns=sum(s['verify_ns'] for s in segments),
                 **{k:plan.get(k,0) for k in ['conversion_ns','distribute_ns','union_ns','planning_ns']},
                 **{k:sum(w.get(k,0) for w in r.get('receipt',{}).get('windows',[])) for k in
                    ['memo_write_ns','memo_bytes_read','memo_bytes_written','plan_ns']},
                 **{k:sum(w['counters'].get(k,0) for w in workers) for k in ['phaseCorrelate','pair_metrics','warpAffine']})
        totals.update(row)
        details.append(dict(tag=tag,event=event,source=data['sha256'],time_base=ref['time_base'],
                            requested=sorted(pixels),missing=sorted(needed),sessions=r['physical'],
                            segments=segments,**row))
    totals.update(dict(unique_decoded=len(all_ids),unique_targets=len(all_targets),
                       cache_bytes=sum(data['calls'][-1]['cache']['bytes'].values()),
                       cache_files=sum(data['calls'][-1]['cache']['files'].values())))
    totals['rss']=max(c['peak_tree_rss_bytes'] for c in data['calls'])
    totals['wall_s']=round(totals['wall_s'],5)
    totals['cpu_s']=round(totals['cpu_s'],4)
    breakdown[tag]=dict(totals)
    parity[tag]=dict(reference=base,counts=dict(qs),normalized_sha256=digest([core(r) for r in data['calls']]),
                     delivery_sha256=digest(data['png']),all_checks_passed=True)

for tag,data in trials.items():
    verify(tag,data)
groups=defaultdict(list)
for tag in breakdown:
    name,arm,rep=tag.split('-')
    if rep.isnumeric():
        groups[name+'-'+arm].append(tag)
medians={k:{field:median(breakdown[r][field] for r in tags) for field in breakdown[tags[0]]}
         for k,tags in groups.items() if len(tags)>=3}
write('DECODE_PARITY.json',parity)
write('PERFORMANCE_BREAKDOWN.json',dict(runs=breakdown,medians=medians))
(out/'DECODE_TRACE.jsonl').write_text(''.join(json.dumps(d,separators=(',',':'))+'\n' for d in details))
print(len(trials),'runs',len(details),'calls',len(medians),'median groups')
