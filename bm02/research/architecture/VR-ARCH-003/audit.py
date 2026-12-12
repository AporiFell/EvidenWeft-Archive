"""Check every public file against the reviewed manifest and rebuild local packages."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
archive = root.parents[3]
sys.path.insert(0,str(archive/'tools'))
from package_release import package, verify_zip

manifest = json.loads((root/'reviewed.json').read_bytes())
source = manifest['source_commits']['EvidenWeft-Archive']
for item in manifest['reviewed']:
    path = root / item['path']
    assert path.is_file() and root in path.resolve().parents
    rev = source + ':' + path.relative_to(archive).as_posix()
    data = subprocess.check_output(['git','-C',archive,'show',rev])
    assert path.read_bytes()==data and sha256(data).hexdigest()==item['sha256']
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(sys.argv[1]) if len(sys.argv)>1 else Path(tmp)/'audit'
    package(manifest,root,dest)
    records = json.loads((dest/'archive-index.json').read_bytes())
    for name, info in records['assets'].items():
        verify_zip(dest/name)
        assert info['sha256']==sha256((dest/name).read_bytes()).hexdigest()
    assert records == json.loads((root/'archive-index.json').read_bytes())
    print('Verified',len(manifest['reviewed']),'source files and',len(records['assets']),'packages')
