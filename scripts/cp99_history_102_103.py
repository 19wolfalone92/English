import hashlib,json,pathlib,re,subprocess,tempfile,shutil
root=pathlib.Path('docs/recovery/cp99/historical').resolve()
oldroot=pathlib.Path('docs/recovery/cp98/fixtures').resolve()
manifest=json.loads((oldroot/'manifest.json').read_text())
specs=json.loads((root/'manifest.json').read_text())
def run(*cmd,cwd=None):
 return subprocess.check_output(cmd,cwd=cwd,text=True).strip()
def blob(p): return run('git','hash-object',str(p)) if p.is_file() else '0000000'
def tree(p): return run('git','write-tree',cwd=p)
def apply(p,data,name):
 patch=p.parent/(name+'.patch');patch.write_bytes(data);checks=[]
 for part in filter(None,re.split(r'(?m)(?=^diff --git )',data.decode('utf-8'))):
  path=part.splitlines()[0].split(' b/',1)[1]
  a,b=re.search(r'(?m)^index ([0-9a-f]+)\.\.([0-9a-f]+)',part).groups()
  actual=blob(p/path);assert actual.startswith(a),(name,path,a,actual)
  checks.append((path,b,actual))
 subprocess.run(['git','apply','--index','--check',str(patch)],cwd=p,check=True)
 subprocess.run(['git','apply','--index',str(patch)],cwd=p,check=True)
 for path,b,a in checks:
  actual=blob(p/path);assert actual.startswith(b),(name,path,b,actual)
  print('CP99_HISTORY_BLOB '+json.dumps(dict(group=name,path=path,pre=a,post=actual,original_abbreviated_post=b)),flush=True)
 print('CP99_HISTORY_FIXTURE '+json.dumps(dict(group=name,tree=tree(p),checked=len(checks),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())),flush=True)
with tempfile.TemporaryDirectory(prefix='cp99-history-') as name:
 work=pathlib.Path(name);p=work/'0.10.1';p.mkdir()
 with tempfile.TemporaryFile() as x:
  subprocess.run(['git','archive',manifest['baseTree']],stdout=x,check=True)
  x.seek(0);subprocess.run(['tar','-x','-C',str(p)],stdin=x,check=True)
 run('git','init','-q',str(p));run('git','add','-f','.',cwd=p)
 assert tree(p)==manifest['baseTree']
 base=next(x for x in manifest['patch_trees'] if x['version']=='0.10.1')
 data=b''.join(x.read_bytes() for x in sorted((oldroot/'patches'/'0.10.1').glob('*.patch')))
 assert len(data)==base['bytes'] and hashlib.sha256(data).hexdigest()==base['sha256']
 apply(p,data,'0.10.1')
 for spec in specs:
  v=spec['version'];old=p;p=work/v;shutil.copytree(old,p)
  run('git','add','-f','.',cwd=p);assert tree(p)==tree(old)
  for g in spec['groups']:
   group=root/v/g['name'];assert run('git','rev-parse','HEAD:docs/recovery/cp99/historical/'+v+'/'+g['name'])==g['tree']
   chunks=sorted(group.glob('*.patch'));assert len(chunks)==g['chunks']
   apply(p,b''.join(x.read_bytes() for x in chunks),v+'-'+g['name'])
  fn=p/'scripts'/(spec['test']+'.mjs');assert blob(fn).startswith(spec['testBlob'])
  subprocess.run(['node',str(fn),str(old/'app/src/main/assets'),str(p/'app/src/main/assets')],cwd=p,check=True)
  print('CP99_HISTORY_RESULT '+json.dumps(dict(test=spec['test'],blob=blob(fn),status='PASS',scope='untouched original test and index-verified incremental original resources')),flush=True)
