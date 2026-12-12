"""Verify pins and quantify the feasibility of sliding warped-image reuse."""
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
from history import G
import numpy as np
import cv2
import PIL


def cmd(*args):
    return subprocess.check_output(args, text=True).strip()


def overlaps(name):
    q, shared = Counter(), Counter()
    records = G/'VR-ENG-012/results'/f'{name}-capture.jsonl.gz'
    for line in gzip.open(records):
        data = json.loads(line)
        by = {}
        for j, i, _, _, m, _ in data['edges']:
            if m:
                dx,dy = struct.unpack('<6f',bytes.fromhex(m))[2::3]
                grid = tuple((round(-v*1024)+16)//32 for v in (dx,dy))
                q[data['window'],j,grid] += 1
                by.setdefault(i,set()).add((j,grid))
        for i in by:
            shared[len(by.get(i-1,set()) & by[i])] += 1
    return dict(source_sha256=sha256(records.read_bytes()).hexdigest(), accepted=sum(q.values()),
                distinct=len(q), adjacent_overlap=dict(shared), including_first_target_of_each_window=True)


work = Path(sys.argv[1])
pins = {'ew-baseline':'323df669bb806984e18c25b3a75756504d646491',
        'ew-arch':'63710d578dccbe80d2682a5c1d3a57a1b407d82f',
        'ew-parallel':'f6788dc7b18afb08fb068a86b5eb157c97d3c583',
        'pl':'9e212088c930bce2e02d24ef74dbc337ab0a0726',
        'visureach':'6466eebe6b618598b6e1a8c33a34f2d33ed62dbe'}
trees = {}
for name, sha in pins.items():
    assert cmd('git','-C',work/name,'rev-parse','HEAD') == sha
    assert not cmd('git','-C',work/name,'status','--porcelain','--untracked-files=no')
    trees[name] = cmd('git','-C',work/name,'rev-parse','HEAD^{tree}')
assets = {p.relative_to(work).as_posix():sha256(p.read_bytes()).hexdigest()
          for p in [*work.glob('*.mp4'), *work.glob('receipts-*.json'), *(work/'inputs').rglob('*.py'),
                    *(work/'inputs').glob('*.json')]}
assert assets['receipts-t03.json'] == '7172893fce047a6219a5dd2b2738523dcf02540accb93add4395b42212160104'
inputs = {}
for rev, name in [
        ('8b4d8672e710bc314f0c93a0572e8b600bf21175','bm02/research/engineering/RESEARCH_STATE.json'),
        ('e78cdabf09af45101ff4cc1f4b5b4337db8edf12','bm02/benchmark/BENCHMARK.md')]:
    inputs[name] = dict(commit=rev,sha256=sha256(subprocess.check_output(['git','-C',G,'show',rev+':'+name])).hexdigest())
print(json.dumps(dict(pins=pins, trees=trees, assets=assets, inputs=inputs, provider_requests=0,
                      historical_overlap={m:overlaps(m) for m in ['M08','M03']},
                      platform=cmd('uname','-srmo'), python=platform.python_version(), node=cmd('node','-v'),
                      numpy=np.__version__, cv2=cv2.__version__, pillow=PIL.__version__,
                      ffmpeg=cmd('ffmpeg','-version').splitlines()[0],
                      ffprobe=cmd('ffprobe','-version').splitlines()[0],
                      cpu=next(l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines()
                               if l.startswith('model name')),
                      limits={n:Path('/sys/fs/cgroup',n).read_text().strip() for n in ('cpu.max','memory.max')}),
                 indent=2, sort_keys=True))
