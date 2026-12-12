"""Experiment on physical support only. Never write partial window receipts."""
from collections import Counter
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import sys
from time import perf_counter, process_time
from unittest.mock import patch

import cv2
import numpy as np

from spans import SPANS, dimensions

work, out = map(Path, sys.argv[1:3])
sys.path[:0] = [str(work/'ew-arch'), str(work/'visureach/video_observer_offline060/vendor/P2_24')]
from evidenweft_runtime.clock import probe_source, raster_stream
from evidenweft_runtime import registered_support as graph
from p1.core import quality
from if16_research import nominate as engine

cv2.setNumThreads(1)
cfg = engine.RULES["local"]
assert graph.compatible(engine.__file__)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def span(rows, bounds, dims, plan):
    positions = [i for i, r in enumerate(rows) if bounds[0] <= r['pts'] <= bounds[1]]
    if not positions:
        return
    lo, hi = positions[0], positions[-1]
    if plan == 'closed':
        # All scores in D1/3 use neighborhood overlap counts. D5 uses
        # successive visible endpoints, eligible gaps and incoming pairs.
        start, stop = max(0, lo-8), min(len(rows)-1, hi+8)
        if 'D5' in dims:
            while start and rows[lo]['seconds'] - rows[start-1]['seconds'] <= cfg['bracket_max_s']:
                start -= 1
            while stop+1 < len(rows) and rows[stop+1]['seconds'] - rows[hi]['seconds'] <= cfg['bracket_max_s']:
                stop += 1
        lo, hi = max(0, start-cfg['neighbor_offset']), min(len(rows)-1, stop+cfg['neighbor_offset'])
    return lo, rows[lo:hi+1]


def evaluate(path, stream, clock, dims, bounds, plan):
    wall, cpu = perf_counter(), process_time()
    reasons = {d:[] for d in dims}
    stats = Counter()
    for win, entries in groupby(clock, key=lambda row:int(row['seconds']//30)):
        all_rows = list(entries)
        selection = span(all_rows, bounds, dims, plan)
        if not selection:
            continue
        origin, rows = selection
        stats['full_window_nodes'] += len(all_rows)
        stats['raster_nodes'] += len(rows)
        size = (320, max(8, round(320*stream['height']/stream['width'])))
        rasters = raster_stream(path, size, len(rows), pix_fmt='rgb24', ordinals=[r['frame'] for r in rows])
        frames = []
        for r, rgb in zip(rows, rasters, strict=True):
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            frames.append(dict(rgb=bgr, gray=gray, source_frame=r['frame'], pts=r['pts'],
                               t=r['seconds'], time_base=stream['time_base'], sample=r['frame'], **quality(gray)))

        def feature(name, compute):
            if name == 'foreground':
                keys = [engine.frame_key(stream,f) for f in frames]
                return graph.foreground(frames, keys, cfg, stats)
            return compute()

        proposed = engine.nominate(frames, stream, requested=dims, feature=feature)[0]
        for d in dims:
            for r in proposed[d]:
                f = frames[r['sample']]
                if bounds[0] <= f['pts'] <= bounds[1]:
                    reason = r | dict(sample=f['source_frame'], analysis_window=win)
                    if 'nearby_overlap_samples' in reason:
                        reason['nearby_overlap_samples'] = [x+origin for x in reason['nearby_overlap_samples']]
                    reasons[d].append(reason)
    return dict(wall_s=perf_counter()-wall, cpu_s=process_time()-cpu, work=dict(stats),
                counts={k:len(v) for k,v in reasons.items()}, digest=digest(reasons))


def ablate(path, stream, clock):
    # Independent leave-one-mechanism-out checks on a fixed contiguous sample.
    selected = clock[len(clock)//3:len(clock)//3+40]
    rasters = raster_stream(path, (320,180), len(selected), pix_fmt='rgb24',
                            ordinals=[r['frame'] for r in selected])
    frames = []
    for r, rgb in zip(selected, rasters, strict=True):
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        frames.append(dict(rgb=bgr, gray=gray, **quality(gray)))
    keys = [str(r['pts']) for r in selected]
    counts, checks = Counter(), sha256()

    def generic(images):
        return np.median(np.stack(images), axis=0)

    def full(w,h,mats):
        return np.logical_and.reduce([cv2.warpAffine(np.ones((h,w),np.float32),m,(w,h))>.999 for m in mats])

    def verify(name, a, b):
        def checked(*args):
            x, y = a(*args), b(*args)
            assert x.shape == y.shape and x.dtype == y.dtype and x.tobytes() == y.tobytes()
            counts[name] += 1
            checks.update(x.tobytes())
            return x
        return checked

    ref = digest(engine.foreground(frames,keys,cfg))
    with patch.object(graph,'_validity',verify('mask',graph._validity,full)), \
         patch.object(graph,'_background',verify('background',graph._background,generic)):
        assert digest(graph.foreground(frames,keys,cfg,Counter())) == ref
    times = []
    variants = ['original','generic_rank','full_masks','graph']
    for v in variants+variants[::-1]:
        with patch.object(graph, '_validity', full if v == 'full_masks' else graph._validity), \
             patch.object(graph, '_background', generic if v == 'generic_rank' else graph._background):
            w,c = perf_counter(), process_time()
            rows = (engine.foreground(frames, keys, cfg) if v == 'original'
                    else graph.foreground(frames, keys, cfg, Counter()))
            times.append(dict(variant=v,wall_s=perf_counter()-w,cpu_s=process_time()-c))
            assert digest(rows) == ref
    return dict(pts=list(map(int,keys)), checks=counts, arrays_sha256=checks.hexdigest(),
                row_sha256=ref, runs=times)


result = {}
for material, filename in [('M08','M08.mp4'), ('M03','bm01_occluded_swap.mp4'),
                           ('M02','M02.mp4'), ('M05','pan.mp4')]:
    path = work/filename
    oracle = json.loads((out/f'{material}-cp.json').read_bytes())
    stream, clock = probe_source(path)
    assert stream['sha256'] == oracle['source_sha256']
    comparisons = []
    for bounds, reference in zip(SPANS[material], oracle['spans'], strict=True):
        row = dict(bounds=bounds)
        for plan in ('clipped','closed'):
            attempt = evaluate(path, stream, clock, dimensions(material), bounds, plan)
            row[plan] = attempt | dict(equal=attempt['digest']==reference['digest'])
        comparisons.append(row)
        print(material, bounds, row['clipped']['equal'], row['closed']['equal'], flush=True)
    result[material] = dict(comparisons=comparisons, ablation=ablate(path,stream,clock))
    (out/'closure.json').write_text(json.dumps(result,indent=2)+'\n')
