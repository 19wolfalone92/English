"""Checkpoint integrity: fail closed; immutable configuration; rank-0 seal."""
import hashlib,json,os,re,shutil,tempfile
from pathlib import Path

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,delete=False) as f:
  json.dump(x,f,sort_keys=True,indent=2);f.flush();os.fsync(f.fileno());tmp=f.name
 os.replace(tmp,p)
def inventory(p):
 return {str(x.relative_to(p)):sha(x) for x in sorted(p.rglob('*')) if x.is_file() and x.name!='cp101-seal.json'}
def structural(p,world):
 names={x.name for x in p.iterdir() if x.is_file()}
 required={'trainer_state.json','optimizer.pt','scheduler.pt'}|({'rng_state.pth'} if world==1 else {f'rng_state_{i}.pth' for i in range(world)})
 weights=names&{'model.safetensors','pytorch_model.bin','adapter_model.safetensors','adapter_model.bin','model.safetensors.index.json'}
 return required<=names and bool(weights) and all((p/n).stat().st_size>0 for n in required|weights)
def seal_checkpoint(p,world):
 if not structural(p,world):raise RuntimeError(f'Incomplete checkpoint: {p}')
 if json.loads((p/'trainer_state.json').read_text())['global_step']!=int(p.name.split('-')[-1]):raise ValueError('Step mismatch')
 atomic(p/'cp101-seal.json',{'world':world,'files':inventory(p)})
def verified(p,world,expected_step=None):
 try:
  m=re.fullmatch(r'checkpoint-(\d+)',p.name)
  if expected_step is None:
   if not m:return False
   expected_step=int(m.group(1))
  elif m and int(m.group(1))!=expected_step:return False
  step=json.loads((p/'trainer_state.json').read_text())['global_step']
  return type(step) is int and step==expected_step and structural(p,world) and json.loads((p/'cp101-seal.json').read_text())=={'world':world,'files':inventory(p)}
 except (OSError,ValueError,KeyError,TypeError):return False
def latest_verified(out,world):
 candidates=[p for p in out.glob('checkpoint-*') if p.is_dir() and p.name.split('-')[-1].isdigit()];good=[p for p in candidates if verified(p,world)]
 if candidates and not good:raise RuntimeError('No valid sealed checkpoint; refuse silent reset')
 return str(max(good,key=lambda p:int(p.name.split('-')[-1]))) if good else None
def import_checkpoints(prev,out,contract):
 if json.loads((prev/'contract.json').read_text())!=contract:raise ValueError('Resume contract mismatch')
 world=contract['parallel']['world'];out.mkdir(parents=True,exist_ok=True)
 source=latest_verified(prev,world)
 if source is None:raise ValueError('No checkpoint to import')
 p=Path(source);dst=out/p.name
 if p.resolve()==dst.resolve():return
 if dst.exists():
  if not verified(dst,world):raise ValueError('Existing local checkpoint corrupt')
  if inventory(dst)!=inventory(p):raise ValueError('Conflicting checkpoint at same step')
  return
 tmp=Path(tempfile.mkdtemp(prefix='.incoming-',dir=out))
 try:
  shutil.copytree(p,tmp/p.name)
  if not verified(tmp/p.name,world):raise ValueError('Imported checkpoint failed integrity verification')
  os.replace(tmp/p.name,dst)
 finally:shutil.rmtree(tmp)
