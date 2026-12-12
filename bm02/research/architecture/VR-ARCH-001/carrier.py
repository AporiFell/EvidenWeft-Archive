"""Diagnostic only. Project exact native D1/D3 dependencies on an already chosen carrier."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import resource
import sys
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

work, out = map(Path,sys.argv[1:3])
sys.path.insert(0,str(work/'ew-baseline'))
from evidenweft_runtime import resampling as native
from evidenweft_runtime.clock import probe_source

def digest(data):
    return sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def intervals(clock, required, halo):
    # Window-local sample indices. Never bridge window seams or omit interior frames.
    spans = []
    for row in clock:
        if row['pts'] not in required:
            continue
        win = int(row['seconds']//30)
        i = row['frame']
        lo, hi = max(0,i-halo), min(len(clock)-1,i+halo)
        while int(clock[lo]['seconds']//30) != win:
            lo += 1
        while int(clock[hi]['seconds']//30) != win:
            hi -= 1
        if spans and spans[-1][0] == win and spans[-1][2]+1 >= lo:
            spans[-1][2] = max(spans[-1][2],hi)
        else:
            spans.append([win,lo,hi])
    return spans


def run():
    gold = json.loads((out/'M03-cp.json').read_bytes())
    source = work/'bm01_occluded_swap.mp4'
    stream, clock = probe_source(source)
    assert stream['sha256'] == gold['source_sha256']
    calls = {r['event']:r for r in gold['calls']}
    measured = calls['form_measure']['weights']['D5']
    required = set(calls['cold']['page_pts'])
    assert len(required)==calls['cold']['total']==measured['D1']['n']
    bounds = measured['D1']['scope']['pts_bounds']
    dims = sorted({d for key in measured for d in key.split('_') if d.startswith('D')})
    assert dims == ['D1','D3']
    runtime = work/'visureach/video_observer_offline060'
    engine = native._engine(runtime)
    halo = 8+engine.RULES['local']['neighbor_offset']
    spans = intervals(clock,required,halo)
    pts, schedules = {}, []
    start, cpu = perf_counter(), process_time()
    for _,lo,hi in spans:
        snapshot, _, sch = native._measure(source,stream,clock[lo:hi+1],engine,float('inf'),(),
                                           sparse=True,dimensions=dims)
        pts.update({p:v for p,v in snapshot.items() if p in required})
        schedules.extend(sch)
    sparse = dict(wall_s=perf_counter()-start, python_cpu_s=process_time()-cpu, schedules=schedules,
                  peak_process_hwm_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    # Supplying empty placeholders outside the carrier keeps the original clock for bounds.
    planned = dict(stream=stream,points={r['pts']:pts.get(r['pts'],{}) for r in clock})
    with TemporaryDirectory() as cache:
        start, cpu = perf_counter(), process_time()
        inventory, _ = native.demand_inventory(source,(stream,clock),runtime_root=runtime,cache_dir=cache,
                                               dimensions=dims,bounds_pts=bounds)
        full = dict(wall_s=perf_counter()-start, python_cpu_s=process_time()-cpu, schedules=inventory['schedules'],
                    peak_process_hwm_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        for name, record in gold['inventory'].items():
            assert digest(json.loads(gzip.decompress((Path(cache)/'native'/name).read_bytes()))) == record['digest']
    # Keep the differing scope IDs. Never label a sparse computation as a complete window.
    def project(data):
        return {p:{k:v for k,v in data['points'][p].items() if k!='scope'} for p in sorted(required)}

    def details(data):
        return native.attribute_cells(data,{'D5':required},list(measured),
                                      bounds_pts=bounds,include_evidence=True)['D5']

    def without_context(data):
        return {k:[dict(part,scope={x:y for x,y in part['scope'].items() if x!='original_context_ids'})
                   for part in parts] for k,parts in data.items()}

    a, b = details(inventory), details(planned)
    assert {k:v[0] for k,v in a.items()} == measured
    result = dict(source_sha256=stream['sha256'], carrier_pts=sorted(required), halo=halo,
                  intervals=spans, full=full, projected=sparse, native_snapshot_matches_product=True,
                  projected_cells_sha256=digest(project(planned)), full_cells_sha256=digest(project(inventory)),
                  equal_except_context=project(planned)==project(inventory) and without_context(a)==without_context(b),
                  exact_identity_equal=a==b, full_evidence_digest=digest(without_context(a)),
                  projected_evidence_digest=digest(without_context(b)))
    (out/'carrier.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['equal_except_context'],result['exact_identity_equal'])


if __name__ == '__main__':
    run()
