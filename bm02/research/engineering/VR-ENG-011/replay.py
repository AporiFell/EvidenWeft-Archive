"""Replay the T02 VisuReach prefix and two bounded controls through Linux MCP."""
import argparse
import base64
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from PIL import Image

HERE = Path(__file__).resolve().parent
RUN_ID = 'T02_corner_indicator__C__R3'
EXPECTED_MEDIA = '35bfdcd557c7e1ab34f88e0b5734ec89fb6bba3784b7748267cb7919b2ad2dd1'
BASELINE = '6466eebe6b618598b6e1a8c33a34f2d33ed62dbe'
CANDIDATE = '25dc37a4e5670a0a7aab87b60cc8d3e4c93e6244'


def sha(data):
    return sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work', type=lambda s: Path(s).resolve())
    p.add_argument('plugin', type=lambda s: Path(s).resolve())
    p.add_argument('mode', choices=('historical', 'single', 'partial'))
    p.add_argument('output', type=Path)
    args = p.parse_args()
    sys.path[:0] = [str(args.work / 'inputs/bm01/research/isi-02/tools'), str(HERE.parent / 'VR-ENG-001')]
    import telemetry
    from source_check import check_native_pixels
    prior = telemetry.prior

    media = args.work / 'M01.mp4'
    assert sha(media.read_bytes()) == EXPECTED_MEDIA
    revision = subprocess.check_output(['git','-C',str(args.plugin),'rev-parse','HEAD'], text=True).strip()
    assert revision in (BASELINE, CANDIDATE)
    assert args.mode != 'partial' or revision == CANDIDATE
    assert not subprocess.check_output(['git','-C',str(args.plugin),'status','--porcelain','--untracked-files=no'], text=True).strip()
    run = next(row for row in prior.load(args.work / 'T02-receipt.json')['runs'] if row['run_id'] == RUN_ID)
    first_result_index = run['images'][0]['event_index']
    assert first_result_index == 37
    calls = [call for call in run['calls'] if call['event_index'] < first_result_index]
    assert [(row['event_index'], row['name']) for row in calls] == [
        (14,'video_open'), (19,'observation_goal'), (24,'catalog_search'),
        (29,'observer_guide'), (36,'delivery_request'),
    ]
    first_delivery = calls[-1]['event_index']
    if args.mode == 'single':
        first_args = dict(calls[-1]['arguments'])
        first_args['frame_ids'] = first_args['frame_ids'][-1:]
        calls[-1] = calls[-1] | {'arguments': first_args}
    first_ids = calls[-1]['arguments']['frame_ids']
    expected_pts = [int(frame_id.rsplit(':', 2)[1]) for frame_id in first_ids]
    fail = {'pts': [1], 'reason': 'Check strict off-source PTS without selecting a substitute.'}
    calls += [{'name': 'delivery_request', 'event_index': 'strict-invalid-pts', 'arguments': fail}]
    calls += [{'name': 'observation_coverage', 'event_index': 'verify-unknown', 'arguments': {'zoom': 'summary'}}]
    config = {'evidenweftPath': str(args.work / 'ew-baseline'), 'prediloomPath': str(args.work / 'pl'),
              'isi02FeatureStorage': 'zlib', 'isi02LazyTriggerRasters': True, 'unobservedAxis': True}
    source_table = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                                                      '-show_entries', 'frame=pts:stream=time_base', '-of', 'json', str(media)]))
    rows, saved_images = [], {}
    with TemporaryDirectory(prefix='vr011-') as tmp:
        root = Path(tmp)
        log = root / 'child-spawns.jsonl'
        os.environ['NODE_OPTIONS'] = '--require=' + str(HERE / 'observe_spawn.cjs')
        os.environ['VR011_SPAWN_LOG'] = str(log)
        os.environ['VR011_PRODUCT_CACHE'] = str(root / 'cache')
        os.environ['VR011_DROP_STAGED_FRAME'] = '1' if args.mode == 'partial' else '0'
        init_start = perf_counter()
        with prior.product(args.plugin / 'video_observer_offline060/mcp_stdio.js', args.work / '.venv/bin/python', root,
                           [media.parent], config) as (mcp, names):
            init_wall = perf_counter() - init_start
            byte_counts = []
            images_found = []
            handles = {}
            last = 0

            def call_tool(name, payload):
                start = perf_counter()
                result = mcp.rpc('tools/call', {'name': name, 'arguments': payload})
                wall = perf_counter() - start
                text = '\n'.join(row['text'] for row in result['content'] if row['type'] == 'text')
                images = []
                for block in result['content']:
                    if block['type'] == 'image':
                        data = base64.b64decode(block['data'], validate=True)
                        byte_counts.append(len(data))
                        images.append(sha(data))
                        images_found.append(data)
                return bool(result.get('isError')), text, images, wall

            mcp.call = call_tool
            for call in calls:
                index, name, original = (call[key] for key in ('event_index', 'name', 'arguments'))
                assert name in names
                payload = original | {'path': str(media)} if name == 'video_open' else original
                byte_counts.clear()
                images_found.clear()
                error, text, images, timing = telemetry.run_call(mcp, name, payload)
                if index == 'strict-invalid-pts':
                    assert error and 'not a source frame' in text
                else:
                    assert not error, (index, name, text[:1500])
                spawns = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
                children = spawns[last:]
                last = len(spawns)
                readout = telemetry.normalized(text, root, media, handles, engineering=True)
                row = {'event': index, 'name': name, 'arguments_sha256': telemetry.digest(original), 'error': error,
                       **timing, 'response_sha256': telemetry.digest(readout), 'normalized_response': readout,
                       'images_sha256': images, 'image_bytes': list(byte_counts), 'child_spawns': children}
                rows.append(row)
                if images:
                    saved_images[index] = list(images_found)
                if isinstance(index, int) and index < first_delivery:
                    assert not images

        cache = root / 'cache'
        source_rgb = {row['ordinal']: row for row in check_native_pixels(cache, media)}
        assert all(row['equal'] for row in source_rgb.values())
        ledger_file, = (cache / 'sessions').glob('*.jsonl')
        ledger = [json.loads(line) for line in ledger_file.read_text().splitlines() if line.strip()]
        delivered = [row for row in ledger if row.get('event') == 'delivery_request' and row.get('frames')]
        verified = []
        for (event, images), delivery in zip(saved_images.items(), delivered, strict=True):
            proof = []
            for png, frame in zip(images, delivery['frames'], strict=True):
                idx = frame['source_frame']
                native, = cache.glob(f'**/native/frame_{idx}.png')
                assert int(source_table['frames'][idx]['pts']) == frame['pts']
                assert source_table['streams'][0]['time_base'] == frame['time_base']
                assert sha(native.read_bytes()) == frame['png_sha256']
                assert sha(png) == frame['attachment_sha256']
                with Image.open(BytesIO(png)) as img:
                    assert sha(img.convert('RGB').tobytes()) == source_rgb[idx]['source_rgb']
                proof.append({key: frame[key] for key in ('source_frame','pts','time_base','png_sha256','attachment_sha256', 'presentation')} | {'decoded_source_rgb_sha256': source_rgb[idx]['source_rgb']})
            verified.append({'event': event, 'frames': proof})
        reception = next(row for row in rows if row['event'] == first_delivery)
        expected_count = 1 if args.mode == 'single' else sum(image['event_index'] == first_result_index for image in run['images'])
        assert len(reception['images_sha256']) == expected_count
        assert [frame['pts'] for frame in verified[0]['frames']] == expected_pts
        stages = sorted(str(path.relative_to(cache)) for path in cache.rglob('batch-*') if path.is_dir())
        result = {'run_id': RUN_ID, 'mode': args.mode, 'source_sha256': EXPECTED_MEDIA, 'MCP_initialize_wall_s': init_wall,
                  'rows': rows, 'verified_originals': verified, 'first_delivery': first_delivery,
                  'historical_first_image_result_event': first_result_index,
                  'historical_first_image_elapsed_s': run['first_image_delivery_latency_s'],
                  'first_usable_and_verified_share_single_tool_result': verified[0]['event'] == first_delivery,
                  'native_staging_after': stages, 'cache': telemetry.cache(root), 'product_revision': revision}
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(RUN_ID, args.mode, 'delivery', reception['wall_s'], len([child for child in reception['child_spawns'] if child['kind'].startswith('native')]), 'frames', len(reception['images_sha256']), flush=True)


if __name__ == '__main__':
    main()
