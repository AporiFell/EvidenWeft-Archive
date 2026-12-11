"""Reproduce the preregistered D5 time-axis trial on captured, real foreground inputs."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from time import perf_counter_ns, process_time_ns
import warnings

import numpy as np

MODULE = Path('video_observer_offline060/vendor/P2_24/if16_research/nominate.py')
ARM_AXIS = {'baseline': 0, 'last': -1}
PAIR_ORDERS = ('AB', 'BA', 'AB', 'BA', 'AB', 'BA')
SWEEPS = 3


def digest(array):
    return sha256(array.tobytes()).hexdigest()


def read_capture(directory):
    windows = [json.loads(line) for line in (directory / 'manifest.jsonl').read_text().splitlines()]
    assert [w['windows'] for w in windows] == list(range(1, len(windows) + 1))
    manifest = windows[-1]['samples']
    assert len({r['id'] for r in manifest}) == len(manifest)
    assert len(list(directory.glob('*.npy'))) == len(manifest)
    return windows, manifest


def inputs(directory, manifest):
    results = []
    for item in manifest:
        loaded = np.load(directory / f"{item['id']}.npy", allow_pickle=False)
        assert loaded.flags.c_contiguous and list(loaded.shape) == item['shape']
        results.append(list(loaded))
    return results


def assemble(images, arm):
    stack = np.stack(images, axis=ARM_AXIS[arm])
    return stack if arm == 'baseline' else np.ascontiguousarray(stack)


def evaluate(images, arm):
    return np.median(assemble(images, arm), axis=ARM_AXIS[arm])


def frozen_median(repo):
    tree = ast.parse((repo / MODULE).read_bytes())
    function, = (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'foreground')
    assign, = (node for node in ast.walk(function) if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == 'bg' for t in node.targets))
    assert ast.unparse(assign.value) == 'np.median(np.stack([im for im, _ in warps]), axis=0)'
    return compile(ast.Expression(assign.value), '<frozen D5 median>', 'eval')


def controlled_cases():
    rng = np.random.default_rng(181203)
    for dtype in (np.float16, np.float32, np.float64, np.uint8, np.int16):
        for neighbors in range(1, 9):
            planes = rng.integers(0, 15, size=(neighbors, 12, 19, 3)).astype(dtype)
            if np.issubdtype(dtype, np.floating):
                planes /= 15
            yield f'{np.dtype(dtype).name}-{neighbors}', list(planes)
    for count in (3, 4, 7, 8):
        values = np.array([0x00000000, 0x80000000, 0x7FC00011, 0x7FC00021,
                           0x7F800000, 0xFF800000, 0x00000001, 0x00800000], dtype=np.uint32)
        rng.shuffle(values)
        planes = np.array([np.roll(values.view(np.float32), i) for i in range(count)]).reshape(count, 2, 2, 2)
        yield f'float32-special-{count}', list(planes)
        sign_only = rng.choice(np.array([0, 0x80000000], dtype=np.uint32), size=(count, 12, 19, 3))
        yield f'float32-signed-zero-{count}', list(sign_only.view(np.float32))
    yield 'empty', []
    yield 'shape-mismatch', [np.ones((3, 5)), np.ones((4, 5))]


def outcome(execute):
    with warnings.catch_warnings(record=True) as found:
        warnings.simplefilter('always')
        try:
            array = execute()
            value = {'shape': list(array.shape), 'dtype': str(array.dtype), 'sha256': digest(array)}
        except (ValueError, TypeError) as error:
            value = {'error': type(error).__name__, 'message': str(error)}
    return value | {'warnings': [str(w.message) for w in found]}


def check_parity(captured, repo):
    code = frozen_median(repo)

    def from_product(images):
        return eval(code, {'np': np, 'warps': [(im, None) for im in images]})

    materials = {}
    for material in ('M08', 'M03'):
        directory = captured / material
        windows, manifest = read_capture(directory)
        samples = []
        for info, images in zip(manifest, inputs(directory, manifest), strict=True):
            original = digest(np.stack(images))
            assert original == info['input_sha256']
            assert all(np.isfinite(im).all() and im.min() >= 0 and not np.signbit(im).any() for im in images)
            last_stack = np.stack(images, axis=-1)
            assert last_stack.flags.c_contiguous and np.ascontiguousarray(last_stack) is last_stack
            for arm, axis in ARM_AXIS.items():
                stack = assemble(images, arm)
                assert stack.flags.c_contiguous and stack.flags.owndata
                assert all(not np.shares_memory(im, stack) for im in images)
                assert all(np.array_equal(img, slice_) for img, slice_ in zip(images, np.moveaxis(stack, axis, 0)))
            reference = outcome(lambda: from_product(images))
            baseline = outcome(lambda: evaluate(images, 'baseline'))
            assert baseline == reference
            trial = outcome(lambda: evaluate(images, 'last'))
            assert digest(np.stack(images)) == original
            samples.append(info | {'logical_stack_bytes': sum(im.nbytes for im in images),
                                   'reference': reference, 'last_axis': trial, 'equal': reference == trial})
        materials[material] = {'windows': [w['last_window'] for w in windows], 'samples': samples}
    controls = {}
    for label, images in controlled_cases():
        before = [digest(im) for im in images]
        base = outcome(lambda: from_product(images))
        last = outcome(lambda: evaluate(images, 'last'))
        assert before == [digest(im) for im in images]
        controls[label] = {'baseline': base, 'last_axis': last, 'equal': base == last}
    return {'materials': materials, 'numeric_controls': controls}


def linux_rss():
    fields = ('VmRSS', 'VmHWM')
    return {name: int(line.split()[1]) * 1024 for line in Path('/proc/self/status').read_text().splitlines()
            if (name := line.split(':', 1)[0]) in fields}


def worker(directory, arm):
    _, manifest = read_capture(directory)
    data = inputs(directory, manifest)
    start_memory = linux_rss()
    elapsed = []
    cpu = []
    for _ in range(SWEEPS):
        before = perf_counter_ns()
        clocks = process_time_ns()
        for images in data:
            evaluate(images, arm)
        cpu.append(process_time_ns() - clocks)
        elapsed.append(perf_counter_ns() - before)
    end_memory = linux_rss()
    # Diagnostic split is a separate pass after throughput and resource sampling.
    assemble_ns = median_ns = 0
    for images in data:
        before = perf_counter_ns()
        stack = assemble(images, arm)
        allocated = perf_counter_ns()
        np.median(stack, axis=ARM_AXIS[arm])
        median_ns += perf_counter_ns() - allocated
        assemble_ns += allocated - before
        del stack
    return {'arm': arm, 'wall_ns': elapsed, 'cpu_ns': cpu,
            'rss_before_bytes': start_memory, 'rss_after_bytes': end_memory,
            'peak_growth_bytes': end_memory['VmHWM'] - start_memory['VmHWM'],
            'peak_vs_loaded_rss_bytes': end_memory['VmHWM'] - start_memory['VmRSS'],
            'diagnostic_one_sweep_ns': {'assembly': assemble_ns, 'median': median_ns}}


def study(captured, repo):
    parity = check_parity(captured, repo)
    trials = {}
    allowed_cpu = min(os.sched_getaffinity(0))
    for material in ('M08', 'M03'):
        results = []
        for order in PAIR_ORDERS:
            all_arms = {}
            for label in order:
                arm = 'baseline' if label == 'A' else 'last'
                command = [sys.executable, '-B', __file__, 'worker', str(captured / material), arm]
                all_arms[arm] = json.loads(subprocess.check_output(
                    command, preexec_fn=lambda: os.sched_setaffinity(0, {allowed_cpu})))
            results.append({'order': order, **all_arms})
            print(material, len(results), order, [round(sum(all_arms[a]['wall_ns']) / 1e9, 3)
                                               for a in ARM_AXIS], file=sys.stderr, flush=True)
        trials[material] = results
    return {'runtime': {'python': platform.python_version(), 'numpy': np.__version__,
                        'linux': platform.release(), 'cpu': allowed_cpu,
                        'cpu_model': next(line.split(':', 1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')),
                        'cpu_max': Path('/sys/fs/cgroup/cpu.max').read_text().strip(),
                        'perf_event_paranoid': Path('/proc/sys/kernel/perf_event_paranoid').read_text().strip()},
            'parity': parity, 'trials': trials}


def summarize(record):
    receipt = {}
    for material, pairs in record['trials'].items():
        samples = record['parity']['materials'][material]['samples']
        details = []
        for row in pairs:
            # The first three sweeps form the preregistered paired metric.
            total_wall = {a: sum(row[a]['wall_ns']) / 1e6 for a in ARM_AXIS}
            details.append({'order': row['order'], 'wall_ms_per_sweep': {a: round(t / SWEEPS, 4) for a, t in total_wall.items()},
                            'wall_reduction_pct': (1 - total_wall['last'] / total_wall['baseline']) * 100,
                            'cpu_ms_per_sweep': {a: sum(row[a]['cpu_ns']) / (SWEEPS * 1e6) for a in ARM_AXIS},
                            'peak_growth_mib': {a: row[a]['peak_growth_bytes'] / 1048576 for a in ARM_AXIS},
                            'peak_vs_loaded_rss_mib': {a: row[a]['peak_vs_loaded_rss_bytes'] / 1048576 for a in ARM_AXIS},
                            'peak_absolute_mib': {a: row[a]['rss_after_bytes']['VmHWM'] / 1048576 for a in ARM_AXIS}})
        transfer_proxy = sum(record['logical_stack_bytes'] for record in samples)
        receipt[material] = {
            'sample_count': len(samples), 'neighbor_histogram': dict(Counter(str(r['shape'][0]) for r in samples)),
            'windows': len(record['parity']['materials'][material]['windows']),
            'bitwise_matches': sum(r['equal'] for r in samples),
            'sum_stack_payload_bytes': transfer_proxy,
            'minimum_logical_array_copy_reads_plus_writes_bytes_both_arms': 4 * transfer_proxy,
            'last_axis_avoided_strided_gather_scatter_proxy_bytes': 4 * transfer_proxy,
            'pairs': details,
            'median_wall_reduction_pct': statistics.median(row['wall_reduction_pct'] for row in details),
            'median_incremental_peak_rss_change_mib': statistics.median(row['peak_vs_loaded_rss_mib']['last'] - row['peak_vs_loaded_rss_mib']['baseline'] for row in details),
        }
    failed_cases = [name for name, outcome in record['parity']['numeric_controls'].items() if not outcome['equal']]
    receipt['numeric_control_count'] = len(record['parity']['numeric_controls'])
    receipt['numeric_control_mismatches'] = failed_cases
    receipt['gate'] = {
        'm08_pairs_at_least_15pct': sum(row['wall_reduction_pct'] >= 15 for row in receipt['M08']['pairs']),
        'm03_maximum_median_5pct_regression': receipt['M03']['median_wall_reduction_pct'] >= -5,
        'median_incremental_rss_increase_at_most_4_mib': all(receipt[m]['median_incremental_peak_rss_change_mib'] <= 4 for m in ('M08','M03')),
        'captured_medians_match': all(receipt[m]['bitwise_matches'] == receipt[m]['sample_count'] for m in ('M08','M03')),
        'numeric_controls_match': not failed_cases,
    }
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='mode', required=True)
    measure = subs.add_parser('study')
    measure.add_argument('capture', type=Path)
    measure.add_argument('repo', type=Path)
    single = subs.add_parser('worker')
    single.add_argument('directory', type=Path)
    single.add_argument('arm', choices=ARM_AXIS)
    summary = subs.add_parser('summary')
    summary.add_argument('raw', type=Path)
    options = parser.parse_args()
    if options.mode == 'study':
        result = study(options.capture, options.repo)
    elif options.mode == 'worker':
        result = worker(options.directory, options.arm)
    else:
        result = summarize(json.loads(options.raw.read_bytes()))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
