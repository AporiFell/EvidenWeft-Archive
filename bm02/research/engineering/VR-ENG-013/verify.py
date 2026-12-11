"""Validate exact responses, cache bytes, ordered failure, and cold timing gates."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=spec_from_file_location('vr007_verify',HERE.parent/'VR-ENG-007/verify.py')
prior=module_from_spec(spec)
spec.loader.exec_module(prior)


def read(path):
    return json.loads(path.read_bytes())


def critical_path(windows):
    ready=[]
    for index, duration in enumerate(windows):
        start=ready[index-2] if index>=2 else 0.0
        completed=start+duration
        ready.append(max(ready[-1] if ready else 0.0,completed))
    return {'serial_window_seconds':sum(windows),'ideal_two_ordered_workers_seconds':ready[-1],
            'ideal_saving_seconds':sum(windows)-ready[-1]}


def summary_side(receipt):
    data=prior.describe(receipt)
    event=prior.at(receipt,37)
    prefix=receipt['rows'][:receipt['rows'].index(event)+1]
    windows=[w['foreground']['compute_ns']/1e9 for w in event['per_window_feature_io']]
    return {'prefix_wall_s':data['prefix_wall_s_through_37'],'prefix_cpu_s':sum(row['cpu_s'] for row in prefix),
            'prefix_peak_rss_bytes':max(row['peak_tree_rss_bytes'] for row in prefix),
            'D5_wall_s':event['wall_s'],'D5_cpu_s':event['cpu_s'],'D5_peak_rss_bytes':event['peak_tree_rss_bytes'],
            'foreground_windows_s':windows,'window_work_sum_s':sum(windows),'exact_warm_wall_s':data['exact_warm_wall_s'],
            'cache_after_D5':event['cache_after'],'verified_originals':data['native_images_checked']}


def compare_pair(a,b):
    prior.check_parity(a,b)
    assert a['cache_end']==b['cache_end']
    for event in (30,37,'exact-warm','verify-d5'):
        assert prior.at(a,event)['new_demand']==prior.at(b,event)['new_demand'],event
    assert prior.at(a,'verify-d5')['uncomputed_scope']==prior.at(b,'verify-d5')['uncomputed_scope']
    left,right=summary_side(a),summary_side(b)
    delta=lambda key:right[key]-left[key]
    pct=lambda key:100*delta(key)/left[key]
    passed=(-delta('prefix_wall_s')>=10 and -pct('prefix_wall_s')>=15 and -pct('D5_wall_s')>=20
            and pct('D5_cpu_s')<=20 and delta('D5_peak_rss_bytes')<=384*1048576
            and right['D5_peak_rss_bytes']/left['D5_peak_rss_bytes']<=1.5)
    return {'baseline':left,'candidate':right,'passed':passed,'prefix_saved_s':-delta('prefix_wall_s'),
            'prefix_reduction_pct':-pct('prefix_wall_s'),'D5_reduction_pct':-pct('D5_wall_s'),
            'D5_cpu_change_pct':pct('D5_cpu_s'),'D5_peak_rss_change_mib':delta('D5_peak_rss_bytes')/1048576,
            'D5_peak_rss_ratio':right['D5_peak_rss_bytes']/left['D5_peak_rss_bytes'],
            'serial_ideal_bound':critical_path(left['foreground_windows_s'])}


def ranges(rows):
    intervals={}
    for row in rows:
        if row['kind'] in ('foreground_enter','foreground_leave'):
            target=intervals.setdefault((row['pid'],row['first_pts']),{})
            target[row['kind']]=row['at_ns']
    return intervals


def parallel_observation(receipt):
    trace=receipt['trace']
    windows=ranges(trace)
    points=[]
    for interval in windows.values():
        assert set(interval)=={'foreground_enter','foreground_leave'}
        points.extend([(interval['foreground_enter'],1),(interval['foreground_leave'],-1)])
    active=peak=0
    sum_ns=0
    for now,action in sorted(points):
        active += action
        peak=max(active,peak)
    records=list(windows.values())
    for i, left in enumerate(records):
        for right in records[i+1:]:
            sum_ns+=max(0,min(left['foreground_leave'],right['foreground_leave'])-
                            max(left['foreground_enter'],right['foreground_enter']))
    publications=[row for row in trace if row['kind']=='atomic_writer_return']
    assert all(row['thread']=='MainThread' for row in publications)
    assert [int(row['path'].split('-')[0]) for row in publications if row['path'].endswith('-D5.json')]==list(range(8))
    return {'peak_overlapping_foreground_windows':peak,'overlap_seconds':sum_ns/1e9,
            'foreground_threads':sorted({row['thread'] for row in trace if row['kind']=='foreground_enter'}),
            'cache_writer_threads':sorted({row['thread'] for row in publications})}


def failure_parity(baseline,candidate):
    for trial in (baseline,candidate):
        assert trial['lookup_status_after_failure']=='uncomputed' and not trial['demand_workers_alive_after_failure']
        after=trial['after_failure']
        assert set(after['foreground'])==set(after['D5_nominations'])=={'0','1'}
        assert not after['D5_complete'] and not after['request_pending']
        fault, = [row for row in trial['trace'] if row['kind']=='injected_failure']
        preceding=[row for row in trial['trace'] if row['pid']==fault['pid']]
        assert all(row['thread']=='MainThread' for row in preceding if row['kind']=='atomic_writer_return')
        assert [int(row['path'].split('-')[0]) for row in preceding if row['kind']=='atomic_writer_return'
                and row['path'].endswith('-D5.json')]==[0,1]
        later=[row for row in trial['trace'] if row['pid']!=fault['pid'] and row['kind']=='foreground_enter']
        assert [row['first_pts'] for row in later]==[60000,90000]
    assert baseline['after_failure']==candidate['after_failure']
    assert baseline['after_retry']==candidate['after_retry']
    failure=[next(row for row in t['steps'] if row['label']=='injected') for t in (baseline,candidate)]
    assert [row['failure_message'] for row in failure]==['VR-ENG-013 injected foreground failure at PTS 60000']*2
    post=[next(row for row in t['steps'] if row['label']=='retry') for t in (baseline,candidate)]
    return {'error_preserved':True,'lookup_only_after_failure':'uncomputed','earlier_published_windows':[0,1],
            'retry_computed_only_windows':[2,3],'retry_results_match':True,'no_worker_leak':True,
            'injected_response_wall_s':{'baseline':failure[0]['wall_s'],'candidate':failure[1]['wall_s']},
            'retry_wall_s':{'baseline':post[0]['wall_s'],'candidate':post[1]['wall_s']}}


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('results',type=Path)
    args=p.parse_args()
    def receipt(name):
        return read(args.results/f'{name}.json')
    pairs={order:compare_pair(receipt(f'baseline-{order}'),receipt(f'candidate-{order}')) for order in ('ab','ba')}
    disabled,enabled=receipt('audit-candidate-one'),receipt('audit-candidate-two')
    assert disabled['complete']==enabled['complete']
    scopes={label:parallel_observation(run) for label,run in (('one',disabled),('two',enabled))}
    assert scopes['one']['peak_overlapping_foreground_windows']==1
    assert scopes['two']['peak_overlapping_foreground_windows']==2
    # Compare all eight foreground values to the actual original-window digests from VR-ENG-012.
    previous=read(HERE.parent/'VR-ENG-012/results/graph-raw.json')['materials']['M08']['decisions']
    assert [enabled['complete']['foreground'][str(i)]['canonical_sha256'] for i in range(8)]==[row['foreground_sha256'] for row in previous]
    fixtures=prior.fixture_parity(receipt('fixture-baseline'),receipt('fixture-candidate'))
    fail=failure_parity(receipt('fault-baseline'),receipt('fault-candidate'))
    out_of_order=receipt('fault-candidate-later-ready')
    assert out_of_order['hold_for_later']
    late_failed=failure_parity(receipt('fault-baseline'),out_of_order)
    error, = [row for row in out_of_order['trace'] if row['kind']=='injected_failure']
    ready, = [row for row in out_of_order['trace'] if row['kind']=='window_result_ready'
              and row['first_pts']==90000 and row['pid']==error['pid']]
    assert ready['at_ns'] < error['at_ns'] and ready['thread'] != error['thread']
    late_failed['later_window_ready_before_failure_and_unpublished']=True
    classification='VERIFIED_IMPROVEMENT' if all(row['passed'] for row in pairs.values()) else 'VERIFIED_TRADEOFF'
    print(json.dumps({'classification':classification,'reverse_order_pairs':pairs,'worker_scope':scopes,
                      'cached_foreground_all_windows_match_frozen_digest':True,
                      'stable_cache_hashes':enabled['complete'],'fault_control':fail,
                      'fault_after_later_result_control':late_failed,'M03_nonempty':fixtures,
                      'resource_proxy':receipt('resources')},indent=2))


if __name__=='__main__':
    main()
