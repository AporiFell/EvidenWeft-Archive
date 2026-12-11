"""Extract frozen T11 milestones while retaining absent timestamp and attachment joins."""
import argparse
from pathlib import Path
import json


def load(directory, name):
    return json.loads((directory / name).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    d = args.directory
    full = load(d, 'bm02_08_18_receipts_sanitized.json')['runs']
    timing = {v['run_id']: v for v in load(d, 'TIMING.json')['timings']}
    provenance = load(d, 'FRAME_PROVENANCE.json')['runs']
    pareto = {v['run_id']: v for v in load(d, 'PARETO_DIAGNOSTICS.json')['rows']}
    lock = load(d, 'EXPERIMENT_LOCK.json')
    product_lock = {k: v for k, v in lock['products']['C'].items() if k.endswith('_commit')}
    notes = []
    for run in full:
        if not run['task_id'].startswith('T11') or run['condition'] != 'C':
            continue
        ident = run['run_id']
        time, summary, refs = timing[ident], pareto[ident], provenance[ident]
        assert run['wall_seconds'] == time['wall_seconds'] == summary['wall_seconds']
        assert run['tool_execution_seconds'] == time['tool_exec_wall_union_s'] == summary['tool_wall_union_s']
        assert run['model_wait_seconds'] == time['model_wait_seconds'] == summary['model_wait_seconds']
        images = run['images']
        first_image = min(x['event_index'] for x in images)
        group = [x for x in images if x['event_index'] == first_image]
        prefix = [call for call in run['calls'] if call['event_index'] < first_image]
        image_call = prefix[-1]
        assert image_call['name'] == group[0]['tool'] in ('source_resample', 'delivery_request')
        assert image_call['event_index'] + 1 == first_image
        assert all([image['width'], image['height']] == [lock['media']['width'], lock['media']['height']] for image in group)
        assert all('sha256' not in image and 'attachment' not in image for image in group)
        index0 = [m for m in refs['matches'] if m['resolved'] and m['matched_source_frame'] == 0]
        assert index0 and index0[0]['matched_pts_ms'] == 0
        exact_requested_pts = [int(key.split(':')[2]) for key in image_call['arguments'].get('frame_ids', [])]
        notes.append({'run_id': ident, 'round': run['round'], 'init': {'recorded_started_at': run['started_at'],
                      'startup_to_first_model_segment_s': time['startup_overhead_s'], 'video_bind_event': prefix[0]['event_index'],
                      'video_bind_wall_s': None}, 'before_image_order': [{'event': c['event_index'], 'tool': c['name']} for c in prefix],
                      'first_usable_visual_result': {'call_event': image_call['event_index'], 'result_event': first_image,
                         'tool': image_call['name'], 'elapsed_s': run['first_image_delivery_latency_s'],
                         'native_sized_images': len(group), 'encoded_image_bytes': sum(x['bytes'] for x in group),
                         'call_wall_s': None}, 'first_verified_original': {
                         'exact_native_requested_pts': exact_requested_pts or None,
                         'archive_has_matched_first_source_ordinal': index0[0], 'locked_first_source_pts': lock['media']['first_pts'],
                         'image_receipt_to_match_key_published': False, 'independently_joinable_first_event': None,
                         'independently_joinable_elapsed_s': None},
                      'first_visual_to_first_independently_joinable_original_s': None,
                      'final': {'last_tool_call_event': run['calls'][-1]['event_index'], 'answer_sha256': run['answer_sha256'],
                                'answer_utf8_bytes': run['answer_bytes'], 'answer_event_and_elapsed_s': None,
                                'recorded_finished_at': run['finished_at'], 'run_wall_s': run['wall_seconds'], 'stop': run['stop']},
                      'whole_run_seconds': {key: time[key] for key in ('startup_overhead_s','model_wait_seconds','tool_exec_wall_union_s','tool_exec_cumulative_s','parallel_tool_overlap_s','phase_overlap_s','tail_s','unaccounted_s')},
                      'model_and_tool_time_inside_first_image_window': None,
                      'all_images': {'count': run['image_attachment_count'], 'tool_errors': run['tool_errors'],
                                     'archive_matched_unique_count': refs['resolved_matches'], 'archive_unresolved_unique': refs['unresolved']}})
    assert [x['round'] for x in notes] == [1, 2, 3]
    print(json.dumps({'product_lock': product_lock, 'm09': {k: lock['media'][k] for k in ('sha256','width','height','time_base','first_pts','binary_published')},
                      'runs': notes}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
