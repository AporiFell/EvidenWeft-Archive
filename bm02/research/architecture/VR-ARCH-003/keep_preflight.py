"""Keep rejected preflight runs separate. No changes to any measured field."""
from pathlib import Path
import json,gzip
for tag in ('M08-D','Short-D','islands-G','islands-D','Long-D','VFR-D'):
    old=Path('results',tag+'-1.json.gz')
    if not old.exists():
        continue
    new=tag+'-preflight'
    data=json.load(gzip.open(old))
    assert data['tag']==tag+'-1'
    data['tag']=new
    Path('results',new+'.json.gz').write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
    Path(tag+'-1-audit.gz').rename(new+'-audit.gz')
    old.rename(Path(tag+'-1.raw-preflight.gz'))
