"""Verify the archived summary and capture/graph identities without rerunning MCP."""
from argparse import ArgumentParser
import gzip
import json
from pathlib import Path

from measure import BOUND_ORDERS, ORDERS, digest, read, summarize


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    args = parser.parse_args()
    folder = args.results
    raw = read(folder/'graph-raw.json')
    summary = read(folder/'graph-summary.json')
    assert summarize(raw) == summary
    for media, sizes in (('M08',(8,2400,19040)),('M03',(1,700,5580))):
        with gzip.open(folder/f'{media}-capture.jsonl.gz','rt',encoding='utf-8') as source:
            capture = [json.loads(line) for line in source]
        item = raw['materials'][media]
        assert len(capture) == sizes[0]
        assert sum(len(window['nodes']) for window in capture) == sizes[1]
        assert sum(len(window['edges']) for window in capture) == sizes[2]
        assert [(len(w['nodes']),len(w['edges'])) for w in capture] == [(w['frames'],w['edges']) for w in item['decisions']]
        for window, decision in zip(capture,item['decisions'],strict=True):
            assert digest(window['nodes']) == decision['node_key_sha256']
            assert digest([edge[:5] for edge in window['edges']]) == decision['ordered_edge_sha256']
            assert decision['foreground_sha256'] == window['foreground_sha256']
            assert all(v['misses']+v['hits'] == 2*decision['edges'] for v in decision['variants'].values())
        assert [tuple(p['order']) for p in item['pairs']] == list(ORDERS)
        for rounds in item['ceiling'].values():
            assert [tuple(p['order']) for p in rounds] == list(BOUND_ORDERS)
    proof = read(folder/'capture-check.json')
    assert proof['M08']['frozen_product_parity'] and proof['M08']['native_images']==20
    assert proof['M08']['historical_errors'] == [87,89]
    assert proof['M03']['count']==11 and proof['M03']['keywords_and_evidence_parity']
    controls = read(folder/'controls.json')
    assert controls['direction_count']==10 and controls['shared_array_hashes_unchanged']
    assert controls['raw_cast_inputs_modified_by_native_with_taper']==[True,True]
    assert not summary['variants_clearing_screen']
    print('Verified the frozen capture identities, 24,620 directed edge records, graph comparisons, and evidence.')


if __name__=='__main__':
    main()
