"""Expose only canonical analysis hashes and timing / clock records."""
from pathlib import Path
import sys,json
from hashlib import sha256
work,out=map(Path,sys.argv[1:])
(out/'reference').mkdir(exist_ok=True)
for file in (work/'witness').glob('*.json'):
    costs=json.loads(file.read_bytes())
    data=(work/'witness'/costs['sha256']).read_bytes()
    assert sha256(data[32:]).digest()==data[:32] and data[:32].hex()==costs['index_digest']
    index=json.loads(data[32:])
    index['types']=list(index['types'])  # one I/P/B entry per presented frame
    (out/'reference'/file.name).write_text(json.dumps(dict(costs=costs,index=index),separators=(',',':'))+'\n')
