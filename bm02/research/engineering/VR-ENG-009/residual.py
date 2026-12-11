"""Compare the frozen D5 residual with one private temporary instead of two."""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns, process_time_ns
import warnings

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = Path('video_observer_offline060/vendor/P2_24/if16_research/nominate.py')
ORDERS = ('AB', 'BA', 'AB', 'BA', 'AB', 'BA')
SWEEPS = 6
MIN_SAVING_PCT = 5
MIN_MEMORY_MIB = 16


def baseline(color, background):
    return np.max(np.abs(color - background), axis=2)


def experiment(color, background):
    delta = color - background
    np.abs(delta, out=delta)
    return np.max(delta, axis=2)


ARMS = {'baseline': baseline, 'experiment': experiment}


def digest(value):
    return sha256(value.tobytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def read_capture(directory):
    windows = [json.loads(line) for line in (directory / 'manifest.jsonl').read_text().splitlines()]
    assert [window['window'] for window in windows] == list(range(len(windows)))
    samples = [sample for window in windows for sample in window['samples']]
    assert {sample['id'] for sample in samples} == {path.stem for path in directory.glob('*.npz')}
    return windows, samples


def frozen_expression(repo):
    tree = ast.parse((repo / SOURCE).read_bytes())
    func, = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'foreground']
    body = next(node for node in func.body if isinstance(node, ast.For)).body
    index, = (i for i, node in enumerate(body) if isinstance(node, ast.Assign)
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'residual')
    expression = body[index].value
    assert ast.unparse(expression) == 'np.max(np.abs(colors[i] - bg), axis=2)'
    return body, index, expression


def evaluate_reports(directory, repo):
    _, _, expression = frozen_expression(repo)
    reference = compile(ast.Expression(expression), '<frozen residual>', 'eval')
    result = []
    for item in read_capture(directory)[1]:
        with np.load(directory / f"{item['id']}.npz", allow_pickle=False) as saved:
            values = dict(saved)
        assert set(values) == set(item['sha256'])
        assert all(digest(array) == item['sha256'][key] for key, array in values.items())
        assert all({'shape': list(array.shape), 'dtype': str(array.dtype), 'strides': list(array.strides)} == item['metadata'][key]
                   for key, array in values.items())
        color, background, valid, measured = (values[key] for key in ('color', 'background', 'valid', 'expected'))
        assert color.dtype == background.dtype == np.float32
        expected = eval(reference, {'np': np, 'colors': [color], 'i': 0, 'bg': background})
        a, b = [func(color, background) for func in ARMS.values()]
        a_equal = expected.dtype == a.dtype == measured.dtype and digest(expected) == digest(a) == digest(measured)
        assert a_equal
        bitwise_equal = b.shape == expected.shape and b.dtype == expected.dtype and digest(b) == digest(expected)
        for row in (a, b):
            row[~valid] = 0
        mask_equal = b.dtype == a.dtype and digest(a) == digest(b)
        delta = np.subtract(color, background)
        absolute = np.abs(delta)
        assert delta.flags.owndata and all(not np.shares_memory(delta, source) for source in (color, background))
        assert absolute.nbytes == delta.nbytes and not np.shares_memory(absolute, delta)
        np.abs(delta, out=delta)
        assert delta.dtype == absolute.dtype and digest(delta) == digest(absolute)
        assert all(digest(values[key]) == item['sha256'][key] for key in values)
        result.append(item | {'bitwise_equal': bitwise_equal, 'after_mask_bitwise_equal': mask_equal,
                              'masked_baseline_sha256': digest(a), 'masked_trial_sha256': digest(b),
                              'absolute_array_bytes': absolute.nbytes, 'output_bytes': measured.nbytes})
    return result


def cases():
    rng = np.random.default_rng(974020)
    for dtype in (np.float16, np.float32, np.float64, np.int8, np.int16, np.int32, np.int64,
                  np.uint8, np.uint16, np.uint32, np.uint64):
        left, right = rng.integers(0, 257, size=(2, 19, 25, 3)).astype(dtype)
        yield f'{np.dtype(dtype).name}-values', left, right
        yield f'{np.dtype(dtype).name}-strided', left[::-2, 1::2], right[::-2, 1::2]
        yield f'{np.dtype(dtype).name}-fortran', np.asfortranarray(left), np.asfortranarray(right)
        if np.issubdtype(dtype, np.integer):
            limits = np.iinfo(dtype)
            left = np.array([limits.min, limits.max, 0, limits.max, 1, limits.min], dtype=dtype).reshape(1, 2, 3)
            right = np.array([limits.max, limits.min, limits.min, limits.min, 0, limits.max], dtype=dtype).reshape(1, 2, 3)
            yield f'{np.dtype(dtype).name}-subtraction-wrap-min-abs', left, right
    f32 = np.array([0x00000000, 0x80000000, 0x7FC00011, 0xFFC00021, 0x7F800041, 0xFF800081,
                    0x7F800000, 0xFF800000, 0x00000001, 0x80800000, 0x7F7FFFFF, 0xFF7FFFFF], dtype=np.uint32)
    for roll in range(12):
        left = f32.view(np.float32).reshape(2, 2, 3).copy()
        right = np.roll(f32, roll).view(np.float32).reshape(2, 2, 3)
        yield f'float32-special-{roll}', left, right
    yield 'broadcast', np.ones((7, 9, 3), dtype=np.float32), np.ones((7, 9, 1), dtype=np.float32)
    yield 'bool-error', np.ones((1, 1, 3), dtype=bool), np.zeros((1, 1, 3), dtype=bool)
    yield 'channel-zero-error', np.empty((1, 1, 0)), np.empty((1, 1, 0))
    yield 'shape-error', np.ones((1, 3, 3)), np.ones((2, 2, 3))
    yield 'axis-error', np.ones((3, 3)), np.ones((3, 3))


def controlled_parity():
    receipts = {}
    for name, left, right in cases():
        old = digest(left), digest(right)
        modes = {}
        for mode in ('warn', 'raise'):
            outcomes = {}
            for arm, func in ARMS.items():
                with warnings.catch_warnings(record=True) as events, np.errstate(all=mode):
                    warnings.simplefilter('always')
                    try:
                        array = func(left, right)
                        record = {'sha256': digest(array), 'shape': list(array.shape), 'dtype': str(array.dtype)}
                    except (TypeError, ValueError, FloatingPointError) as error:
                        record = {'error_type': type(error).__name__, 'error_message': str(error)}
                    outcomes[arm] = record | {'warnings': [str(event.message) for event in events]}
            modes[mode] = outcomes | {'equal': outcomes['baseline'] == outcomes['experiment']}
        assert (digest(left), digest(right)) == old
        receipts[name] = modes
    return receipts


def linux_rss():
    fields = ('VmRSS', 'VmHWM')
    return {key: int(line.split()[1]) * 1024 for line in Path('/proc/self/status').read_text().splitlines()
            if (key := line.split(':', 1)[0]) in fields}


def worker(directory, arm):
    data = []
    for sample in read_capture(directory)[1]:
        with np.load(directory / f"{sample['id']}.npz", allow_pickle=False) as values:
            data.append((values['color'], values['background']))
    before = linux_rss()
    func = ARMS[arm]
    wall, cpu = [], []
    for _ in range(SWEEPS):
        t = perf_counter_ns()
        c = process_time_ns()
        for left, right in data:
            func(left, right)
        cpu.append(process_time_ns() - c)
        wall.append(perf_counter_ns() - t)
    after = linux_rss()
    return {'wall_ns': wall, 'cpu_ns': cpu, 'rss_before_bytes': before, 'rss_after_bytes': after}


def run(capture, repo):
    numeric = controlled_parity()
    affinity = min(os.sched_getaffinity(0))
    materials = {}
    for material in ('M08', 'M03'):
        directory = capture / material
        windows, _ = read_capture(directory)
        reports = evaluate_reports(directory, repo)
        trials = []
        for order in ORDERS:
            record = {'order': order}
            for label in order:
                arm = 'baseline' if label == 'A' else 'experiment'
                command = [sys.executable, '-B', __file__, 'worker', str(directory), arm]
                record[arm] = json.loads(subprocess.check_output(command, preexec_fn=lambda: os.sched_setaffinity(0, {affinity})))
            trials.append(record)
            print(material, order, (len(trials)), {arm: round(sum(record[arm]['wall_ns']) / 1e6 / SWEEPS, 3)
                                                   for arm in ARMS}, file=sys.stderr, flush=True)
        materials[material] = {'windows': len(windows), 'support_frames': sum(window['frames'] for window in windows),
                               'probe_wall_ns': [sum(call['wall_ns'] for call in w['calls']) for w in windows],
                               'probe_cpu_ns': [sum(call['cpu_ns'] for call in w['calls']) for w in windows],
                               'probe_calls': [len(w['calls']) for w in windows], 'sample_reports': reports, 'pairs': trials}
    runtime = {'python': platform.python_version(), 'numpy': np.__version__, 'linux': platform.release(),
               'CPU': affinity, 'CPU_model': next(line.split(':', 1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')),
               'cpu_max': Path('/sys/fs/cgroup/cpu.max').read_text().strip()}
    return {'runtime': runtime, 'numeric_controls': numeric, 'materials': materials}


def summarize(raw):
    full = read_json(HERE.parent / 'VR-ENG-006/results/summary.json')
    prior_seconds = [full['cases']['history']['runs'][suffix]['event_37']['wall_s'] for suffix in ('a', 'b')]
    historical_reference = min(prior_seconds)
    results = {}
    for key, item in raw['materials'].items():
        pairs = []
        stage_s = sum(item['probe_wall_ns']) / 1e9
        for pair in item['pairs']:
            stats = {'order': pair['order']}
            for arm in ARMS:
                values = pair[arm]
                wall = sum(values['wall_ns']) / 1e6 / SWEEPS
                cpu = sum(values['cpu_ns']) / 1e6 / SWEEPS
                increment = (values['rss_after_bytes']['VmHWM'] - values['rss_before_bytes']['VmRSS']) / 1048576
                stats[arm] = {'wall_ms_per_sweep': wall, 'cpu_ms_per_sweep': cpu, 'peak_minus_loaded_rss_mib': increment,
                              'absolute_peak_rss_mib': values['rss_after_bytes']['VmHWM'] / 1048576}
            ratio = 1 - stats['experiment']['wall_ms_per_sweep'] / stats['baseline']['wall_ms_per_sweep']
            rss_delta = stats['experiment']['peak_minus_loaded_rss_mib'] - stats['baseline']['peak_minus_loaded_rss_mib']
            stats.update(wall_reduction_pct=ratio * 100, rss_change_mib=rss_delta)
            if key == 'M08':
                stats.update(projected_seconds=stage_s * ratio, projected_d5_reduction_pct=stage_s * ratio * 100 / historical_reference)
            pairs.append(stats)
        reports = item['sample_reports']
        results[key] = {'probe_wall_s': stage_s, 'probe_cpu_s': sum(item['probe_cpu_ns']) / 1e9,
                        'windows': item['windows'], 'support_frames': item['support_frames'], 'probe_calls': sum(item['probe_calls']),
                        'samples': len(reports), 'bitwise': sum(row['bitwise_equal'] and row['after_mask_bitwise_equal'] for row in reports),
                        'logical_abs_allocation_bytes_per_sweep_eliminated': sum(row['absolute_array_bytes'] for row in reports),
                        'modeled_max_live_bytes_saved_per_call': max(row['absolute_array_bytes'] - row['output_bytes'] for row in reports),
                        'max_abs_allocation_bytes_removed_per_call': max(row['absolute_array_bytes'] for row in reports),
                        'median_wall_reduction_pct': median(row['wall_reduction_pct'] for row in pairs),
                        'median_rss_change_mib': median(row['rss_change_mib'] for row in pairs), 'pairs': pairs}
    bad = [case for case, modes in raw['numeric_controls'].items() if not all(row['equal'] for row in modes.values())]
    timing_pass = sum(row['projected_d5_reduction_pct'] >= MIN_SAVING_PCT for row in results['M08']['pairs'])
    m03_ok = results['M03']['median_wall_reduction_pct'] >= -5
    resource_screen_pass = all(row['rss_change_mib'] <= -MIN_MEMORY_MIB for material in results.values() for row in material['pairs'])
    return {'materials': results, 'historical_reference_d5_wall_s': historical_reference,
            'historical_reference_range_s': prior_seconds, 'numeric_cases': len(raw['numeric_controls']),
            'numeric_case_mismatches': bad, 'gate': {'m08_pairs_projecting_5pct': timing_pass,
                'm03_maximum_median_5pct_regression': m03_ok, 'resource_screen_pass': resource_screen_pass,
                'numeric_and_sample_parity': not bad and all(m['bitwise'] == m['samples'] for m in results.values())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    bench = modes.add_parser('study')
    bench.add_argument('capture', type=Path)
    bench.add_argument('repo', type=Path)
    single = modes.add_parser('worker')
    single.add_argument('dir', type=Path)
    single.add_argument('arm', choices=ARMS)
    summary = modes.add_parser('summary')
    summary.add_argument('raw', type=Path)
    args = parser.parse_args()
    if args.mode == 'study':
        result = run(args.capture, args.repo)
    elif args.mode == 'worker':
        result = worker(args.dir, args.arm)
    else:
        result = summarize(read_json(args.raw))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
