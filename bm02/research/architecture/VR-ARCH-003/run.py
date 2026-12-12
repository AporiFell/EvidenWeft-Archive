"""Run in prepared work dir. Each argument is TRACE-ARM[-replicate]."""
from pathlib import Path
import sys, os, re, json, gzip
from collections import Counter
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
old = here.parent/'VR-ARCH-001'
work = Path.cwd()
sys.path.insert(0,str(old))
from history import G,module
from spans import SPANS, dimensions
sys.path[:0] = [str(work/'inputs/bm01/research/isi-02/tools'), str(G/'VR-ENG-001')]
import telemetry as t
from source_check import check_native_pixels
prior = t.prior
frozen = module('006','replay')
source_files = dict(M02='M02.mp4',M03='bm01_occluded_swap.mp4',M05='pan.mp4',M08='M08.mp4',VFR='VFR.mp4')
source_files.update(Short='Short.mp4',Long='Long.mp4')
arms = dict(A='arch',B='next',C='decode',D='decode',E='decode',G='decode',F='decode',U='decode')
targets = dict(M02=14000,M03=9160,M05=8000,M08=30000,VFR=830)
targets.update(Short=60000,Long=60000)
query = 'observation_query'
visual = ['D1','D3','D5']


def plan(name):
    if name in ('Short','Long','recover','bad','bare'):
        return [(59920,60080,['D1','D3']),(67200,67200,['D5']),
                (60000,60000,['D5']),(59600,60400,visual),(2100,2100,['D1'])]
    if name=='far':
        return [(34000,50560,visual),(32000,53000,visual)]
    if name=='islands':
        return [(35600,43000,visual),(34000,44500,visual),(35000,44100,['D5'])]
    if name in SPANS:
        d = dimensions(name)
        seq = [(a,b,d) for a,b in SPANS[name]]
        lo,hi,_ = seq[0]
        return seq + [(lo,hi,['D3']),(max(0,lo-400),hi+320,['D1']),
                      (lo,hi,['D5'])]
    if name=='VFR':
        return [(830,830,['D1']), (480,1560,visual), (5040,5360,visual),
                (4000,4880,['D5']), (800,1360,['D3']), (3640,5200,visual)]
    if name=='bridge':
        return [(800,1600,['D5']),(4000,5200,['D2','D4']),(0,6360,['D4'])]
    if name=='dense':
        return [(i*800,i*800+799,visual) for i in [2,1,4,0,7,3,6,5]]+[(0,6360,visual)]
    if name=='wide':
        return [(0,6360,['D1']),(800,1760,['D1']), (440,1800,visual),
                (0,6360,visual), (4800,5800,['D2','D4'])]
    if name=='fault':
        return [(760,1600,visual),(800,1560,visual),(1040,1280,visual)]
    raise KeyError(name)


def probes(folder):
    events = []
    for path in sorted(folder.glob("*.json")):
        events.append(prior.load(path))
        path.unlink()
    decoded, physical = [], []
    for p in sorted(folder.glob("*.log")):
        data = p.read_text(errors='replace')
        n = re.findall(r'(\d+) frames decoded;',data)
        assert n, data[-500:]
        decoded.extend(map(int,n))
        pts = [int(x) for x in re.findall(r'decoder -> pts:(-?\d+) ',data)]
        physical.append(dict(pts=pts,frames=int(n[0]),seek=' -ss ' in data,
                             input_bytes=sum(map(int,re.findall(r'Statistics: (\d+) bytes read',data)))))
        p.unlink()
    assert sum(e["counters"].get("ffmpeg",0) for e in events)==len(decoded)
    return dict(workers=events,decoder_frames=decoded,physical=physical)


def footprint(cache):
    sizes = Counter()
    files = Counter()
    for path in cache.rglob('*'):
        if path.is_file():
            bucket = next((k for k in ['partial-v1','rasters','features','nominations','requests','native']
                           if k in path.parts),'other')
            sizes[bucket] += path.stat().st_size
            files[bucket] += 1
    return dict(bytes=sizes,files=files)


def run(tag, root):
    name,arm,*_ = tag.split('-')
    media = name if name in source_files else 'VFR'
    if name in ('islands','recover','bad','bare','far'):
        media='Short'
    source = work/source_files[media]
    sha = prior.sha(source.read_bytes())
    if media in SPANS:
        assert sha == prior.load(old/f'results/{media}-cp.json')['source_sha256']
    probe = root/'probe'
    probe.mkdir()
    os.environ.update(EW_DECODE_PLAN=arm, EW_RGB_INDEX=str(work/'witness'/sha),VR2_PROBE=str(probe), PYTHONPATH=str(here/'hooks'),
                      EVIDENWEFT_PARTIAL_REUSE='0' if arm=='P' else '1')
    if name=='bare':
        os.environ['EW_RGB_INDEX']=str(root/'absent')
    os.environ['VR3_TEST_CASE']=name
    cache = root/'cache'
    config = dict(evidenweftPath=str(work/('ew-'+arms[arm])), prediloomPath=str(work/'pl'),
                  isi02FeatureStorage='zlib',isi02LazyTriggerRasters=True,unobservedAxis=True)
    result = dict(tag=tag,sha256=sha,calls=[])
    evidence, seen = {},set()
    docs = []
    with prior.product(work/'visureach/video_observer_offline060/mcp_stdio.js',
                       work/'.venv/bin/python',root,[work],config) as (mcp,names):
        def invoke(event,tool,args,failed=False):
            error,text,images,timing = t.run_call(mcp,tool,args)
            print(tag,event,timing['wall_s'],flush=True)
            assert error==failed,(event,text[:700])
            refs = prior.FRAME_LINE.findall(text)
            evidence.update({ref:int(pts) for pts,ref in refs})
            row = dict(event=event,tool=tool,failed=error,**timing,**probes(probe),
                       images=images,pts=[int(p) for p,_ in refs],cache=footprint(cache))
            assert len(images)==len(refs)
            if tool==query and not error:
                raw = re.sub(r'\bev-[a-f0-9]+\b',lambda m:'original@'+str(evidence[m[0]]),text)
                value = t.normalized(json.loads(raw),root,source,{},engineering=True)
                cs = value['computed_scope']
                cov = cs.get('demand_coverage',{}).get('catalogue',{})
                row.update(hit=prior.decoded(text)['computed_scope']['demand_cache_hit'],
                           support={k:cov.pop(k) for k in ['support_address_count','support_bounds_pts','partial_support'] if k in cov},
                           query_digest=t.digest(value),unknown=value['uncomputed_scope'],
                           page=[r['pts'] for r in value['candidates']['items']], total=value['candidates']['total_matching'])
                docs.append(value)
            new = set(cache.glob('**/requests/*/complete.json'))-seen
            assert len(new)<=1
            for path in new:
                seen.add(path)
                folder = path.parent
                data = prior.load(path)['catalogue']
                cov = data['coverage']
                doc = frozen.sanitize(prior.load(folder/'catalog.json'),root,source)
                row.update(catalog=t.digest(doc),stage=data['stage_counts'],coverage=cov)
                docs.append(doc)
                if (folder/'decode-plan.json').exists():
                    row['plan']=prior.load(folder/'decode-plan.json')
                if (folder/'partial-support.json').exists():
                    row['receipt']=prior.load(folder/'partial-support.json')
                if (folder/'window-features.json').exists():
                    row['features']=prior.load(folder/'window-features.json')
            if error or args.get('lookup_only'):
                assert not new
            result['calls'].append(row)
            return row

        invoke('open','video_open',{'path':str(source)})
        invoke('goal','observation_goal',{'goal':'Inspect visual changes, gaps and alternatives.'})
        def req(a,b,d):
            return dict(goal='Compare visible changes and alternative explanations.',bounds_pts=[a,b],dimensions=d,page_size=24)
        seq = [req(*e) for e in plan(name)]
        invoke('lookup',query,seq[0]|dict(lookup_only=True))
        if name=='fault' and arm in ('D','E'):
            for mode in ['fail','cancel']:
                (probe/'inject').write_text(mode)
                invoke(mode,query,seq[0],True)
                assert not (probe/'inject').exists() and not list(cache.glob('**/requests/pending-*'))
                invoke(mode+'_lookup',query,seq[0]|dict(lookup_only=True))
        for i,spec in enumerate(seq):
            if name=='fault' and arm in ('D','E') and i==1:
                p, = cache.glob('**/partial-v1/*.bin')
                p.write_bytes(p.read_bytes()[:45])
            invoke(str(i),query,spec)
        invoke('repeat',query,seq[0]|dict(order='latest'))
        if name=='VFR':
            invoke('filter',query,seq[1]|dict(roi=[50,60,470,240],ranking_scope='global_filtered'))
            invoke('local',query,seq[1]|dict(dimensions=['D1'],roi=[50,60,470,240]))
        pts = targets[media]
        assert invoke('deliver','delivery_request',dict(pts=[pts],reason='Inspect original.'))['pts']==[pts]
        invoke('post',query,seq[0])
        invoke('empty',query,req(1,2,visual))
        invoke('invalid','delivery_request',dict(pts=[1],reason='Test off-clock address.'),True)
    result['rgb']=check_native_pixels(cache,source)
    assert result['rgb'] and all(r['equal'] for r in result['rgb'])
    result['png']={p.stem:prior.sha(p.read_bytes()) for p in cache.rglob('native/frame_*.png')}
    assert any(r['workers'] for r in result['calls']) != tag.endswith('-plain')
    (work/'results'/f'{tag}.json.gz').write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
    (work/f'{tag}-audit.gz').write_bytes(gzip.compress(json.dumps(docs).encode(),mtime=0))


for tag in sys.argv[1:]:
    with TemporaryDirectory() as root:
        run(tag,Path(root))
