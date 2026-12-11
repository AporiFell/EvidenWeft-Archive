"""A deterministic engineering control with two textual-free abrupt visual cuts."""
from pathlib import Path
import subprocess
import sys

import numpy as np

rng=np.random.default_rng(71025)
width,height=320,180
parts=[]
for low,high in ((8,145),(125,249),(30,200)):
    tiles=rng.integers(low,high,size=(height//4,width//4),dtype=np.uint8)
    expanded=np.repeat(np.repeat(tiles,4,axis=0),4,axis=1)
    rgb=np.repeat(expanded[:,:,None],3,axis=2)
    parts.append(rgb.tobytes()*12)
subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-f","rawvideo",
                "-pixel_format","rgb24","-video_size",f"{width}x{height}","-framerate","10",
                "-i","pipe:0","-c:v","ffv1",str(Path(sys.argv[1]))],input=b"".join(parts),check=True)
