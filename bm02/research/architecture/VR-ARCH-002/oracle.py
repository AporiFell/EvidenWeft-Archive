"""Independent dense vendor execution on the new control. No candidate imports."""
from pathlib import Path
import sys,json
from hashlib import sha256
from collections import Counter

import cv2
work = Path.cwd()
runtime = work/'visureach/video_observer_offline060'
sys.path[:0] = [str(work/'ew-baseline'),str(runtime/'vendor/P2_24')]
from evidenweft_runtime.clock import probe_source,raster_stream
from evidenweft_runtime.indexing import _attach_runtime_paths
_attach_runtime_paths(runtime)
from if16_research import nominate as engine
from p1.core import quality


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def main(out):
    cv2.setNumThreads(1)
    path = work/'VFR.mp4'
    source,clock = probe_source(path)
    assert len(clock)==159 and source['time_base']=='1/1000'
    frames = []
    images = raster_stream(path,(320,180),len(clock),pix_fmt='rgb24')
    for f,rgb in zip(clock,images,strict=True):
        bgr = cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY)
        frames.append(dict(t=f['seconds'],sample=f['frame'],pts=f['pts'],source_frame=f['frame'],
                           time_base=source['time_base'],rgb=bgr,gray=gray,**quality(gray)))
    dims = ['D1','D3','D5']
    reasons,fg,motion = engine.nominate(frames,source,requested=dims)
    pairs = {i:[frames[i-1]['sharpness'],frames[i]['sharpness'],m] for i,m in motion.items()}
    summary = dict(sha256=source['sha256'],time_base=source['time_base'],clock=[f['pts'] for f in frames],
                   states=Counter(r['state'] for r in fg),roles=Counter(r['role'] for d in dims for r in reasons[d]),
                   nodes=digest([fg,pairs]),requests={})
    for trace in ['VFR','dense','wide','fault']:
        for arm in ('I','P') if trace!='fault' else ('I',):
            tag = trace+'-'+arm
            data = json.loads((out/(tag+'.json')).read_bytes())
            assert data['sha256']==source['sha256']
            for call in data['calls']:
                if 'receipt' not in call:
                    continue
                rc = call['receipt']
                w, = rc['windows']
                target = [i for i,f in enumerate(frames) if f['pts'] in rc['sufficient_pts']]
                assert w['target']==target
                # Exhaustive union with no nearest-target shortcuts.
                centers = set(target)
                for i in target:
                    for j in range(len(frames)):
                        dt = abs(frames[i]['t']-frames[j]['t'])
                        if set(w['dimensions']) & {'D1','D3'} and abs(i-j)<=8 and dt<=.8:
                            centers.add(j)
                        if 'D5' in w['dimensions'] and dt<=1.3:
                            centers.add(j)
                assert sorted(centers)==w['centers']
                assert sorted({j for i in centers for j in range(len(frames)) if abs(i-j)<=4})==w['support']
                node = digest([[fg[i] for i in w['centers']], [pairs[i] for i in w['pairs']]])
                assert w['node_digest']==node
                assert w['center_states']==[fg[i]['state'] for i in w['centers']]
                gold = {d:[r|dict(analysis_window=0) for r in reasons[d] if r['sample'] in target]
                        for d in call['coverage']['capabilities']}
                assert rc['reason_digest']==digest(gold)
                summary['requests'][tag+'-'+call['event']]=dict(nodes=node,reasons=digest(gold))
    print(json.dumps(summary,indent=2))


main(Path(sys.argv[1]))
