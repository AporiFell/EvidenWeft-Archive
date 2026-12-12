"""Pilot on non-benchmark synthetic pixels, elapsed includes startup, reading and verification."""
from pathlib import Path
from hashlib import sha256
from time import perf_counter_ns as now
from statistics import median
import json
import sys
sys.path.insert(0,str(Path('ew-decode').resolve()))
from evidenweft_runtime import decode_planning as dp

summary=json.loads(Path('witness/Short.json').read_bytes())
ref=json.loads((Path('witness')/summary['sha256']).read_bytes()[32:])
file=Path('Short.mp4')
size=tuple(ref['size'])
rows=[]
for rep in range(3):
    for gap in (24,96,192,336,528):
        targets=[246,246+gap]
        for mode in (['ordinal','join','split'] if rep!=1 else ['split','join','ordinal']):
            start=now()
            if mode=='ordinal':
                imgs=list(dp.raster_stream(file,size,2,pix_fmt='rgb24',ordinals=targets))
            else:
                groups=[targets] if mode=='join' else [[i] for i in targets]
                imgs=[a for group in groups for a in dp.seek(file,size,ref,dp.predecessor(ref,group[0]),group,{'verify_ns':0})]
            elapsed=now()-start
            assert [sha256(a).hexdigest() for a in imgs]==[ref['rgb'][i] for i in targets]
            rows.append(dict(gap=gap,rep=rep,mode=mode,ns=elapsed))
by={g:{m:median(r['ns'] for r in rows if r['gap']==g and r['mode']==m) for m in ('ordinal','join','split')} for g in sorted(set(r['gap'] for r in rows))}
slope=median((by[b]['join']-by[a]['join'])/(b-a) for b in by for a in by if b>a)
launch=median(r['split']/2 for r in by.values())
print(json.dumps(dict(samples=rows,median_ns=by,launch_proxy_ns=launch,frame_slope_ns=slope,
                      break_even_frames=launch/slope),indent=2))
