"""Audit admission and ordered execution; inject observations only in test controls."""
import json
import os
from pathlib import Path
import sys
import threading
from time import monotonic_ns


def configure(request_path):
    request=json.loads(Path(request_path).read_bytes())
    if request.get('dimensions') != ['D5']:
        return
    mode=os.environ['VR014_MODE']
    log=Path(os.environ['VR014_LOG'])
    marker=Path(os.environ['VR014_FAULT_MARKER'])
    lock=threading.Lock()
    later_ready=threading.Event()

    def record(kind,**fields):
        row={'kind':kind,'thread':threading.current_thread().name,'pid':os.getpid(),
             'at_ns':monotonic_ns(),**fields}
        with lock,log.open('a',encoding='utf-8') as handle:
            handle.write(json.dumps(row,separators=(',',':'))+'\n')

    def bootstrap(frame,event,_value):
        code=frame.f_code
        if event!='call' or code.co_name!='index_demand_source' or not code.co_filename.endswith('/evidenweft_runtime/indexing.py'):
            return None
        sys.settrace(None)
        env=frame.f_globals
        observation=env['cgroup_memory_headroom']
        budget=env['d5_parallel_budget']
        ordered=env['_ordered_window_results']
        pool=env['ThreadPoolExecutor']
        demand=sys.modules['evidenweft_runtime.demand']
        write=demand.write_bytes_atomic

        def observed_headroom():
            actual=observation()
            value={'low':384*(1<<20),'unknown':None}.get(mode,actual)
            cgroup=Path('/sys/fs/cgroup')
            counters={name:(cgroup/name).read_text().strip() for name in ('memory.current','memory.max','memory.high')}
            record('observe_headroom',actual_bytes=actual,policy_input_bytes=value,injected=mode in ('low','unknown'),cgroup=counters)
            return value

        def observed_budget(groups,size,dual_formats):
            value=budget(groups,size,dual_formats)
            record('estimate_budget',required_bytes=value,pixels_per_window=[len(rows)*size[0]*size[1] for rows in groups.values()])
            return value

        def observed_pool(*args,**kwargs):
            record('pool_create',max_workers=kwargs.get('max_workers'))
            return pool(*args,**kwargs)

        def ordered_observed(plans,analyze,parallel):
            record('admission_decision',parallel=parallel)

            def observe_plans():
                while True:
                    record('prepare_plan')
                    try:
                        plan=next(plans)
                    except StopIteration:
                        return
                    record('plan_ready',window=plan.window)
                    yield plan

            def observe_analyze(plan):
                record('work_start',window=plan.window)
                if mode=='fault' and plan.window==0 and not marker.exists():
                    marker.touch(exist_ok=False)
                    record('holding_first_failure',window=0)
                    assert later_ready.wait(timeout=40),'Second window did not compute under the live admission gate'
                    record('injected_failure',window=0)
                    raise RuntimeError('VR-ENG-014 induced first-window failure')
                value=analyze(plan)
                record('work_ready',window=plan.window)
                if plan.window==1:
                    later_ready.set()
                return value

            yield from ordered(observe_plans(),observe_analyze,parallel)

        def audited_write(path,payload):
            write(path,payload)
            name=Path(path).name
            if name.endswith(('-foreground.zlib','-D5.json')) or name=='complete.json':
                record('published',name=name)

        env.update(cgroup_memory_headroom=observed_headroom,d5_parallel_budget=observed_budget,
                   _ordered_window_results=ordered_observed,ThreadPoolExecutor=observed_pool)
        demand.write_bytes_atomic=audited_write
        features=sys.modules.get('evidenweft_runtime.window_features')
        if features is not None:
            features.write_bytes_atomic=audited_write
        return None

    sys.settrace(bootstrap)


if os.environ.get('VR014_LOG') and sys.argv[0].endswith('ic01_bridge.py') and sys.argv[1:2]==['demand_compute']:
    configure(sys.argv[2])
