"""Capture frozen inputs and measure the unmodified expression in D5 demand children."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter_ns, process_time_ns


def install(directory, request_path):
    if json.loads(Path(request_path).read_bytes()).get('dimensions') != ['D5']:
        return
    directory = Path(directory)
    window_number = 0

    def open_foreground(frame, event, _value):
        nonlocal window_number
        code = frame.f_code
        if event != 'call' or code.co_name != 'foreground' or not code.co_filename.endswith('/if16_research/nominate.py'):
            return None
        lines = Path(code.co_filename).read_text().splitlines()
        before, = [i for i, line in enumerate(lines, 1) if line.strip() == 'residual=np.max(np.abs(colors[i]-bg),axis=2)']
        assert lines[before].strip() == 'residual[~valid]=0'
        after = before + 1
        source_frames = frame.f_locals['fs']
        count = len(source_frames)
        picks = {0, 1, count // 4, count // 2, 3 * count // 4, count - 2, count - 1}
        window = window_number
        window_number += 1
        start = None
        timings = []
        samples = []

        def trace(call, event, value):
            nonlocal start
            if event == 'line' and call.f_lineno == before:
                assert start is None
                start = (process_time_ns(), perf_counter_ns())
            elif event == 'line' and call.f_lineno == after:
                elapsed = perf_counter_ns() - start[1]
                cpu = process_time_ns() - start[0]
                start = None
                local = call.f_locals
                index = local['i']
                pts = source_frames[index]['pts']
                timings.append({'index': index, 'pts': pts, 'wall_ns': elapsed, 'cpu_ns': cpu})
                if index in picks:
                    import numpy as np

                    values = {'color': local['colors'][index], 'background': local['bg'],
                              'valid': local['valid'], 'expected': local['residual']}
                    file = f'window-{window:02d}-sample-{index:03d}'
                    hashes = {key: sha256(array.tobytes()).hexdigest() for key, array in values.items()}
                    metadata = {key: {'shape': list(array.shape), 'dtype': str(array.dtype),
                                      'strides': list(array.strides)} for key, array in values.items()}
                    np.savez(directory / f'{file}.npz', **values)
                    samples.append({'id': file, 'window': window, 'index': index, 'pts': pts,
                                    'neighbor_pts': [source_frames[row['sample']]['pts'] for row in local['compared']],
                                    'metadata': metadata, 'sha256': hashes})
            elif event == 'return':
                assert start is None and len(value) == count
                state_digest = sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                with (directory / 'manifest.jsonl').open('a', encoding='utf-8') as output:
                    output.write(json.dumps({'window': window, 'frames': count,
                                             'foreground_sha256': state_digest, 'calls': timings,
                                             'samples': samples}, separators=(',', ':')) + '\n')
            return trace

        return trace

    sys.settrace(open_foreground)


output_path = os.environ.get('VR009_CAPTURE_DIR')
if output_path and sys.argv[0].endswith('ic01_bridge.py') and sys.argv[1:2] == ['demand_compute']:
    install(output_path, sys.argv[2])
