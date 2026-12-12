"""Supplementary semantic replay, with no session IDs or raw arguments published."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from history import G


def stable(row):
    keys = ('event','name','error','error_text','images','demand','native','hit','dims',
            'candidate_count','bounds','roi','unknown_hash','canonical_candidates','catalogues',
            'semantic','motion_equal','independent_source')
    result = {k:row[k] for k in keys if k in row}
    result['original_pts'] = [int(p) for p,_ in row['evidence']]
    return result


def verify(receipts, baseline):
    previous = json.loads((G/'VR-ENG-001/results/u3b.json').read_bytes())
    differences = []
    for r, cp, ref in zip(receipts,baseline,previous,strict=True):
        # Same absolute source across both arms. Include all hashes in this comparison.
        assert r['checked'] == cp['checked'], (r['checked']['event'],[k for k in cp['checked']
                                                    if r['checked'].get(k)!=cp['checked'][k]])
        expected = stable(ref)
        diff = {k for k in expected if cp['checked'].get(k)!=expected[k]}
        assert diff <= {'catalogues'}, (cp['checked']['event'],diff)
        if diff:
            differences.append(cp['checked']['event'])
    history = [r['checked'] for r in receipts if isinstance(r['checked']['event'],int)]
    return dict(historical_calls=len(history), same_path_all_fields_equal=True,
                prior_catalogue_digest_differences=differences,attachments=sum(len(r['images']) for r in history),
                errors=[r['event'] for r in history if r['error']],
                original_rgb_checked=len(receipts[-1]['checked']['independent_source']),
                additional_controls=len(receipts)-len(history))


if __name__ == '__main__':
    work, dest = map(Path,sys.argv[1:3])
    arm = sys.argv[3]
    with TemporaryDirectory() as tmp:
        raw = Path(tmp)/'raw.json'
        subprocess.run([work/'.venv/bin/python','-B',G/'VR-ENG-001/measure.py','--archive',work/'inputs',
                        '--plugin',work/'visureach/video_observer_offline060','--ew',work/('ew-'+arm),
                        '--pl',work/'pl','--python',work/'.venv/bin/python','--media',work/'M08.mp4',
                        '--receipts',work/'receipts-t08.json','--round','3','--unprofiled','--out',raw],check=True)
        rows = [dict(checked=stable(row),cost={k:row[k] for k in
                     ('wall_s','cpu_s','peak_tree_rss_bytes','rss_samples','cache_by_area') if k in row})
                for row in json.loads(raw.read_bytes())]
        dest.write_text(json.dumps(rows,indent=2)+'\n')
