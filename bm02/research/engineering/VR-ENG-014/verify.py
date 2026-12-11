"""Validate two nonempty windows, real and injected admission, and ordered failure."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path

MIB=1<<20
BASELINE='323df669bb806984e18c25b3a75756504d646491'
CANDIDATE='45b1fd5c177997982a63ccd72e0440118960c5f9'
EXPECTED_SOURCE='d31d5968bc6dbb08530962d7c7b200be42cab170196adc9a3abfa93cdaee0e8b'
CLOCK=list(range(0,59900,100))


def read(path):
    return json.loads(path.read_bytes())


def timing(receipt):
    steps=receipt['steps']
    suite=[steps[k]['timing'] for k in ('open','goal','lookup_before','query','latest','originals')]
    return {'complete_wall_s':sum(row['wall_s'] for row in suite),
            'complete_cpu_s':sum(row['cpu_s'] for row in suite),
            'complete_peak_RSS_bytes':max(row['peak_tree_rss_bytes'] for row in suite),
            'D5_wall_s':steps['query']['timing']['wall_s'],
            'D5_cpu_s':steps['query']['timing']['cpu_s'],
            'D5_peak_RSS_bytes':steps['query']['timing']['peak_tree_rss_bytes'],
            'chronological_through_recheck_wall_s':receipt['chronological_before_offline_verification_s'],
            'MCP_initialize_wall_s':receipt['MCP_initialize_wall_s']}


def require_same_evidence(reference,receipt):
    fields=('source_sha256','catalogue_digest','catalogue_count_by_window','catalogue_ordered_pts',
            'catalogue_roles','cache_end','verified_originals')
    assert all(receipt[key]==reference[key] for key in fields)
    assert receipt['source_sha256']==EXPECTED_SOURCE
    assert all(n>0 for n in receipt['catalogue_count_by_window'].values())
    assert {key for key in receipt['cache_end']['foreground']}=={'0','1'}
    coverage,=receipt['cache_end']['D5_complete']
    assert coverage['support_pts']==coverage['output_pts']==CLOCK
    assert coverage['outside_output']=='uncomputed'
    for key,step in reference['steps'].items():
        other=receipt['steps'][key]
        left,right=({k:deepcopy(v) for k,v in row.items() if k!='timing'} for row in (step,other))
        if receipt['mode']=='fault' and key in ('query','latest','query_after_delivery'):
            # Exact requested raster paks can survive the failed request. Only
            # their decode counter differs from the original cold response.
            recorded=[]
            for row in (left,right):
                counts=row['semantics']['computed_scope']['demand_coverage']['catalogue']['computation']
                recorded.append(counts.pop('raster_emitted_by_decoder'))
            assert recorded==[len(CLOCK),0],recorded
        assert left==right,key


def examine_trace(receipt,expect_parallel,injection,*,requests=1):
    trace=receipt['trace']
    decisions=[row for row in trace if row['kind']=='admission_decision']
    assert len(decisions)==requests and all(row['parallel']==expect_parallel for row in decisions)
    audit=[]
    for decision in decisions:
        path=[row for row in trace if row['pid']==decision['pid']]
        observed=[row for row in path if row['kind']=='observe_headroom']
        if receipt['workers_env']==2:
            record,=observed
            assert record['injected']==injection and record['at_ns']<decision['at_ns']
            if receipt['mode']=='unknown':
                assert record['policy_input_bytes'] is None
                required=None
            else:
                budget,=[row for row in path if row['kind']=='estimate_budget']
                required=budget['required_bytes']
                assert (record['policy_input_bytes']>=required)==expect_parallel
                assert budget['at_ns']<decision['at_ns']
        else:
            assert not observed
            record=None
            required=None
        starts=[row for row in path if row['kind']=='work_start']
        assert all(row['at_ns']>decision['at_ns'] for row in path if row['kind'] in ('prepare_plan','pool_create','work_start'))
        assert sorted(row['window'] for row in starts)==[0,1]
        if expect_parallel:
            pool,=[row for row in path if row['kind']=='pool_create']
            assert pool['max_workers']==2 and all(row['thread'].startswith('d5-window_') for row in starts)
            assert len({row['thread'] for row in starts})==2
        else:
            assert not any(row['kind']=='pool_create' for row in path)
            assert all(row['thread']=='MainThread' for row in starts)
            first,=[row for row in path if row['kind']=='work_ready' and row['window']==0]
            assert first['at_ns']<starts[1]['at_ns']
        writes=[row for row in path if row['kind']=='published']
        assert all(row['thread']=='MainThread' for row in writes)
        if not any(row['kind']=='injected_failure' for row in path):
            assert [row['name'] for row in writes if row['name'].endswith('-D5.json')]==['0-D5.json','1-D5.json']
            assert [row['name'].split('-',1)[0] for row in writes if row['name'].endswith('-foreground.zlib')]==['0','1']
            assert writes[-1]['name']=='complete.json'
        else:
            assert not writes
        audit.append({'parallel':expect_parallel,'headroom':record,'required_bytes':required,
                      'threads':sorted({row['thread'] for row in starts}),
                      'pool_created':any(row['kind']=='pool_create' for row in path),'published':[row['name'] for row in writes]})
    return audit


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path)
    root=parser.parse_args().results

    def receipt(name):
        return read(root/f'{name}.json')

    originals=receipt('baseline-ab')
    groups={}
    for order in ('ab','ba'):
        baseline,live,low=(receipt(f'{arm}-{order}') for arm in ('baseline','live','low'))
        assert [obj['products']['evidenweft'] for obj in (baseline,live,low)]==[BASELINE,CANDIDATE,CANDIDATE]
        for trial in (baseline,live,low):
            require_same_evidence(originals,trial)
        baseline,live,low=map(timing,(baseline,live,low))
        gain=baseline['complete_wall_s']-live['complete_wall_s']
        pct=100*gain/baseline['complete_wall_s']
        peak=live['D5_peak_RSS_bytes']-baseline['D5_peak_RSS_bytes']
        cpu_pct=100*(live['D5_cpu_s']/baseline['D5_cpu_s']-1)
        d5_pct=100*(1-live['D5_wall_s']/baseline['D5_wall_s'])
        ratio=live['D5_peak_RSS_bytes']/baseline['D5_peak_RSS_bytes']
        low_wall=low['complete_wall_s']-baseline['complete_wall_s']
        low_RSS=low['D5_peak_RSS_bytes']-baseline['D5_peak_RSS_bytes']
        groups[order]={'baseline':baseline,'live':live,'low':low,'complete_gain_s':gain,'complete_gain_pct':pct,
                       'D5_gain_pct':d5_pct,'D5_cpu_increase_pct':cpu_pct,'D5_peak_RSS_gain_mib':peak/MIB,
                       'D5_peak_RSS_ratio':ratio,'low_wall_overhead_s':low_wall,'low_D5_peak_RSS_overhead_mib':low_RSS/MIB,
                       'parallel_gate_pass':gain>=2 and pct>=15 and d5_pct>=20 and cpu_pct<=25 and peak<=384*MIB and ratio<=1.6,
                       'serial_gate_pass':low_wall<=max(1,baseline['complete_wall_s']*.1) and low_RSS<=128*MIB}
    paths={}
    for name,parallel,injection,count in (('live-audit',True,False,1),('low-ab',False,True,1),('low-ba',False,True,1),
                                          ('unknown',False,True,1),('candidate-default',False,False,1),('failure-retry',True,False,2)):
        current=receipt(name)
        require_same_evidence(originals,current)
        paths[name]=examine_trace(current,parallel,injection,requests=count)
    failed=receipt('failure-retry')
    fault,=[r for r in failed['trace'] if r['kind']=='injected_failure']
    later,=[r for r in failed['trace'] if r['kind']=='work_ready' and r['pid']==fault['pid']]
    assert later['at_ns']<fault['at_ns'] and later['window']==1
    assert not failed['fault_processes_alive']
    assert all(not rows for rows in failed['after_fault'].values())
    assert failed['steps']['injected']['error']
    assert failed['steps']['lookup_after_fault']['semantics']['computed_scope']['measurements']['dimensions']['D5']['status']=='uncomputed'
    gate=all(pair['parallel_gate_pass'] and pair['serial_gate_pass'] for pair in groups.values())
    output={'classification':'VERIFIED_IMPROVEMENT' if gate else 'VERIFIED_TRADEOFF','pairs':groups,'paths':paths,
            'verified_nonempty_by_window':originals['catalogue_count_by_window'],'verified_source_PTS':len(CLOCK),
            'verified_originals':originals['verified_originals'],'ordered_cache_and_evidence_parity':True,
            'failure':{'later_worker_result_before_first_exception':True,'later_result_published':False,
                       'all_demand_workers_released':True,'status_after_failure':'uncomputed','retry_raster_redecodes':0,
                       'error_timing':failed['steps']['injected']['timing'],'retry_timing':failed['steps']['query']['timing']},
            'real_tighter_cgroup_test':False}
    print(json.dumps(output,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
