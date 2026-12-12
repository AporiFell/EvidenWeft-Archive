"""Isolate startup and first-frame cost proxies. No catalogue work."""
from pathlib import Path
import subprocess,time,json
results={}
for name in ['M08','Short','VFR']:
    file=Path(name+'.mp4')
    rows=[]
    for i in range(3):
        for count in ([0,1] if i!=1 else [1,0]):
            start=time.monotonic_ns()
            cmd=['ffmpeg','-v','error','-threads','1','-filter_threads','1','-noautorotate','-i',str(file),
                 '-map','0:v:0','-vf','scale=320:180,format=rgb24','-fps_mode','passthrough',
                 '-frames:v',str(count),'-f','rawvideo','-']
            proc=subprocess.Popen(cmd,stdout=subprocess.PIPE)
            launched=time.monotonic_ns()
            output=proc.stdout.read(320*180*3)
            first=time.monotonic_ns()
            assert len(output)==count*320*180*3 and proc.wait()==0
            rows.append(dict(rep=i,outputs=count,spawn_ns=launched-start,first_or_eof_ns=first-start,
                             total_ns=time.monotonic_ns()-start))
    results[name]=rows
print(json.dumps(results,indent=2))
