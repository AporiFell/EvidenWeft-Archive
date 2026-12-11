"""Verify T11 public limits and Linux mechanism trial receipts, including fallback."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

SESSION = re.compile(r'\b(?:ev-[a-f0-9]{12}|task-[0-9a-z]+-[0-9a-z]+)\b')


def read(path):
    return json.loads(path.read_bytes())


def normalize(doc):
    handles = {}
    semantic = []
    for row in doc['rows']:
        text = SESSION.sub(lambda m: handles.setdefault(m[0], f'<{m[0].split("-")[0]}:{len(handles)}>'), row['normalized_response'])
        semantic.append({k: row[k] for k in ('event','name','arguments_sha256','error','images_sha256','image_bytes')} | {'normalized_response': text})
    return semantic


def pairing(base, probe):
    assert base['source_sha256'] == probe['source_sha256']
    assert base['run_id'] == probe['run_id']
    assert base['first_delivery'] == probe['first_delivery']
    comparable = normalize(base), normalize(probe)
    for a, b in zip(*comparable, strict=True):
        assert a == b, (a['event'], a['name'], a['normalized_response'][:80], b['normalized_response'][:80])
    assert base['verified_originals'] == probe['verified_originals']
    assert base['first_usable_and_verified_share_single_tool_result'] and probe['first_usable_and_verified_share_single_tool_result']
    return sha256(json.dumps(comparable[0], ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def first_prefix(case):
    end = next(i for i, row in enumerate(case['rows']) if row['event'] == case['first_delivery']) + 1
    return case['rows'][:end]


def metrics(case):
    rows = first_prefix(case)
    tail = rows[-1]
    native = [child for child in tail['child_spawns'] if child['kind'].startswith('native_')]
    query = next((json.loads(row['normalized_response']) for row in case['rows'] if row['name'] == 'observation_query'), None)
    return {'prefix_wall_s': sum(row['wall_s'] for row in rows), 'MCP_initialize_wall_s': case['MCP_initialize_wall_s'],
            'prefix_cpu_s': sum(row['cpu_s'] for row in rows), 'prefix_peak_rss_bytes': max(row['peak_tree_rss_bytes'] for row in rows),
            'first_delivery_wall_s': tail['wall_s'], 'first_delivery_cpu_s': tail['cpu_s'], 'first_delivery_peak_rss_bytes': tail['peak_tree_rss_bytes'],
            'native_child_count': len(native), 'successful_native_child_count': sum(c['code']==0 for c in native),
            'native_child_wall_s': sum(c['elapsed_ns'] for c in native)/1e9,
            'first_delivery_images': len(tail['images_sha256']), 'first_delivery_image_bytes': sum(tail['image_bytes']),
            'total_verified_images': sum(len(r['frames']) for r in case['verified_originals']),
            'total_image_bytes': sum(sum(row['image_bytes']) for row in case['rows']),
            'strict_rejection_preserved': any(row['event'] == 'strict-invalid-pts' and row['error'] for row in case['rows']),
            'query_total_candidates': query['candidates']['total_matching'] if query else None,
            'query_ordered_pts': [item['pts'] for item in query['candidates']['items']] if query else None}


def compare(base, probe):
    parity = pairing(base, probe)
    left, right = metrics(base), metrics(probe)
    saved = left['prefix_wall_s'] - right['prefix_wall_s']
    return {'baseline': left, 'candidate': right, 'prefix_seconds_reduced': saved,
            'prefix_reduction_pct': 100 * saved / left['prefix_wall_s'], 'semantic_sha256': parity}


def summary(directory):
    def receipt(name):
        return read(directory / f'{name}.json')

    screens = [metrics(receipt(f'T12-screen-{rep}')) for rep in (1, 2)]
    assert all(m['native_child_count'] == 8 and m['native_child_wall_s'] >= 0.75
               and m['native_child_wall_s'] / m['prefix_wall_s'] >= 0.25 for m in screens)
    outputs = {label: compare(receipt(f'T12-baseline-{label}'), receipt(f'T12-candidate-{label}')) for label in ('ab','ba')}
    for result in outputs.values():
        assert result['prefix_seconds_reduced'] >= 0.5 and result['prefix_reduction_pct'] >= 20
        assert result['baseline']['native_child_count'] == 8 and result['candidate']['native_child_count'] == 1
        assert result['baseline']['first_delivery_images'] == result['candidate']['first_delivery_images'] == 8
        assert result['baseline']['query_total_candidates'] == 4
        assert result['baseline']['strict_rejection_preserved'] and result['candidate']['strict_rejection_preserved']
    alternative = compare(receipt('T03-baseline'), receipt('T03-candidate'))
    assert alternative['baseline']['query_total_candidates'] == alternative['candidate']['query_total_candidates'] > 0
    assert alternative['baseline']['native_child_count'] == 3 and alternative['candidate']['native_child_count'] == 1
    untraced = compare(receipt('T12-untraced-baseline'), receipt('T12-untraced-candidate'))
    assert untraced['candidate']['prefix_wall_s'] < untraced['baseline']['prefix_wall_s']
    fallback = receipt('T12-fallback')
    parity = pairing(receipt('T12-baseline-ab'), fallback)
    failure = next(child for row in fallback['rows'] for child in row['child_spawns'] if child['injected_failure'])
    fallback_stats = metrics(fallback)
    assert failure['code'] == 47 and failure['kind'] == 'native_batch' and fallback_stats['successful_native_child_count'] == 8
    return {'pre_candidate_screening': screens, 'T12_two_reverse_order_pairs': outputs,
            'T03_secondary_M02': alternative, 'T12_untraced_direction_check': untraced,
            'T12_fallback': {'injected_child': failure, 'parity_sha256': parity, 'timing_not_in_acceptance': fallback_stats},
            'product_mechanism_classification': 'VERIFIED_IMPROVEMENT', 'T11_original_hypothesis_classification': 'INCONCLUSIVE'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    print(json.dumps(summary(parser.parse_args().results), indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
