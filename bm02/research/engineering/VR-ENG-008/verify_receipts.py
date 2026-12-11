"""Confirm the archived summary and capture identities without loading video or running MCP."""
import argparse
import gzip
import json
from pathlib import Path

from layout import PAIR_ORDERS, SWEEPS, summarize


def read(path):
    return json.loads(path.read_bytes())


def compare_samples(raw, first_capture, second_capture):
    originals = {}
    for sample in first_capture[-1]['samples']:
        ref = originals.setdefault(sample['id'], sample)
        assert sample == ref
    regenerated = second_capture[-1]['samples']
    assert list(originals.values()) == regenerated
    assert len(regenerated) == len(raw['samples'])
    assert [w['last_window'] for w in second_capture] == raw['windows']
    assert [w['last_window'] for w in first_capture] == raw['windows']
    for manifest, measured in zip(regenerated, raw['samples'], strict=True):
        assert all(measured[k] == v for k, v in manifest.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    args = parser.parse_args()
    folder = args.results
    raw = read(folder / 'layout-raw.json')
    recorded = read(folder / 'layout-summary.json')
    assert summarize(raw) == recorded
    for material in ('M08', 'M03'):
        with gzip.open(folder / f'{material}-first-trace.jsonl.gz', 'rt', encoding='utf-8') as source:
            first = [json.loads(line) for line in source]
        second = [json.loads(line) for line in (folder / f'{material}-verified-capture.jsonl').read_text().splitlines()]
        compare_samples(raw['parity']['materials'][material], first, second)
        assert [trial['order'] for trial in raw['trials'][material]] == list(PAIR_ORDERS)
        for pair in raw['trials'][material]:
            for arm in ('baseline', 'last'):
                assert len(pair[arm]['wall_ns']) == len(pair[arm]['cpu_ns']) == SWEEPS
    originals = read(folder / 'output-checks.json')
    assert originals['isolated_foreground']['match']
    assert originals['capture_baseline_matches_archived_baseline']['M03']['count'] == 11
    assert originals['capture_baseline_matches_archived_baseline']['M08']['past_errors'] == [87, 89]
    assert recorded['gate']['m08_pairs_at_least_15pct'] == 0
    print('Verified all 12 measurements, both independently captured input manifests, and archived semantic checks.')


if __name__ == '__main__':
    main()
