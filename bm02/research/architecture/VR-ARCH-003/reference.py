"""Explicit engineering reference pass. Never called from a query."""
from pathlib import Path
from hashlib import sha256
import json,subprocess,time,resource,sys,shutil,re,tempfile

def file_id(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def run(p):
    start=time.monotonic_ns()
    cpu=time.process_time()
    def children():
        r=resource.getrusage(resource.RUSAGE_CHILDREN)
        return r.ru_utime+r.ru_stime
    before=children()
    sha=file_id(p)
    md=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_frames','-show_streams','-show_entries',
        'frame=pts,key_frame,pict_type:stream=time_base,width,height,codec_name','-of','json',str(p)]))
    frames=md['frames']
    stream=md['streams'][0]
    tb=stream['time_base']
    pts=[f['pts'] for f in frames]
    assert all(b>a for a,b in zip(pts,pts[1:]))
    h=max(8,round(stream['height']*320/stream['width']))
    hashes=[]
    probe=time.monotonic_ns()
    with tempfile.TemporaryFile() as log:
        args=['ffmpeg','-hide_banner','-nostats','-xerror','-threads','1','-filter_threads','1','-noautorotate',
              '-copyts','-i',str(p),'-map','0:v:0','-vf',f'scale=320:{h},format=rgb24,showinfo=checksum=0',
              '-fps_mode','passthrough','-f','rawvideo','-']
        with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=log) as proc:
            for i in range(len(frames)):
                pix=proc.stdout.read(320*h*3)
                assert len(pix)==320*h*3
                hashes.append(sha256(pix).hexdigest())
            assert not proc.stdout.read(1) and proc.wait()==0
        log.seek(0)
        diag=log.read().decode(errors='replace')
        assert re.findall(r'config in time_base: (\d+/\d+)',diag)==[tb]
        assert [int(x) for x in re.findall(r' n:\s*\d+ pts:\s*(-?\d+)',diag)]==pts
    index=dict(schema='sequential-rgb-v1',source=sha,time_base=tb,size=[320,h],pts=pts,
               keys=[i for i,f in enumerate(frames) if f['key_frame']],
               types=''.join(f['pict_type'] for f in frames),codec=stream['codec_name'],
               version=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0],
               decoder=file_id(shutil.which('ffmpeg')),format='rgb24',rgb=hashes)
    body=json.dumps(index,separators=(',',':')).encode()
    (Path('witness')/sha).write_bytes(sha256(body).digest()+body)
    end=time.monotonic_ns()
    stats=dict(probe_sha_ns=probe-start,canonical_ns=end-probe,wall_ns=end-start,
               cpu_s=time.process_time()-cpu+children()-before,bytes=len(body)+32,frames=len(pts),sha256=sha,
               index_digest=sha256(body).hexdigest(),key_count=len(index['keys']))
    if p.with_suffix('.args').exists():
        stats['encoder_args']=json.loads(p.with_suffix('.args').read_bytes())
    return stats


Path('witness').mkdir(exist_ok=True)
for name in sys.argv[1:]:
    stats=run(Path(name+'.mp4'))
    Path('witness',name+'.json').write_text(json.dumps(stats))
    print(name,stats['frames'],stats['wall_ns'],flush=True)
