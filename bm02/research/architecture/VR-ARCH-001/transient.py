"""Independent direct return to each arm's own transient page and flanking frames."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from history import G

work, out = map(Path,sys.argv[1:3])
sys.path[:0] = [str(work/'inputs/bm01/research/isi-02/tools'), str(G/'VR-ENG-001')]
import telemetry
from source_check import check_native_pixels

prior = telemetry.prior
source = work/'M02.mp4'
clock = [int(f['pts']) for f in json.loads(subprocess.check_output([
    'ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=pts',
    '-of','json',source]))['frames']]
results = {}
for arm, folder in [('cp','ew-baseline'),('arch','ew-arch')]:
    case = prior.load(out/f'M02-{arm}.json')
    assert prior.sha(source.read_bytes()) == case['source_sha256']
    page, = [r['page_pts'] for r in case['calls'] if r['event']=='filter']
    assert page
    chosen = sorted({j for p in page for j in range(clock.index(p)-1,clock.index(p)+2)
                     if 0<=j<len(clock)})
    requested = [clock[j] for j in chosen]
    config = dict(evidenweftPath=str(work/folder),prediloomPath=str(work/'pl'),
                  isi02FeatureStorage='zlib',isi02LazyTriggerRasters=True,unobservedAxis=True)
    rows = []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with prior.product(work/'visureach/video_observer_offline060/mcp_stdio.js',
                           work/'.venv/bin/python',root,[work],config) as (mcp,_):
            calls = [('video_open',{'path':str(source)}),
                     ('observation_goal',{'goal':'Examine candidate changes and adjacent source observations.'})]
            calls += [('delivery_request',dict(pts=requested[k:k+8],reason='Inspect context of measured transitions.'))
                      for k in range(0,len(requested),8)]
            for tool, args in calls:
                err, text, images, timing = telemetry.run_call(mcp,tool,args)
                assert not err, text[:200]
                pts = [int(p) for p,_ in prior.FRAME_LINE.findall(text)]
                assert pts == args.get('pts',[]) and len(pts) == len(images)
                rows.append(dict(tool=tool,images=images,pts=pts,**timing))
        cache = root/'cache'
        rgb = check_native_pixels(cache,source)
        assert [v['ordinal'] for v in rgb]==chosen and all(v['equal'] for v in rgb)
        assert not list(cache.rglob('complete.json'))
        results[arm] = dict(source_sha256=case['source_sha256'], nominated=page, requested=requested,
                            native={p.stem:prior.sha(p.read_bytes()) for p in cache.rglob('native/frame_*.png')},
                            rgb=rgb, calls=rows, cache=telemetry.cache(root))
prior.dump(out/'transient.json',results)
