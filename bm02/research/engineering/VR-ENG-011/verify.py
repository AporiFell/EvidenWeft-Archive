"""Verify the T02 evidence, performance gates, and successful-but-incomplete batch fallback."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'VR-ENG-010'))
from verify import first_prefix, metrics, normalize  # Reuse frozen receipt handling from VR-ENG-010.

BASE = '6466eebe6b618598b6e1a8c33a34f2d33ed62dbe'
CANDIDATE = '25dc37a4e5670a0a7aab87b60cc8d3e4c93e6244'
SPARSE = [0, 3320, 6600, 9920, 13200, 16520, 20640, 23960]


def load(path):
    return json.loads(path.read_bytes())


def evidence(case):
    return [frame['pts'] for event in case['verified_originals'] for frame in event['frames']]


def semantic_match(baseline, candidate):
    a, b = normalize(baseline), normalize(candidate)
    if a != b or baseline['verified_originals'] != candidate['verified_originals']:
        return None
    if any(not case['first_usable_and_verified_share_single_tool_result'] for case in (baseline, candidate)):
        return None
    return sha256(json.dumps(a, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def pair(baseline, candidate, expected):
    assert (baseline['product_revision'], candidate['product_revision']) == (BASE, CANDIDATE)
    a, b = metrics(baseline), metrics(candidate)
    same = semantic_match(baseline, candidate)
    proofs = evidence(baseline), evidence(candidate)
    delta = a['prefix_wall_s'] - b['prefix_wall_s']
    drop_pct = 100 * delta / a['prefix_wall_s']
    delay = b['first_delivery_wall_s'] - a['first_delivery_wall_s']
    delay_pct = 100 * delay / a['first_delivery_wall_s']
    return {'baseline': a, 'candidate': b, 'first_verified_pts': proofs, 'semantic_sha256': same,
            'evidence_and_errors_match': bool(same) and all(pts == expected for pts in proofs)
            and a['strict_rejection_preserved'] and b['strict_rejection_preserved'],
            'prefix_saved_s': delta, 'prefix_reduction_pct': drop_pct,
            'first_delivery_delay_s': delay, 'first_delivery_delay_pct': delay_pct,
            'single_pair_regression': delay >= 0.10 and delay_pct >= 15,
            'historical_pair_gain': delta >= 0.50 and drop_pct >= 20}


def summarize(folder):
    def read(name):
        return load(folder / f'{name}.json')

    results = {}
    for mode, expected in (('historical', SPARSE), ('single', SPARSE[-1:])):
        results[mode] = {}
        for order in ('ab','ba'):
            b, c = (read(f'{mode}-{arm}-{order}') for arm in ('baseline', 'candidate'))
            found = pair(b, c, expected)
            found['decoder_counts_match'] = (found['baseline']['native_child_count'] == len(expected)
                                             and found['candidate']['native_child_count'] == 1)
            results[mode][order] = found
    baseline, partial = read('historical-baseline-ab'), read('partial-candidate')
    children = [c for c in first_prefix(partial)[-1]['child_spawns'] if c['kind'].startswith('native_')]
    batches = [c for c in children if c['kind'] == 'native_batch']
    singles = [c for c in children if c['kind'] == 'native_single']
    source_indices = [r['source_frame'] for r in baseline['verified_originals'][0]['frames']]
    omission = batches[0]['omission'] if len(batches) == 1 else None
    partial_semantics = semantic_match(baseline, partial)
    successful_serial = [r['indices'][0] for r in singles if r['code'] == 0 and len(r['indices']) == 1]
    valid_injection = (bool(omission) and batches[0]['code'] == 0 and len(omission['before']) == 8
                       and len(omission['after']) == 7 and omission['removed'] == '7.png'
                       and set(omission['before']) - set(omission['after']) == {'7.png'})
    partial_passes = (valid_injection and partial_semantics is not None and children[0] == batches[0]
                      and successful_serial == source_indices and partial['native_staging_after'] == [])
    results['partial'] = {'pass': partial_passes, 'batch': batches, 'single_frame_ffmpeg_indices': successful_serial,
                          'evidence_sha256': partial_semantics, 'staging_left_after_response': partial['native_staging_after'],
                          'metrics_not_in_performance_gate': metrics(partial)}
    suites = [*results['historical'].values(), *results['single'].values()]
    all_semantics = all(x['evidence_and_errors_match'] and x['decoder_counts_match'] for x in suites)
    repeated_regression = all(x['single_pair_regression'] for x in results['single'].values())
    gains = all(x['historical_pair_gain'] for x in results['historical'].values())
    results['acceptance'] = {'paired_semantics_and_decoder_counts': all_semantics,
                             'partial_success_fallback': partial_passes,
                             'repeated_single_frame_regression': repeated_regression,
                             'both_sparse_pairs_meet_gain_gate': gains}
    if not all_semantics or not partial_passes or repeated_regression:
        results['classification'] = 'NEGATIVE_RESULT'
    elif gains:
        results['classification'] = 'VERIFIED_IMPROVEMENT'
    else:
        results['classification'] = 'VERIFIED_TRADEOFF'
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    print(json.dumps(summarize(parser.parse_args().results), indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
