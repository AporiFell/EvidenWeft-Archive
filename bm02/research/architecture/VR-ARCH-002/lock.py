"""Source, asset, software and executable identities. No local paths in the output."""
from pathlib import Path
from hashlib import sha256
import platform
import json
from subprocess import check_output
import numpy as np
import cv2
import PIL

here = Path(__file__).resolve().parent
old = here.parent/'VR-ARCH-001'
initial = json.loads((old/'results/provenance.json').read_bytes())
pins = {k:v for k,v in initial['pins'].items() if k!='ew-parallel'}
pins.update({'ew-next':'78c21166674128ca5d9b1c87dcd252bb6d145abd',
             'ew-j':'74c79805fd412b63a7140324dba690de023f4e36'})
def cmd(*args):
    return check_output(args,text=True).strip()


trees = {}
for repo,ref in pins.items():
    assert cmd('git','-C',repo,'rev-parse','HEAD')==ref
    assert not cmd('git','-C',repo,'status','--porcelain','--untracked-files=no')
    trees[repo] = cmd('git','-C',repo,'rev-parse','HEAD^{tree}')
assets = {p:sha256(Path(p).read_bytes()).hexdigest() for p in [*initial['assets'],'VFR.mp4']}
assert initial['assets'].items()<=assets.items()
prior = '71dd60a521e534d551cca5bdb93faa6f8d0d5301'
for p in ('spans.py','history.py','carrier.py','results/M03-cp.json','results/closure.json'):
    path = old/p
    assert path.read_bytes()==check_output(['git','-C',old,'show',prior+':bm02/research/architecture/VR-ARCH-001/'+p])
print(json.dumps(dict(pins=pins,trees=trees,assets=assets,
    archive_base=prior,media_commit='e78cdabf09af45101ff4cc1f4b5b4337db8edf12',
    design='8c30eb371007443812ec0321514563e307723a00',followup='5ae119569e74e24dc2babf3e136b51172bd6762d',
    runtime=cmd('uname','-srmo'),python=platform.python_version(),node=cmd('node','-v'),
    numpy=np.__version__,cv2=cv2.__version__,pillow=PIL.__version__,
    ffmpeg=cmd('ffmpeg','-version').splitlines()[0],ffprobe=cmd('ffprobe','-version').splitlines()[0],
    cpu=next(l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines()
             if l.startswith('model name')),
    limits={k:Path('/sys/fs/cgroup',k).read_text().strip() for k in ('cpu.max','memory.max')}),
    indent=2,sort_keys=True))
