"""Exercise ordered publication, incomplete D5 visibility and recovery via real MCP."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zlib

HERE = Path(__file__).resolve().parent
previous=HERE.parent/'VR-ENG-006'
sys.path.insert(0,str(previous))
spec=spec_from_file_location('vr006_replay',previous/'replay.py')
frozen=module_from_spec(spec)
spec.loader.exec_module(frozen)


def snapshot(cache):
    output = {'foreground':{},'motion':{},'D5_nominations':{},'D5_complete':[],
              'request_pending':sorted(path.name for path in cache.rglob('pending-*') if path.is_dir())}
    for key, pattern in (('foreground','*-foreground.zlib'),('motion','*-motion.zlib'),('D5_nominations','*-D5.json')):
        for path in cache.rglob(pattern):
            data = path.read_bytes()
            if key == 'D5_nominations':
                parsed = json.loads(data)
            else:
                assert data[:32] == sha256(data[32:]).digest()
                parsed = json.loads(zlib.decompress(data[32:]))
            window = path.name.split('-',1)[0]
            assert window not in output[key]
            output[key][window] = {'bytes':len(data),'sha256':sha256(data).hexdigest(),
                                   'canonical_sha256':sha256(json.dumps(parsed,sort_keys=True,separators=(',', ':')).encode()).hexdigest()}
    for path in cache.rglob('complete.json'):
        doc = json.loads(path.read_bytes())
        if doc.get('catalogue',{}).get('coverage',{}).get('capabilities') == ['D5']:
            output['D5_complete'].append({
                'support':doc['catalogue']['coverage']['support_pts'],
                'output':doc['catalogue']['coverage']['output_pts'],
                'full_catalogue_frames':len(json.loads((path.parent/'catalog.json').read_bytes())['frames']),
            })
    return output


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('work',type=lambda s:Path(s).resolve())
    parser.add_argument('output',type=Path)
    parser.add_argument('--fault',action='store_true')
    parser.add_argument('--hold-for-later',action='store_true')
    options=parser.parse_args()
    assert not options.hold_for_later or options.fault
    sys.path.insert(0,str(options.work/'inputs/bm01/research/isi-02/tools'))
    import telemetry
    prior=telemetry.prior
    source=options.work/'M08.mp4'
    assert sha256(source.read_bytes()).hexdigest()==frozen.MEDIA
    trace=next(row for row in prior.load(options.work/'receipts-t08.json')['runs'] if row['run_id']=='T08_long_localization__C__R3')
    prefix=list(frozen.scoped_calls(trace,'history'))
    first_d5=next(c for c in prefix if c[0]==37)
    config={'isi02FeatureStorage':'zlib','isi02LazyTriggerRasters':True,'unobservedAxis':True,
            'evidenweftPath':str(options.work/'ew-baseline'),'prediloomPath':str(options.work/'pl')}
    output={'fault':options.fault,'hold_for_later':options.hold_for_later,'workers_env':os.environ['EVIDENWEFT_D5_WINDOW_WORKERS'],'steps':[]}
    with TemporaryDirectory(prefix='vr013-scope-') as tmp:
        root=Path(tmp)
        log=root/'window-log.jsonl'
        cache=root/'cache'
        os.environ.update(PYTHONPATH=str(HERE/'probe'),VR013_WINDOW_LOG=str(log))
        if options.fault:
            os.environ['VR013_FAIL_MARKER']=str(root/'one-failure')
        if options.hold_for_later:
            os.environ['VR013_HOLD_FAILURE_FOR_LATER']='1'
        with prior.product(options.work/'visureach/video_observer_offline060/mcp_stdio.js',
                           options.work/'.venv/bin/python',root,[source.parent],config) as (mcp,_):
            handles={}

            def execute(label,tool,args,expected_error=False):
                error,text,images,timing=telemetry.run_call(mcp,tool,args)
                assert error==expected_error,(label,text[:640])
                stable=telemetry.normalized(text,root,source,handles)
                output['steps'].append({'label':label,'tool':tool,'error':error,
                                        'normalized_text_sha256':telemetry.digest(stable),'image_sha256':images,**timing})
                if expected_error:
                    assert 'VR-ENG-013 injected foreground failure at PTS 60000' in text
                    marker=text.index('VR-ENG-013 injected foreground failure at PTS 60000')
                    output['steps'][-1]['failure_message']=text[marker:marker+len('VR-ENG-013 injected foreground failure at PTS 60000')]
                return text

            for idx,name,args in prefix[:prefix.index(first_d5)]:
                execute(idx,name,{'path':str(source)} if idx==14 else args)
            _,tool,query=first_d5
            if options.fault:
                scoped=query | {'start':0,'end':119.9}
                execute('injected',tool,scoped,True)
                output['after_failure']=snapshot(cache)
                assert set(output['after_failure']['foreground'])==set(output['after_failure']['D5_nominations'])=={'0','1'}
                assert not output['after_failure']['D5_complete'] and not output['after_failure']['request_pending']
                still_present=[r for r in ({row['pid'] for row in map(json.loads,log.read_text().splitlines())}) if Path(f'/proc/{r}').exists()]
                output['demand_workers_alive_after_failure']=still_present
                assert not still_present
                lookup=json.loads(execute('lookup_only','observation_query',{
                    'goal':'Inspect measured conflict coverage and preserve unknown intervals.',
                    'dimensions':['D5'],'bounds_pts':[0,119900],'lookup_only':True,'page_size':8,
                }))
                status=lookup['computed_scope']['measurements']['dimensions']['D5']['status']
                output['lookup_status_after_failure']=status
                assert status=='uncomputed'
                execute('retry',tool,scoped)
                output['after_retry']=snapshot(cache)
                assert set(output['after_retry']['foreground'])==set(output['after_retry']['D5_nominations'])=={'0','1','2','3'}
                assert len(output['after_retry']['D5_complete'])==1
                assert output['after_retry']['D5_complete'][0]['output']==list(range(0,120000,100))
                assert all(output['after_failure']['foreground'][key]==output['after_retry']['foreground'][key] for key in ('0','1'))
            else:
                execute(37,tool,query)
                output['complete']=snapshot(cache)
                assert len(output['complete']['foreground'])==8 and len(output['complete']['D5_complete'])==1
        output['trace']=[json.loads(line) for line in log.read_text().splitlines()]
    prior.dump(options.output,output)


if __name__=='__main__':
    main()
