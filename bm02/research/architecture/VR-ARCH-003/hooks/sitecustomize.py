"""Experiment worker only. Same probe in all arms. No mutation of media or measured values."""
import os
import sys

if os.environ.get("VR2_PROBE") and sys.argv[0].endswith("ic01_bridge.py"):
    import atexit
    from hashlib import sha256
    from collections import Counter
    from importlib.machinery import PathFinder
    import json
    from pathlib import Path
    import subprocess
    import time

    root = Path(os.environ["VR2_PROBE"])
    counts = Counter()
    sessions = []
    info = {"operation":sys.argv[1], "reads":[], "counters":counts,"sessions":sessions}
    pid = str(os.getpid())

    def save():
        (root/(pid+".json")).write_text(json.dumps(info))
    atexit.register(save)
    original = subprocess.Popen

    class Probe(original):
        def __init__(self, args, *a, **kw):
            name = Path(args[0]).name
            self.rec = None
            if name == "ffmpeg" and "-i" in args:
                args = [args[0], "-debug_ts", *args[1:]]
                if "-ss" in args and os.getenv("VR3_TEST_CASE") in ("recover","bad"):
                    effect = "setpts=PTS+1" if os.environ["VR3_TEST_CASE"]=="recover" else "negate"
                    args[args.index("-vf")+1] = args[args.index("-vf")+1].replace("showinfo=",effect+",showinfo=")
                log = root/(pid+"-"+str(time.monotonic_ns())+".log")
                kw["env"] = dict(kw.get("env",os.environ), FFREPORT=f"file={log}:level=40")
                counts["ffmpeg"] += 1
            if name == "ffprobe" and "-show_frames" in args:
                counts["probes"] += 1
            if name=="ffmpeg" and "-i" in args or name=="ffprobe" and "-show_frames" in args:
                self.start = time.monotonic_ns()
                self.rec = dict(name=name,seek="-ss" in args)
                sessions.append(self.rec)
            super().__init__(args,*a,**kw)
            if self.rec is not None:
                self.rec["spawn_ns"] = time.monotonic_ns()-self.start
                if self.stdout is not None:
                    read = self.stdout.read
                    def timed(*a,**kw):
                        val = read(*a,**kw)
                        self.rec.setdefault("first_read_ns", time.monotonic_ns()-self.start)
                        return val
                    self.stdout.read = timed

        def wait(self,*a,**kw):
            status = super().wait(*a,**kw)
            if self.rec is not None:
                self.rec.setdefault("elapsed_ns",time.monotonic_ns()-self.start)
            return status
    subprocess.Popen = Probe

    def count(mod,name):
        fn = getattr(mod,name)
        def call(*a,**kw):
            counts[name] += 1
            if name == "warpAffine":
                counts["affine_px"] += a[2][0]*a[2][1]
            return fn(*a,**kw)
        setattr(mod,name,call)

    def instrument(mod):
        read = mod.read_rasters
        def observe(video,size,ordinals,*a,**kw):
            t0 = time.monotonic_ns()
            result, emitted = read(video,size,ordinals,*a,**kw)
            info["reads"].append(dict(ordinals=ordinals, emitted=emitted, read_ns=time.monotonic_ns()-t0,
                                      rgb=[sha256(result[i].tobytes()).hexdigest() for i in ordinals],
                                      bytes=sum(x.nbytes for x in result.values())))
            return result, emitted
        mod.read_rasters = observe
        write = mod.write_bytes_atomic
        def commit(path,payload):
            start = time.monotonic_ns()
            write(path,payload)
            counts["persist_ns"] += time.monotonic_ns()-start
            counts["persist_bytes"] += len(payload)
        mod.write_bytes_atomic = commit

    class Watch:
        def find_spec(self,name,path,target=None):
            if name not in ("evidenweft_runtime.demand","p1.core"):
                return None
            spec = PathFinder.find_spec(name,path)
            if not spec:
                return None
            run = spec.loader.exec_module
            def load(mod):
                run(mod)
                if name == "p1.core":
                    count(mod,"quality")
                    count(mod,"pair_metrics")
                else:
                    instrument(mod)
            spec.loader.exec_module = load
            return spec

    if sys.argv[1] == "demand_compute":
        import cv2
        for name in ("phaseCorrelate","warpAffine"):
            count(cv2,name)
        sys.meta_path.insert(0,Watch())
        replace = os.replace
        def inject(src,dst,*a,**kw):
            signal = root/"inject"
            if "partial-v1" in str(dst) and signal.exists():
                mode = signal.read_text()
                signal.unlink()
                if mode=="fail":
                    raise OSError("VR2 before commit")
                replace(src,dst,*a,**kw)
                save()
                os.kill(os.getpid(),15)
            return replace(src,dst,*a,**kw)
        os.replace = inject
