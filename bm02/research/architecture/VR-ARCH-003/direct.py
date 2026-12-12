"""Independent control for physical decode in direct MCP delivery without a catalogue."""
from pathlib import Path
import json
import os
import re
import sys
from tempfile import TemporaryDirectory

work = Path.cwd()
sys.path.insert(0,str(work/'inputs/bm01/research/isi-02/tools'))
import telemetry as t

inputs = dict(M02=('M02.mp4',14000),M03=('bm01_occluded_swap.mp4',9160),M05=('pan.mp4',8000),
              M08=('M08.mp4',30000),VFR=('VFR.mp4',830))
inputs.update(Short=('Short.mp4',60000),Long=('Long.mp4',60000))
out = {}
config = dict(evidenweftPath=str(work/'ew-decode'),prediloomPath=str(work/'pl'),
              isi02FeatureStorage='zlib',isi02LazyTriggerRasters=True,unobservedAxis=True)
for name,(file,pts) in inputs.items():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        log = root/'ffmpeg.log'
        os.environ['FFREPORT'] = f'file={log}:level=40'
        with t.prior.product(work/'visureach/video_observer_offline060/mcp_stdio.js',
                             work/'.venv/bin/python',root,[work],config) as (mcp,_):
            assert not mcp.call('video_open',dict(path=str(work/file)))[0]
            assert not mcp.call('observation_goal',dict(goal='Review original evidence.'))[0]
            log.unlink(missing_ok=True)
            error,text,images,timing = t.run_call(mcp,'delivery_request',dict(pts=[pts],reason='Inspect original.'))
            stats = log.read_text(errors='replace')
            frames, = re.findall(r'(\d+) frames decoded;',stats)
            assert not error and len(images)==1
            gold = json.loads((Path(sys.argv[1])/(name+'-E-1.json')).read_bytes())
            assert next(r['images'] for r in gold['calls'] if r['event']=='deliver') == images
            out[name]=dict(pts=pts,last_ffmpeg_frames=int(frames),images=images,**timing)
print(json.dumps(out, indent=2))
