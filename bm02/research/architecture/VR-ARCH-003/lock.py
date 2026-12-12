"""Validate pinned repos and all inputs before comparison. No paths or account data."""
from pathlib import Path
from hashlib import sha256
import json,subprocess,sys
root=Path(__file__).resolve().parent
old=root.parent/'VR-ARCH-002'
previous=json.loads((old/'results/lock.json').read_bytes())
base='82c6e8bd98bf6d97b2df8d7abcba88af3fa1d65a'
for key in ('run.py','collect.py','fixture.py','reproduce.sh','results/lock.json','hooks/sitecustomize.py'):
    assert subprocess.check_output(['git','-C',old,'show',base+':bm02/research/architecture/VR-ARCH-002/'+key])==(old/key).read_bytes()
def git(*cmd):
    return subprocess.check_output(['git','-C','ew-decode',*cmd],text=True).strip()
lock=json.loads(subprocess.check_output([sys.executable,'-B',old/'lock.py',Path.cwd()]))
assert all(lock[k]==previous[k] for k in ('pins','trees','assets'))
assert not git('status','--porcelain','--untracked-files=no')
state={'preflight':'18905739443e4d5b04fdddcbca3b90c9f638176e',
       'version_fix':'914f2a3de4e9f30ac74de1f81ed2bb85883ac51a',
       'adaptive':'eb329cd473e3bafe9eed752b7a4e0ca57565165b',
       'tested_tip':'1ca42540e86565e3b86220a98bfdc2ae9f53462f'}
assert git('rev-parse','HEAD')==state['tested_tip']
assert not git('diff',state['adaptive'],'HEAD','--','evidenweft_runtime')
lock['design']='13f35c46a9326faf32455ef2ed684d8baaa0f8d4'
lock['p2']='84f213c1e1054da280491afbec64a3fc1efd84f4'
lock['archive_base']=base
lock.pop('followup')
lock['algorithm_versions']=state
lock['runtime_trees']={k:git('rev-parse',v+':evidenweft_runtime') for k,v in state.items()}
lock['arms']={'A':'ew-arch','B':'ew-next','C':'preflight and adaptive','D':'version_fix and adaptive',
              'E':'adaptive','G':'version_fix','rejected_pilot':'preflight'}
lock['not_run']=['ew-j','ew-baseline','BM02','BM03','paid_models']
lock['product_config']=dict(ic01=True,fullSourceIndex=True,isi02FeatureStorage='zlib',
                            isi02LazyTriggerRasters=True,demandScope='scope',PYTHONHASHSEED=0)
lock['cold']='new product process, empty product cache per tag, OS cache not cleared'
for name in ('Short','Long'):
    lock['assets'][name+'.mp4']=sha256(Path(name+'.mp4').read_bytes()).hexdigest()
    lock[name]=json.loads(Path(name+'.args').read_bytes())
print(json.dumps(lock,indent=2,sort_keys=True))
