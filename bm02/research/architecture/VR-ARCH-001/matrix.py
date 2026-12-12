"""Public controls at MCP boundary. No model calls or benchmark harness."""
import gzip
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from history import G, hashes, module
from spans import SPANS, dimensions

work, output = map(Path, sys.argv[1:3])
sys.path[:0] = [str(work/'inputs/bm01/research/isi-02/tools'), str(G/'VR-ENG-001')]
import telemetry
from source_check import check_native_pixels

prior = telemetry.prior
frozen = module('006', 'replay')
media = {
    'M03': ('bm01_occluded_swap.mp4', '37a2d7874f1f0a409b982c28f66f0e1f61e57c4577e66963dede137494de36f2'),
    'M02': ('M02.mp4', '715ea3af6764c31928ad7e93d9560023a9f81100ae8330389714b6a75e55f999'),
    'M05': ('pan.mp4', 'ed70378370061851906b8f4040b25470489888ebecfb8a60a98ba0b4affa6988'),
    'M08': ('M08.mp4', frozen.MEDIA),
}
arms = {'cp': 'ew-baseline', 'arch': 'ew-arch'}
query = 'observation_query'


def run(material, arm, root):
    source = work/media[material][0]
    assert prior.sha(source.read_bytes()) == media[material][1]
    config = dict(evidenweftPath=str(work/arms[arm]), prediloomPath=str(work/'pl'),
                  isi02FeatureStorage='zlib', isi02LazyTriggerRasters=True, unobservedAxis=True)
    result = dict(material=material, source_sha256=media[material][1], arm=arm, calls=[])
    cache = root/'cache'
    evidence, done, features = {}, set(), set()
    with prior.product(work/'visureach/video_observer_offline060/mcp_stdio.js',
                       work/'.venv/bin/python', root, [work], config) as (mcp, names):
        def invoke(event, tool, params, invalid=False):
            assert tool in names
            start = frozen.io(mcp.proc.pid)
            error, text, images, timing = telemetry.run_call(mcp, tool, params)
            end = frozen.io(mcp.proc.pid)
            print(material, arm, event, timing['wall_s'], flush=True)
            assert error == invalid, (event, text[:350])
            value = prior.decoded(text)
            refs = prior.FRAME_LINE.findall(text)
            for pts, ref in refs:
                evidence[ref] = int(pts)
            row = dict(event=event, tool=tool, failed=error, **timing,
                       io={k:end[k]-v for k,v in start.items()}, images=images,
                       pts=[int(p) for p, _ in refs], demand=prior.demand_delta(root, done),
                       features=frozen.feature_rows(cache, features))
            assert len(images) == len(refs)
            if tool == query:
                cs = value['computed_scope']
                raw = re.sub(r'\bev-[a-f0-9]+\b', lambda m: 'original@'+str(evidence[m[0]]), text)
                normalized = telemetry.normalized(json.loads(raw), root, source, {}, engineering=True)
                row.update(query_digest=telemetry.digest(normalized), unknown=value['uncomputed_scope'],
                           measurements=cs['measurements'], output_count=cs['output_pts_count'],
                           hit=cs['demand_cache_hit'], total=value['candidates']['total_matching'],
                           page_pts=[r['pts'] for r in value['candidates']['items']])
            if tool == 'requirement_query':
                row.update(compatible=[o['id'] for o in value['compatible']],
                           weights=value.get('dynamic_attribute_matrix'),
                           inventory=value.get('inventory_statistics'), native=value.get('native_computation'))
                assert not images
            if invalid:
                assert 'not a source frame' in text
            result['calls'].append(row)
            return row

        if material == 'M02':
            trace = next(r for r in prior.load(work/'receipts-t03.json')['runs']
                         if r['run_id'] == 'T03_micro_transient__C__R2')
            for call in trace['calls']:
                idx, name = call['event_index'], call['name']
                if idx > 40:
                    break
                invoke(idx, name, {'path':str(source)} if idx == 14 else call['arguments'])
        else:
            invoke('bind','video_open',{'path':str(source)})
            invoke('goal','observation_goal',{'goal':'Inspect visible changes, potential gaps and alternatives.'})
        dims = {'M03':['D5'], 'M02':['D1'], 'M05':['D1','D2','D3','D4','D5','D6'], 'M08':['D1']}[material]
        req = dict(goal='Inspect visual candidates and retain competing explanations.', dimensions=dims, page_size=24)
        if material == 'M08':
            req['bounds_pts'] = [29700,30300]
        if material == 'M05':
            req['bounds_pts'] = [7500,12500]
        before = invoke('lookup',query,req | dict(lookup_only=True))
        assert not before['demand']
        cold = invoke('cold',query,req)
        repeat = invoke('repeat',query,req)
        rev = invoke('reverse',query,req | dict(order='latest'))
        assert cold['page_pts'] == sorted(cold['page_pts']) == repeat['page_pts']
        assert rev['page_pts'] == sorted(rev['page_pts'], reverse=True)
        assert not repeat['demand'] and not rev['demand']
        if material in ('M02','M03','M08'):
            other = ['D1','D3'] if material == 'M03' else ['D3']
            invoke('reuse',query,req | dict(dimensions=other))
        if material == 'M02':
            invoke('gap',query,req | dict(dimensions=['D5']))
            invoke('filter',query,req | dict(roi=[60,80,500,560], ranking_scope='global_filtered'))
        if material == 'M05':
            invoke('guard',query,req | dict(dimensions=['D2'], roi=[400,180,270,300]))
            invoke('motion',query,dict(goal='camera motion', bounds_pts=[1000,2000]))
        if material == 'M03':
            assert cold['total'] > 0
            form = dict(questions=[dict(terms=['local_change_detection'], answer='yes')],
                        weights_for=['D1','D3','D1_AND_D3'], weight_carrier='D5',
                        weight_bounds_pts=[0,27960], mode='progressive')
            invoke('form_read','requirement_query',form)
            invoke('form_measure','requirement_query',form | dict(measure_weights=True))
            invoke('form_revisit','requirement_query',form)
        if cold['page_pts']:
            pts = list(dict.fromkeys([cold['page_pts'][0], rev['page_pts'][0]]))
        else:
            pts = [req.get('bounds_pts',[0])[0]]
            if material == 'M05':
                pts = [8000]
        got = invoke('deliver','delivery_request',dict(pts=pts, reason='Inspect the source pixels.'))
        assert got['pts'] == pts
        invoke('post',query,req)
        invoke('empty',query,req | dict(bounds_pts=[1,2]))
        invoke('invalid','delivery_request',dict(pts=[1],reason='Reject off-clock address.'),True)
    reports = []
    for path in cache.glob('**/requests/*/catalog.json'):
        doc = frozen.sanitize(prior.load(path), root, source)
        cov = prior.load(path.parent/'complete.json')['catalogue']['coverage']
        reports.append(dict(sha256=telemetry.digest(doc), count=len(doc['frames']),
                            span=cov['requested_pts'], support=len(cov['support_pts']),
                            support_hash=telemetry.digest(cov['support_pts']),
                            output_hash=telemetry.digest(cov['output_pts']),
                            capabilities=cov['capabilities'], ranking=cov['ranking_scope']))
    result.update(catalogs=sorted(reports, key=lambda r:json.dumps(r,sort_keys=True)),
                  files=hashes(cache), cache=telemetry.cache(root),
                  native={p.stem:prior.sha(p.read_bytes()) for p in cache.rglob('native/frame_*.png')},
                  rgb=check_native_pixels(cache,source))
    assert result['rgb'] and all(r['equal'] for r in result['rgb'])
    # Independent oracle for partial support experiments. Keep every reason in file order.
    manifest = next(cache.glob('**/requests/*/manifest.json'))
    clock = [row['pts'] for row in prior.load(manifest)['pool']]
    result['spans'] = []
    for lo, hi in SPANS[material]:
        reasons = {}
        for dim in dimensions(material):
            paths = sorted(p for p in cache.rglob(f'*-{dim}.json')
                           if p.parent.name == 'nominations' and not p.name.startswith('roi-'))
            assert paths
            reasons[dim] = [r for p in paths for r in prior.load(p) if lo <= clock[r['sample']] <= hi]
        result['spans'].append(dict(bounds=[lo, hi], counts={d:len(v) for d,v in reasons.items()},
                                      digest=telemetry.digest(reasons)))
    result['inventory'] = {}
    for p in cache.rglob('native/*.json.gz'):
        data = json.loads(gzip.decompress(p.read_bytes()))
        result['inventory'][p.name] = dict(digest=telemetry.digest(data), schedules=data[2])
    prior.dump(output/f'{material}-{arm}.json', result)


for pair in sys.argv[3:]:
    with TemporaryDirectory() as root:
        run(*pair.split('-'), Path(root))
