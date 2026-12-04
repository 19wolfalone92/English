import hashlib,json,pathlib,re,subprocess,tempfile
root=pathlib.Path('docs/recovery/cp98/fixtures').resolve()
manifest=json.loads((root/'late-manifest.json').read_text())
def run(*cmd,cwd=None):
 return subprocess.check_output(cmd,cwd=cwd,text=True).strip()
def blob(p): return run('git','hash-object',str(p)) if p.is_file() else '0000000'
def tree(p): return run('git','write-tree',cwd=p)
with tempfile.TemporaryDirectory(prefix='cp98-late-') as name:
 work=pathlib.Path(name); prior=None
 for spec in manifest['patches']:
  v=spec['version'];p=work/v;p.mkdir()
  with tempfile.TemporaryFile() as x:
   subprocess.run(['git','archive',manifest['baseTree']],stdout=x,check=True)
   x.seek(0);subprocess.run(['tar','-x','-C',str(p)],stdin=x,check=True)
  run('git','init','-q',str(p));run('git','add','-f','.',cwd=p)
  assert tree(p)==manifest['baseTree']
  # The later original cumulative patches explicitly add these two blobs from zero.
  # Their full original identities have already been checked in the upstream manifest.
  for path,digest in [('neural_audio/index.js','1efcc7d72433bc99193c0f02450e0d4c2b9b1feb'),('neural_dialogue/index.js','4d13e1960ddc4ca80430b92ccd99ae6e32ded4a5')]:
   fn='app/src/main/assets/'+path;assert blob(p/fn)==digest;run('git','rm','-f',fn,cwd=p)
  assert run('git','rev-parse','HEAD:docs/recovery/cp98/fixtures/patches/'+v)==spec['tree']
  chunks=sorted((root/'patches'/v).glob('*.patch'));assert len(chunks)==spec['chunks']
  data=b''.join(x.read_bytes() for x in chunks)
  assert len(data)==spec['bytes'] and hashlib.sha256(data).hexdigest()==spec['sha256']
  patch=work/(v+'.patch');patch.write_bytes(data);checks=[]
  for part in filter(None,re.split(r'(?m)(?=^diff --git )',data.decode('utf-8'))):
   path=part.splitlines()[0].split(' b/',1)[1]
   a,b=re.search(r'(?m)^index ([0-9a-f]+)\.\.([0-9a-f]+)',part).groups()
   old=blob(p/path);assert old.startswith(a),(v,path,a,old);checks.append((path,b,old))
  subprocess.run(['git','apply','--index','--check',str(patch)],cwd=p,check=True)
  subprocess.run(['git','apply','--index',str(patch)],cwd=p,check=True)
  for path,b,a in checks:
   actual=blob(p/path);assert actual.startswith(b),(v,path,b,actual)
   print('CP98_LATE_BLOB '+json.dumps(dict(version=v,path=path,pre=a,post=actual,original_abbreviated_post=b)),flush=True)
  print('CP98_LATE_FIXTURE '+json.dumps(dict(version=v,tree=tree(p),checked=len(checks),patch_sha256=hashlib.sha256(data).hexdigest(),scope='exact test-loaded JS subset; not complete original product tree')),flush=True)
  if prior is not None:
   fn=p/'scripts/test_curriculum_109.mjs'
   print('CP98_LATE_BEGIN '+json.dumps(dict(test='test_curriculum_109',blob=blob(fn),prior=prior.name,candidate=v)),flush=True)
   subprocess.run(['node',str(fn),str(prior/'app/src/main/assets'),str(p/'app/src/main/assets')],cwd=p,check=True)
   print('CP98_LATE_RESULT '+json.dumps(dict(test='test_curriculum_109',status='PASS',scope='untouched original test')),flush=True)
  prior=p

