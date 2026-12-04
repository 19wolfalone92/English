import hashlib,json,pathlib,re,subprocess,tempfile
root=pathlib.Path('docs/recovery/cp98/fixtures').resolve()
manifest=json.loads((root/'manifest.json').read_text())
def run(*cmd,cwd=None):
 return subprocess.check_output(cmd,cwd=cwd,text=True).strip()
def sha(p):
 return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
 return run('git','hash-object',str(p)) if p.is_file() else '0000000'
def tree(p):
 return run('git','write-tree',cwd=p)
def archive(ref,target):
 target.mkdir()
 with tempfile.TemporaryFile() as x:
  subprocess.run(['git','archive',ref],stdout=x,check=True)
  x.seek(0);subprocess.run(['tar','-x','-C',str(target)],stdin=x,check=True)
def init(p):
 run('git','init','-q',str(p))
 run('git','add','-f','.',cwd=p)
with tempfile.TemporaryDirectory(prefix='cp98-historical-') as name:
 work=pathlib.Path(name)
 base=work/'base';archive(manifest['baseTree'],base);init(base)
 assert tree(base)==manifest['baseTree']
 for path,digest in [('neural_audio/index.js','1efcc7d72433bc99193c0f02450e0d4c2b9b1feb'),('neural_dialogue/index.js','4d13e1960ddc4ca80430b92ccd99ae6e32ded4a5')]:
  assert blob(base/'app/src/main/assets'/path)==digest
 print('CP98_HISTORY_BASE '+json.dumps(dict(tree=tree(base),files=90,generated_audio='MATCH',generated_dialogue='MATCH')),flush=True)
 prior=base;failures=0;passed=0
 for spec in manifest['patch_trees']:
  v=spec['version'];p=work/v;archive(manifest['baseTree'],p);init(p)
  assert run('git','rev-parse','HEAD:docs/recovery/cp98/fixtures/patches/'+v)==spec['tree']
  chunks=sorted((root/'patches'/v).glob('*.patch'))
  assert len(chunks)==spec['chunks']
  data=b''.join(x.read_bytes() for x in chunks)
  assert len(data)==spec['bytes'] and hashlib.sha256(data).hexdigest()==spec['sha256']
  patch=work/(v+'.patch');patch.write_bytes(data)
  parts=re.split(r'(?m)(?=^diff --git )',data.decode('utf-8'));checks=[]
  for part in filter(None,parts):
   path=part.splitlines()[0].split(' b/',1)[1]
   a,b=re.search(r'(?m)^index ([0-9a-f]+)\.\.([0-9a-f]+)',part).groups()
   old=blob(p/path);assert old.startswith(a),(v,path,a,old)
   checks.append((path,b,old))
  subprocess.run(['git','apply','--index','--check',str(patch)],cwd=p,check=True)
  subprocess.run(['git','apply','--index',str(patch)],cwd=p,check=True)
  for path,expected,old in checks:
   actual=blob(p/path);assert actual.startswith(expected),(v,path,expected,actual)
   print('CP98_HISTORY_BLOB '+json.dumps(dict(version=v,path=path,pre=old,post=actual,original_abbreviated_post=expected)),flush=True)
  print('CP98_HISTORY_FIXTURE '+json.dumps(dict(version=v,tree=tree(p),checked=len(checks),patch_sha256=sha(patch),scope='original subset; not complete historical APK or commit')),flush=True)
  tests={'0.9.9':['test_curriculum_99','test_curriculum_scoring_99'],'0.10.0':['test_curriculum_100','test_curriculum_scoring_100'],'0.10.1':['test_curriculum_101']}[v]
  for test in tests:
   fn=p/'scripts'/(test+'.mjs');args=[str(p/'app/src/main/assets')] if 'scoring' in test else [str(prior/'app/src/main/assets'),str(p/'app/src/main/assets')]
   print('CP98_HISTORY_BEGIN '+json.dumps(dict(test=test,blob=blob(fn),prior=prior.name,candidate=v,args=args)),flush=True)
   r=subprocess.run(['node',str(fn),*args],cwd=p)
   print('CP98_HISTORY_RESULT '+json.dumps(dict(test=test,returncode=r.returncode)),flush=True)
   passed+=r.returncode==0;failures+=r.returncode!=0
  prior=p
 print('CP98_HISTORY_SUMMARY '+json.dumps(dict(passed=passed,failed=failures,required=5,scope='untouched original tests and historical fixture bytes; no current course substitution')),flush=True)
 assert passed==5 and failures==0

