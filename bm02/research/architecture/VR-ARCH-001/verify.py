"""Verify complete product receipts and recompute paired estimates without any media."""
from collections import Counter
import json
from pathlib import Path
import sys
from history import module
from spans import SPANS
import trajectory

prior = module('006','verify')
folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('results')


def read(name):
    return json.loads((folder/(name+'.json')).read_bytes())


def pct(base, other):
    return round(100*(1-other/base),4)


def costs(rows):
    return dict(wall_s=round(sum(r['wall_s'] for r in rows),6),
                cpu_s=round(sum(r['cpu_s'] for r in rows),6),
                peak_mib=max(r['peak_tree_rss_bytes'] for r in rows)/1048576)


def history():
    base = read('cp-a')
    historical = {}
    for trial in ('cp-a','par-a','arch-a','arch-b','par-b','cp-b'):
        data = read(trial)
        prior.check_parity(base, data)
        prior.describe(data)
        assert data['audit']['files'] == base['audit']['files']
        assert data['cache_end'] == base['cache_end']
        assert prior.at(data,'verify-d5')['uncomputed_scope']==prior.at(base,'verify-d5')['uncomputed_scope']
        assert bool(data['audit']['leases_bytes']) == trial.startswith('par-')
        assert len(data['source_rgb']) == 20 and all(r['equal'] for r in data['source_rgb'])
        d5 = prior.at(data,37)
        features = [w['foreground'] for w in d5['per_window_feature_io']]
        work = Counter()
        for f in features:
            work.update(f.get('support_work',{}))
        if trial.startswith('arch-'):
            assert all(f['support_work']['peak_colors']==9 for f in features)
            assert work['directed']==work['color_warps']==19040
            assert work['rank8']==2336 and work['mask_output_pixels']==2400000
            work['peak_colors'] = max(f['support_work']['peak_colors'] for f in features)
        historical[trial] = dict(prefix=costs(data['rows'][:data['rows'].index(d5)+1]),
                                 D5=costs([d5]), warm=costs([prior.at(data,'exact-warm')]),
                                 through_last_control=costs(data['rows']), work=work,
                                 foreground_window_sum_s=sum(f['compute_ns'] for f in features)/1e9,
                                 feature_encoding_write_s=sum(f['encode_write_ns'] for f in features)/1e9,
                                 d5_io=d5['node_proc_io_delta'], cache=data['audit']['cache'])
    pairs = {}
    for rep in ('a','b'):
        for baseline, arm in (('cp','arch'),('cp','par'),('par','arch')):
            l, r = [historical[f'{name}-{rep}'] for name in (baseline,arm)]
            delta = {step:{k:pct(l[step][k],r[step][k]) for k in l[step]} for step in ('prefix','D5')}
            if baseline == 'cp' and arm == 'arch':
                delta['passed'] = (min(delta['prefix'][k] for k in ('wall_s','cpu_s')) >= 10
                                   and delta['D5']['peak_mib'] >= -5)
            pairs[f'{baseline}_to_{arm}_{rep}'] = delta
    return dict(trials=historical, reductions_pct=pairs, files_equal=True,
                gate=all(pairs['cp_to_arch_'+i]['passed'] for i in ('a','b')))


def projection(rows):
    return [{k:v for k,v in r.items() if k not in ('io','demand','features','wall_s','cpu_s',
                                                    'rss_samples','peak_tree_rss_bytes')} for r in rows]


def matrix():
    cases = {}
    for material in ('M03','M02','M05','M08'):
        cp, arch = (read(material+'-'+key) for key in ('cp','arch'))
        for k in ('catalogs','files','native','rgb','inventory','spans','source_sha256'):
            assert cp[k] == arch[k], (material,k)
        for left,right in zip(projection(cp['calls']),projection(arch['calls']),strict=True):
            assert left == right,(material,left['event'],[k for k in left if left[k]!=right[k]])
        case = {}
        for data in (cp,arch):
            rows = data['calls']
            steps = {r['event']:r for r in rows}
            assert steps['cold']['hit'] is False and steps['repeat']['hit'] is True
            assert steps['invalid']['failed'] and steps['empty']['output_count']==0
            assert all(v['status']=='uncomputed' for v in steps['lookup']['measurements']['dimensions'].values())
            assert len(data['rgb']) == len(data['native']) and all(v['equal'] for v in data['rgb'])
            if material == 'M03':
                assert steps['cold']['total']==11
                assert steps['deliver']['pts']==[9000,19000]
                assert steps['form_measure']['weights'] == steps['form_revisit']['weights']
                assert steps['form_measure']['weights'] and steps['form_read']['weights'] is None
            if 'reuse' in steps:
                assert all(w['foreground']['status']=='hit' for w in steps['reuse']['features'])
                if data['arm']=='arch':
                    assert all(w['foreground']['raster_nodes']==0 for w in steps['reuse']['features'])
            case[data['arm']] = dict(to_evidence=costs(rows[:rows.index(steps['deliver'])+1]),
                                     all_controls=costs(rows), cold_candidates=steps['cold']['total'],
                                     controls={k:costs([r]) for k,r in steps.items()},
                                     native=len(data['native']), cache=data['cache'])
        cases[material] = case
    return cases


def closure():
    data = read('closure')
    rows = [r for sample in data.values() for r in sample['comparisons']]
    assert len(rows)==12
    for m, spans in SPANS.items():
        gold = read(m+'-cp')['spans']
        for bounds, ref, trial in zip(spans, gold, data[m]['comparisons'], strict=True):
            assert list(bounds) == ref['bounds'] == trial['bounds']
            for method in ('clipped','closed'):
                result = trial[method]
                assert result['equal'] == (result['digest']==ref['digest'])
                if result['equal']:
                    assert result['counts']==ref['counts']
    return dict(spans=len(rows), raw_clip_matches=sum(r['clipped']['equal'] for r in rows),
                closed_matches=sum(r['closed']['equal'] for r in rows),
                full_nodes_no_reuse=sum(r['closed']['work']['full_window_nodes'] for r in rows),
                planned_nodes_no_reuse=sum(r['closed']['work']['raster_nodes'] for r in rows),
                checked_backgrounds=sum(s['ablation']['checks']['background'] for s in data.values()),
                checked_masks=sum(s['ablation']['checks']['mask'] for s in data.values()))


def transient():
    arms = read('transient')
    l, r = arms['cp'], arms['arch']
    assert projection(l['calls']) == projection(r['calls'])
    for k in ('source_sha256','requested','nominated','native','rgb'):
        assert l[k] == r[k]
    assert [v['ordinal'] for v in l['rgb']] and all(v['equal'] for v in l['rgb'])
    return dict(pts=l['requested'], verified=len(l['rgb']))


def carrier():
    item = read('carrier')
    reference = next(c for c in read('M03-cp')['calls'] if c['event']=='cold')
    assert item['carrier_pts'] == reference['page_pts'] and item['native_snapshot_matches_product']
    assert item['equal_except_context'] == (item['full_cells_sha256']==item['projected_cells_sha256']
               and item['full_evidence_digest']==item['projected_evidence_digest'])
    return {arm:dict(sum((Counter(r['operations']) for r in item[arm]['schedules']),Counter()))
            for arm in ('full','projected')} | {k:item[k] for k in ('equal_except_context','exact_identity_equal')}


def paths():
    a,b=read('path-control')
    assert a['source_sha256']==b['source_sha256']==read('cp-a')['source_sha256']
    assert a['historical_rule']!=b['historical_rule'] and a['both_paths']==b['both_paths']
    return dict(legacy_path_sensitive=True, normalized_equal=True)


if __name__ == '__main__':
    print(json.dumps(dict(history=history(),path_control=paths(),matrix=matrix(),closure=closure(),
                          carrier=carrier(),transient=transient(),full_trace=trajectory.verify(read('trajectory'),read('trajectory-cp'))),indent=2))
