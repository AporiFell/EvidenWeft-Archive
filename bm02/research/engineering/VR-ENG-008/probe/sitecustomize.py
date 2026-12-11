"""Capture predetermined input neighborhoods from the frozen D5 foreground call."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


def configure(directory, request_path):
    request = json.loads(Path(request_path).read_bytes())
    if request.get('dimensions') != ['D5']:
        return
    directory = Path(directory)
    observed = []
    windows = 0

    def foreground_calls(frame, event, _value):
        nonlocal windows
        code = frame.f_code
        if event != 'call' or code.co_name != 'foreground' or not code.co_filename.endswith('/if16_research/nominate.py'):
            return None
        source = Path(code.co_filename).read_text().splitlines()
        median_line, = (ix for ix, line in enumerate(source, 1)
                        if line.strip() == 'bg=np.median(np.stack([im for im,_ in warps]),axis=0)')
        frames = frame.f_locals['fs']
        count = len(frames)
        picks = {0, 1, count // 4, count // 2, 3 * count // 4, count - 2, count - 1}
        window = windows
        windows += 1
        captured = set()

        def observe(call, event, value):
            if event == 'line' and call.f_lineno == median_line:
                local = call.f_locals
                index = local['i']
                if index in picks and index not in captured:
                    captured.add(index)
                    import numpy as np

                    entries = local['warps']
                    assert all(image.flags.c_contiguous and image.dtype == np.float32
                               for image, _mask in entries)
                    inputs = np.stack([img for img, _mask in entries])
                    file = f'window-{window:02d}-sample-{index:03d}'
                    np.save(directory / f'{file}.npy', inputs, allow_pickle=False)
                    observed.append({
                        'id': file, 'window': window, 'frame_count': count, 'local_index': index,
                        'pts': frames[index]['pts'], 'neighbor_pts': [frames[row['sample']]['pts'] for row in local['compared']],
                        'dtype': str(inputs.dtype), 'shape': list(inputs.shape),
                        'input_sha256': sha256(memoryview(inputs).cast('B')).hexdigest(),
                    })
            if event == 'return':
                assert value is not None and len(value) == count
                states = {value[i]['state'] for i in picks if 0 <= i < count}
                digest = sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                manifest = {'windows': windows, 'last_window': {'frames': count, 'states': sorted(states), 'sha256': digest}, 'samples': observed}
                with (directory / 'manifest.jsonl').open('a', encoding='utf-8') as out:
                    out.write(json.dumps(manifest, separators=(',', ':')) + '\n')
            return observe

        return observe

    sys.settrace(foreground_calls)


output = os.environ.get('VR008_CAPTURE_DIR')
if output and sys.argv[0].endswith('ic01_bridge.py') and sys.argv[1:2] == ['demand_compute']:
    configure(output, sys.argv[2])
