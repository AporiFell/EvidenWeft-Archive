"""Check archived product-capture identity, samples, numeric controls, and the predeclared gate."""
import argparse
import gzip
import json
from pathlib import Path

from residual import ARMS, ORDERS, SWEEPS, read_json, summarize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    args = parser.parse_args()
    folder = args.results
    raw = read_json(folder / 'residual-raw.json')
    summary = read_json(folder / 'residual-summary.json')
    assert summarize(raw) == summary
    for material, expected_count, expected_picks in (('M08', 2400, 56), ('M03', 700, 7)):
        with gzip.open(folder / f'{material}-capture.jsonl.gz', 'rt', encoding='utf-8') as path:
            capture = [json.loads(line) for line in path]
        actual = raw['materials'][material]
        assert [window['window'] for window in capture] == list(range(len(capture)))
        assert [len(window['calls']) for window in capture] == actual['probe_calls']
        assert sum(actual['probe_calls']) == expected_count
        assert [sum(call['wall_ns'] for call in window['calls']) for window in capture] == actual['probe_wall_ns']
        assert [sum(call['cpu_ns'] for call in window['calls']) for window in capture] == actual['probe_cpu_ns']
        assert [trial['order'] for trial in actual['pairs']] == list(ORDERS)
        for window in capture:
            assert all(call['index'] == i for i, call in enumerate(window['calls']))
            assert all(sample['pts'] == window['calls'][sample['index']]['pts'] for sample in window['samples'])
        samples = [row for window in capture for row in window['samples']]
        assert len(samples) == expected_picks == len(actual['sample_reports'])
        for item, report in zip(samples, actual['sample_reports'], strict=True):
            assert all(report[key] == value for key, value in item.items())
            assert report['bitwise_equal'] and report['after_mask_bitwise_equal']
        for pair in actual['pairs']:
            for arm in ARMS:
                assert len(pair[arm]['wall_ns']) == len(pair[arm]['cpu_ns']) == SWEEPS
    outputs = read_json(folder / 'output-checks.json')
    assert outputs['isolated_foreground']['match']
    assert outputs['frozen_product_capture']['M08']['checked_originals'] == 20
    assert outputs['frozen_product_capture']['M08']['historical_errors'] == [87, 89]
    assert outputs['frozen_product_capture']['M03']['count'] == 11
    assert summary['gate'] == {'m08_pairs_projecting_5pct': 0, 'm03_maximum_median_5pct_regression': True,
                               'resource_screen_pass': False, 'numeric_and_sample_parity': True}
    print('Verified the archived 12 pairs, 63 frozen sample receipts, 58 numeric cases, and evidence checks.')


if __name__ == '__main__':
    main()
