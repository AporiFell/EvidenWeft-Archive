"""Run ENG-006 as published. Audit completed files outside timed calls."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import zlib

G = Path(__file__).resolve().parents[2] / 'engineering'


def module(folder, name):
    folder = G / ('VR-ENG-' + folder)
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location('eng' + folder.name[-3:] + name, folder / (name + '.py'))
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    sys.path.pop(0)
    return obj


def hashes(cache):
    result = {}
    for path in sorted(cache.rglob('*')):
        if not path.is_file() or path.parent.name not in ('features', 'nominations'):
            continue
        data = path.read_bytes()
        item = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        if path.name.endswith('-foreground.zlib'):
            assert hashlib.sha256(data[32:]).digest() == data[:32]
            rows = json.loads(zlib.decompress(data[32:]))
            item.update(frames=len(rows), comparisons=sum(len(r['comparisons']) for r in rows),
                        components=sum(len(r['candidates']) for r in rows),
                        counts={str(n): sum(len(r['comparisons']) == n for r in rows)
                                for n in sorted({len(r['comparisons']) for r in rows})})
        result[path.name] = item
    return result


if __name__ == '__main__':
    work, out = map(Path, sys.argv[1:3])
    frozen = module('006', 'replay')
    sys.path[:0] = [str(work / 'inputs/bm01/research/isi-02/tools'), str(G/'VR-ENG-001')]
    import source_check
    import telemetry
    audit = {}
    check = source_check.check_native_pixels

    def after(cache, media):
        audit.update(files=hashes(cache), cache=telemetry.cache(cache.parent))
        return check(cache, media)

    source_check.check_native_pixels = after
    sys.argv = ['replay.py', str(work), str(out), '--mode', 'history']
    frozen.main()
    result = json.loads(out.read_bytes())
    leases = list(Path(os.environ['EVIDENWEFT_D5_ADMISSION_DIR']).rglob('lease-*'))
    audit.update(leases_bytes=[int(p.read_text()) for p in leases])
    telemetry.prior.dump(out, result | {'audit': audit})
