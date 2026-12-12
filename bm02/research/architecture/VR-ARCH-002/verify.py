"""Recompute totals, support invariants and regressions from archived measurements."""
import json
from collections import Counter
from pathlib import Path
from hashlib import sha256
import sys

root = Path(sys.argv[1])
old = Path(__file__).resolve().parent.parent/'VR-ARCH-001/results'
media = ['M08','M03','M02','M05']
plans = media+['VFR','dense','wide']
check = dict(spans=[],comparisons={},trajectories={},node_checks=0)


def load(name):
    return json.loads((root/(name+'.json')).read_bytes())


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def metrics(calls):
    workers = [w for c in calls for w in c['workers']]
    stats = sum((Counter(w['counters']) for w in workers),Counter())
    reads = [r for w in workers for r in w['reads']]
    windows = [w for c in calls for w in c.get('receipt',{}).get('windows',[])]
    cache = calls[-1]['cache']
    fg = sum(len(w['new_centers']) for w in windows)
    for c in calls:
        features = [v for v in c.get('features',[]) if v['feature']=='foreground']
        if any(v['status']=='miss' for v in features):
            assert all(v['status']=='miss' for v in features)
            fg += len(c['coverage']['support_pts'])
    return dict(wall=round(sum(c['wall_s'] for c in calls),5),cpu=round(sum(c['cpu_s'] for c in calls),4),
                rss=max(c['peak_tree_rss_bytes'] for c in calls),global_centers=fg,
                support=sum(len(c['coverage']['support_pts']) for c in calls if 'coverage' in c),
                output=sum(len(c['coverage']['output_pts']) for c in calls if 'coverage' in c),
                local_scope=sum(len(c['coverage']['support_pts']) for c in calls if c['event']=='local'),
                raster_reads=sum(len(r['ordinals']) for r in reads),raster_bytes=sum(r['bytes'] for r in reads),
                raster_distinct=len({i for r in reads for i in r['ordinals']}),
                emitted=sum(r['emitted'] for r in reads),decoded=sum(sum(c['decoder_frames']) for c in calls),
                quality=stats['quality'],pairs=stats['pair_metrics'],phase=stats['phaseCorrelate'],
                affine=stats['warpAffine'],affine_px=stats['affine_px'],decoder_calls=stats['ffmpeg'],
                cache_bytes=sum(cache['bytes'].values()),cache_files=sum(cache['files'].values()),
                raster_files=cache['files'].get('rasters',0),memo_files=cache['files'].get('partial-v1',0),
                memo_bytes=cache['bytes'].get('partial-v1',0),
                atomic_bytes=stats['persist_bytes'],atomic_ns=stats['persist_ns'],
                **{k:sum(w.get(k,0) for w in windows) for k in
                   ['center_hits','pair_hits','full_center_hits','full_metric_hits','closure_ns','plan_ns',
                    'memo_bytes_read','memo_bytes_written','memo_write_ns']})


def relation(data):
    return [(r['event'],r['failed'],r.get('query_digest'),r.get('catalog'),r.get('roles'),
             r.get('unknown'),r.get('page'),r.get('total'),r.get('hit'),r.get('images'),r['pts'])
            for r in data['calls'] if r['event'] not in ('fail','cancel','fail_lookup','cancel_lookup')]


def inspect(tag):
    d = load(tag)
    name,arm,*repeat = tag.split('-')
    base = load(name+'-A')
    assert d['sha256']==base['sha256'] and d['rgb']==base['rgb'] and d['png']==base['png']
    assert d['png'] and all(q['equal'] for q in d['rgb'])
    assert relation(base)==relation(d), (tag,[x[0] for x,y in zip(relation(base),relation(d)) if x!=y])
    check['comparisons'][tag]=dict(queries=sum('query_digest' in r for r in d['calls'] if '_lookup' not in r['event']),
                                  catalogs=sum('catalog' in r for r in d['calls']),rgb=len(d['rgb']))
    events = {r['event']:r for r in d['calls']}
    assert events['invalid']['failed'] and events['repeat']['hit'] and events['post']['hit']
    assert not events['lookup']['workers'] and not events['empty']['workers']
    if name in media and arm in ['P','I']:
        prior = json.loads((old/f'{name}-cp.json').read_bytes())
        for j,gold in enumerate(prior['spans']):
            receipt = events[str(j)]['receipt']
            assert gold['bounds']==receipt['requested_pts'] and gold['digest']==receipt['reason_digest'],(tag,j)
            if arm=='I' and not repeat:
                check['spans'].append(dict(material=name,**gold))
    if tag=='fault-I':
        for mode in ['fail','cancel']:
            assert events[mode]['failed'] and events[mode+'_lookup']['query_digest']==events['lookup']['query_digest']
        assert events['0']['receipt']['windows'][0]['reads']==[]
        assert events['1']['receipt']['windows'][0]['invalid_memo']
    seen = set()
    for c in d['calls']:
        if 'receipt' not in c:
            continue
        rc = c['receipt']
        assert digest(rc)==c['coverage']['partial_support']['digest']
        assert rc['sufficient_pts']==c['coverage']['output_pts'] and rc['source_sha256']==d['sha256']
        assert rc['outside_output']==c['coverage']['outside_output']=='uncomputed'
        for w in rc['windows']:
            center,target,support = (set(w[k]) for k in ['centers','target','support'])
            assert set(w['unknown'])==set(range(w['count']))-target
            assert target<=center<=support and set(w['reads'])<=support
            assert len(center)==len(w['new_centers'])+w['center_hits']+w.get('full_center_hits',0)
            assert len(w['pairs'])==len(w['new_pairs'])+w['pair_hits']+w['full_metric_hits']
            assert set(w['pairs'])==({i for i in target if i} if 'D5' in w['dimensions'] else set())
            assert w['states']==Counter(w['center_states']) and sum(w['states'].values())==len(center)
            ords = w['source_ordinals']
            assert sorted(sum(ords.values(),[]))==[i+w['first_source_frame'] for i in w['reads']]
            assert len(ords['decoder_output'])==w['emitted']
            if arm=='I' and name!='fault':
                nodes = {(w['context'],kind,i) for kind in ('new_centers','new_pairs') for i in w[kind]}
                assert not nodes & seen
                seen.update(nodes)
            check['node_checks']+=1
    check['trajectories'][tag]=metrics(d['calls'])


for trace in plans:
    for arm in 'ACPI':
        inspect(trace+'-'+arm)
    a,b = [load(trace+'-'+arm)['calls'] for arm in 'PI']
    for x,y in zip(a,b,strict=True):
        if 'receipt' in x and 'receipt' in y:
            assert x['receipt']['reason_digest']==y['receipt']['reason_digest']
            for p,q in zip(x['receipt']['windows'],y['receipt']['windows'],strict=True):
                assert p['node_digest']==q['node_digest']
for tag in ['fault-A','fault-I','M08-A-2','M08-I-2']:
    inspect(tag)
assert len(check['spans'])==12
carrier = load('carrier')
assert carrier['native_snapshot_matches_product'] and carrier['equal_except_context'] and not carrier['exact_identity_equal']
assert carrier['full_evidence_digest']==carrier['projected_evidence_digest']
assert any(q[1]=='sampled_detection_gap' for r in load('VFR-I')['calls'] for _,roles in r.get('roles',[]) for q in roles)
for tag in ['wide-J','bridge-A','bridge-I','bridge-J','bridge-J-2','bridge-I-2']:
    inspect(tag)
    if '-J' in tag:
        counts = sum((Counter(c.get('stage',{})) for c in load(tag)['calls']), Counter())
        assert check['trajectories'][tag]['pairs']==158
        assert counts['motion_edges_reused_on_full_miss']==(158 if tag=='wide-J' else 21)
        assert counts['motion_edges_completed_on_full_miss']==(0 if tag=='wide-J' else 137)
for name,probe in load('delivery').items():
    assert probe['images']==next(c['images'] for c in load(name+'-I')['calls'] if c['event']=='deliver')
oracle = load('oracle')
assert len(oracle['requests'])==35
for key,row in oracle['requests'].items():
    tag,event = key.rsplit('-',1)
    rc = next(c['receipt'] for c in load(tag)['calls'] if c['event']==event)
    assert row['nodes']==rc['windows'][0]['node_digest'] and row['reasons']==rc['reason_digest']
lock = load('lock')
for tag in check['trajectories']:
    media_id = tag.split('-')[0]
    file = {'M08':'M08.mp4','M02':'M02.mp4','M03':'bm01_occluded_swap.mp4','M05':'pan.mp4'}.get(media_id,'VFR.mp4')
    assert load(tag)['sha256']==lock['assets'][file]
print(json.dumps(check,indent=2))
