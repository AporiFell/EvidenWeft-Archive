"""Prepare publishable measurements and verify full catalogue digests locally."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


folder = Path(sys.argv[1])
out = Path(sys.argv[2])
for path in sorted(folder.glob('results/*.json.gz')):
    value = json.load(gzip.open(path))
    docs = iter(json.load(gzip.open(folder/(value['tag']+'-audit.gz'))))
    for r in value['calls']:
        if 'query_digest' in r:
            assert digest(next(docs)) == r['query_digest']
        if 'catalog' not in r:
            continue
        doc = next(docs)
        assert digest(doc) == r['catalog']
        r['roles'] = [[f['pts'],[[q['dimension_id'],q['role']] for q in f['nominations']]] for f in doc['frames']]
        if 'receipt' in r:
            roots = {qroot for f in doc['frames'] for q in f['nominations'] for qroot in q['evidence_root_ids']}
            assert all(set(w['roots'])<=roots for w in r['receipt']['windows'])
    assert next(docs,None) is None
    (out/path.stem).write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n')
