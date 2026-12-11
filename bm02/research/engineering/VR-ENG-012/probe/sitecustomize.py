"""Capture actual frozen foreground nodes and measured directed registrations in D5 demand."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter_ns


def configure(destination, request_path):
    request = json.loads(Path(request_path).read_bytes())
    if request.get('dimensions') != ['D5']:
        return
    directory = Path(destination)
    active = None
    windows = 0

    def observe(frame, event, _arg):
        nonlocal active, windows
        code = frame.f_code
        if event != 'call' or not code.co_filename.endswith('/if16_research/nominate.py'):
            return None
        if code.co_name == 'foreground':
            import cv2
            import numpy as np

            assert active is None
            local = frame.f_locals
            inputs = local['fs']
            gray = np.stack([item['gray'] for item in inputs])
            assert gray.dtype == np.uint8
            window = windows
            windows += 1
            np.save(directory / f'{window:02d}.npy', gray, allow_pickle=False)
            active = {'window': window, 'gray_sha256': sha256(gray.tobytes()).hexdigest(),
                      'shape': list(gray.shape), 'dtype': str(gray.dtype), 'cv2_threads': cv2.getNumThreads(),
                      'cfg': local['cfg'], 'nodes': [{'id': key, 'sharpness': float(item['sharpness']),
                                                       'pts': item['pts'], 'time_base': item['time_base'],
                                                       'source_frame': item['source_frame']}
                                                      for item, key in zip(inputs, local['keys'], strict=True)], 'edges': []}
            frame.f_trace_lines = False

            def end_window(_frame, kind, result):
                nonlocal active
                if kind == 'return':
                    assert result is not None and len(result) == len(active['nodes'])
                    active['foreground_sha256'] = sha256(json.dumps(result, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                    active['foreground_states'] = [r['state'] for r in result]
                    with (directory / 'capture.jsonl').open('a', encoding='utf-8') as out:
                        out.write(json.dumps(active, separators=(',', ':')) + '\n')
                    active = None
                return end_window

            return end_window
        if code.co_name == 'register' and frame.f_back.f_code.co_name == 'foreground':
            assert active is not None
            parent = frame.f_back.f_locals
            source, target = parent['j'], parent['i']
            frame.f_trace_lines = False
            before = perf_counter_ns()

            def end_edge(call, kind, matrix):
                if kind == 'return':
                    elapsed = perf_counter_ns() - before
                    values = call.f_locals
                    offset = values['offset']
                    active['edges'].append([source, target, [float(x).hex() for x in offset],
                                            float(values['response']).hex(),
                                            None if matrix is None else matrix.tobytes().hex(), elapsed])
                return end_edge

            return end_edge
        return None

    sys.settrace(observe)


path = os.environ.get('VR012_CAPTURE_DIR')
if path and sys.argv[0].endswith('ic01_bridge.py') and sys.argv[1:2] == ['demand_compute']:
    configure(path, sys.argv[2])
