"""Run the complete frozen Linux static MCP engineering route and verify original frames."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'VR-ENG-001'))
from source_check import check_native_pixels

spec=spec_from_file_location('vr007_nonempty',HERE.parent/'VR-ENG-007/nonempty.py')
helper=module_from_spec(spec)
spec.loader.exec_module(helper)


def receipt_cache(cache):
    records={'foreground':{},'motion':{},'D5_nominations':{},'D5_complete':[],
             'pending':sorted(p.name for p in cache.rglob('pending-*') if p.is_dir())}
    for name,pattern in (('foreground','*-foreground.zlib'),('motion','*-motion.zlib'),('D5_nominations','*-D5.json')):
        for path in cache.rglob(pattern):
            data=path.read_bytes()
            if name != 'D5_nominations':
                assert data[:32]==sha256(data[32:]).digest()
                json.loads(zlib.decompress(data[32:]))
            else:
                assert isinstance(json.loads(data),list)
            key=path.name.split('-',1)[0]
            assert key not in records[name]
            records[name][key]={'bytes':len(data),'sha256':sha256(data).hexdigest()}
    for path in cache.rglob('complete.json'):
        doc=json.loads(path.read_bytes())
        coverage=doc.get('catalogue',{}).get('coverage',{})
        if coverage.get('capabilities')==['D5']:
            records['D5_complete'].append(coverage)
    return records


def main():
    p=ArgumentParser(description=__doc__)
    for name in ('work','evidenweft','media','out'):
        p.add_argument('--'+name,required=True,type=lambda value:Path(value).resolve())
    p.add_argument('--workers',type=int,choices=(1,2),required=True)
    p.add_argument('--mode',choices=('plain','audit','low','unknown','fault'),default='plain')
    args=p.parse_args()
    sys.path.insert(0,str(args.work/'inputs/bm01/research/isi-02/tools'))
    import telemetry
    prior=telemetry.prior
    config={'evidenweftPath':str(args.evidenweft),'prediloomPath':str(args.work/'pl'),
            'isi02FeatureStorage':'zlib','isi02LazyTriggerRasters':True,'unobservedAxis':True}
    query={'goal':'Locate measured conflicts and preserve unknowns.', 'dimensions':['D5'],'page_size':24}
    os.environ['EVIDENWEFT_D5_WINDOW_WORKERS']=str(args.workers)
    evidence={}
    product_codes={tag:subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()
                   for tag,path in [('visureach',args.work/'visureach'),('evidenweft',args.evidenweft),('prediloom',args.work/'pl')]}
    result={'mode':args.mode,'workers_env':args.workers,'source_sha256':sha256(args.media.read_bytes()).hexdigest(),
            'products':product_codes,'steps':{}}
    ffprobe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                                               '-show_entries','frame=pts:stream=time_base','-of','json',str(args.media)]))
    clock=[int(frame['pts']) for frame in ffprobe['frames']]
    clock_base=ffprobe['streams'][0]['time_base']
    with TemporaryDirectory(prefix='vr014-') as temp:
        root=Path(temp)
        cache=root/'cache'
        if args.mode!='plain':
            os.environ.update(PYTHONPATH=str(HERE/'probe'),VR014_MODE=args.mode,
                              VR014_LOG=str(root/'control.jsonl'),VR014_FAULT_MARKER=str(root/'fault-once'))
        before=perf_counter()
        with prior.product(args.work/'visureach/video_observer_offline060/mcp_stdio.js',args.work/'.venv/bin/python',
                           root,[args.media.parent],config) as (mcp,_):
            result['MCP_initialize_wall_s']=perf_counter()-before
            begin=perf_counter()

            def invoke(label,name,params,expected_error=False):
                error,text,imgs,timing=telemetry.run_call(mcp,name,params)
                assert error==expected_error,(label,text[:1000])
                refs=[(int(pts),ref) for pts,ref in prior.FRAME_LINE.findall(text)]
                for pts,ref in refs:
                    evidence[ref]=pts
                value=prior.decoded(text)
                row={'images_sha256':imgs,'pts':[pts for pts,_ in refs], 'timing':timing,'error':error}
                if name=='observation_query' and not error:
                    assert value['query_understanding']['mapped_dimensions']==['D5']
                    row['semantics']=helper.normalize(value,root,args.media,evidence)
                if expected_error:
                    assert 'VR-ENG-014 induced first-window failure' in text
                    row['failure_message']='VR-ENG-014 induced first-window failure'
                result['steps'][label]=row
                return value

            invoke('open','video_open',{'path':str(args.media)})
            invoke('goal','observation_goal',{'goal':'Inspect evidence for visible conflicts and comparable frames. Preserve unknowns.'})
            initial=invoke('lookup_before','observation_query',query|{'lookup_only':True})
            assert initial['computed_scope']['measurements']['dimensions']['D5']['status']=='uncomputed'
            if args.mode=='fault':
                invoke('injected','observation_query',query,True)
                result['after_fault']=receipt_cache(cache)
                assert not result['after_fault']['D5_nominations'] and not result['after_fault']['foreground']
                assert not result['after_fault']['D5_complete'] and not result['after_fault']['pending']
                at_fault=[json.loads(line) for line in (root/'control.jsonl').read_text().splitlines()]
                result['fault_processes_alive']=[pid for pid in {row['pid'] for row in at_fault} if Path(f'/proc/{pid}').exists()]
                assert not result['fault_processes_alive']
                probe=invoke('lookup_after_fault','observation_query',query|{'lookup_only':True})
                assert probe['computed_scope']['measurements']['dimensions']['D5']['status']=='uncomputed'
            data=invoke('query','observation_query',query)
            assert data['computed_scope']['measurements']['dimensions']['D5']['status']=='computed'
            files=list(cache.glob('**/requests/*/catalog.json'))
            assert len(files)==1
            full=helper.normalize(prior.load(files[0]),root,args.media,evidence)
            result['catalogue_digest']=telemetry.digest(full)
            result['catalogue_count_by_window']={str(index):sum(frame['pts']//30000==index for frame in full['frames']) for index in (0,1)}
            result['catalogue_ordered_pts']=[frame['pts'] for frame in full['frames']]
            result['catalogue_roles']=[(frame['pts'],[(n['role'],n.get('alternative_explanations')) for n in frame['nominations']]) for frame in full['frames']]
            early=[item['pts'] for item in data['candidates']['items']]
            late=invoke('latest','observation_query',query|{'order':'latest'})
            latest=[item['pts'] for item in late['candidates']['items']]
            assert early==sorted(early) and latest==sorted(latest,reverse=True)
            chosen=[]
            for index in (0,1):
                window=sorted(pts for pts in result['catalogue_ordered_pts'] if pts//30000==index)
                if window:
                    chosen.extend(dict.fromkeys((window[0],window[-1])))
            if chosen:
                invoke('originals','delivery_request',{'pts':chosen,'reason':'Inspect earliest and latest nominated originals in each measured window.'})
                assert result['steps']['originals']['pts']==chosen
                invoke('query_after_delivery','observation_query',query)
            result['chronological_before_offline_verification_s']=perf_counter()-begin
        result['cache_end']=receipt_cache(cache)
        if args.mode!='plain':
            path=root/'control.jsonl'
            result['trace']=[json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
        if evidence:
            source_rgb={r['ordinal']:r for r in check_native_pixels(cache,args.media)}
            assert all(record['equal'] for record in source_rgb.values())
            ledger_file,=(cache/'sessions').glob('*.jsonl')
            ledger=[json.loads(line) for line in ledger_file.read_text().splitlines() if line.strip()]
            delivery,=(row for row in ledger if row['event']=='delivery_request' and row.get('frames'))
            identities=[]
            for item,image_hash in zip(delivery['frames'],result['steps']['originals']['images_sha256'],strict=True):
                i=item['source_frame']
                native,=cache.glob(f'**/native/frame_{i}.png')
                assert item['pts']==clock[i] and item['time_base']==clock_base
                assert sha256(native.read_bytes()).hexdigest()==item['png_sha256']
                assert image_hash==item['attachment_sha256']
                identities.append({k:item[k] for k in ('pts','time_base','source_frame','png_sha256','attachment_sha256')}|{'independent_rgb_sha256':source_rgb[i]['source_rgb']})
            result['verified_originals']=identities
    args.out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(args.mode,args.workers,result['catalogue_count_by_window'],result['steps']['query']['timing']['wall_s'],flush=True)


if __name__=='__main__':
    main()
