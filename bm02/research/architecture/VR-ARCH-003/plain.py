"""Repeat exact MCP queries without the Python site hook, FFREPORT or debug_ts."""
from pathlib import Path
import sys,os,json,gzip,tempfile
study=Path(__file__).resolve().parent
sys.path.insert(0,str(study))
dest=Path(sys.argv.pop(1))
import run

os.environ.pop('FFREPORT',None)
folder=Path.cwd()
os.environ.pop('VR2_PROBE',None)
output=dest/'PLAIN.json'
summary=json.loads(output.read_bytes()) if output.exists() else {}
order=['M08-E-plain','M08-B-plain','M08-C-plain','Short-E-plain','Short-B-plain','Short-C-plain']
for rep,arms in [(2,'CBE'),(3,'BEC')]:
    for name in (['Short','M08'] if rep==2 else ['M08','Short']):
        order.extend(f'{name}-{arm}-{rep}-plain' for arm in arms)
for tag in order:
    if tag in summary:
        continue
    with tempfile.TemporaryDirectory() as tmp:
        from unittest.mock import patch
        with patch.object(run,'here',Path(tmp)):
            run.run(tag,Path(tmp))
    data=json.load(gzip.open(folder/'results'/(tag+'.json.gz')))
    gold=json.loads((dest/'raw'/(tag.split('-')[0]+'-B-1.json')).read_bytes())
    assert data['rgb']==gold['rgb'] and data['png']==gold['png']
    rows=[]
    for r,b in zip(data['calls'],gold['calls'],strict=True):
        for key in ['query_digest','catalog','images','event','pts','failed','unknown','hit']:
            assert r.get(key)==b.get(key)
        rows.append({k:v for k,v in r.items() if k in ['event','wall_s','cpu_s','peak_tree_rss_bytes','query_digest','catalog','images']})
    summary[tag]=dict(rows=rows,wall=sum(r['wall_s'] for r in rows),cpu=sum(r['cpu_s'] for r in rows),
                      peak=max(r['peak_tree_rss_bytes'] for r in rows))
    (folder/'results'/(tag+'.json.gz')).rename(folder/(tag+'.json.gz'))
    output.write_text(json.dumps(summary,indent=2)+'\n')
