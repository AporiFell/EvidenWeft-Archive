"""Two independent bitstreams from one deterministic generator. No external inputs."""
import subprocess
from pathlib import Path
import json

for name, key in [('Short',24),('Long',360)]:
    cmd = ['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=480x270:rate=25:duration=35.2',
           '-vf',"settb=1/1000,setpts='80*N+13*eq(mod(N,5),1)-17*eq(mod(N,7),4)'",
           '-fps_mode','vfr','-enc_time_base','1:1000','-video_track_timescale','1000',
           '-c:v','libx264','-pix_fmt','yuv420p','-crf','22','-threads','1','-g',str(key),
           '-keyint_min',str(key),'-sc_threshold','0','-bf','3','-x264-params','open-gop=0:b-adapt=0',name+'.mp4']
    subprocess.run(cmd,check=True)
    Path(name+'.args').write_text(json.dumps(cmd))
