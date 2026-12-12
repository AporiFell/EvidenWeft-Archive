"""Compact tabulation. No pooling across controls, repeats or additional traces."""
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_bytes())['trajectories']
traces = ['M08','M03','M02','M05']
summary = {}
for arm in 'AIPC':
    rows = [data[m+'-'+arm] for m in traces]
    summary[arm] = {k:round((max if k=='rss' else sum)(r[k] for r in rows),5) for k in rows[0]}
print(json.dumps(summary,indent=2))
