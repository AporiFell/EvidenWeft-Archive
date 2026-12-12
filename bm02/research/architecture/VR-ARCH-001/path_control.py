"""Demonstrate the path sensitivity in the historical catalogue hash on two identical sources."""
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

work, out = map(Path,sys.argv[1:3])
sys.path[:0] = [str(work/'ew-baseline'),str(work/'inputs/bm01/research/isi-02/tools')]
import telemetry
from evidenweft_runtime.clock import probe_source
from evidenweft_runtime.indexing import index_demand_source

records = []
with TemporaryDirectory() as folder:
    for stem in ('a','b'):
        source = Path(folder)/(stem+'.mp4')
        shutil.copyfile(work/'M08.mp4',source)
        binding = probe_source(source)
        dest = Path(folder)/stem
        index_demand_source(source,dest,runtime_root=work/'visureach/video_observer_offline060',
                            source_binding=binding,dimensions=['D6'])
        rows = json.loads((dest/'catalog.json').read_bytes())['frames']
        assert rows
        for row in rows:
            for key in ('full_resolution_reference','source_image'):
                assert row[key]['source_path']==str(source)
            row['full_resolution_reference']['source_path']='<locked-M08>'
        historical = telemetry.digest(rows)
        for row in rows:
            row['source_image']['source_path']='<locked-M08>'
        records.append(dict(source_sha256=binding[0]['sha256'],frames=len(rows),
                            historical_rule=historical, both_paths=telemetry.digest(rows)))
assert records[0]['source_sha256']==records[1]['source_sha256']
assert records[0]['historical_rule']!=records[1]['historical_rule']
assert records[0]['both_paths']==records[1]['both_paths']
(out/'path-control.json').write_text(json.dumps(records,indent=2)+'\n')
