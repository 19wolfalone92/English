import hashlib,json,pathlib,re,subprocess,tempfile,shutil
root=pathlib.Path('docs/recovery/cp98/fixtures').resolve()
manifest=json.loads((root/'late-manifest.json').read_text())
def run(*cmd,cwd=None):
 return subprocess.check_output(cmd,cwd=cwd,text=True).strip()
def blob(p): return run('git','hash-object',str(p)) if p.is_file() else '0000000'
def tree(p): return run('git','write-tree',cwd=p)
with tempfile.TemporaryDirectory(prefix='cp98-late-') as name:
 work=pathlib.Path(name); prior=None
 for spec in manifest['patches'][:1]:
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

  # Recover 0.10.7 using the exact reverse of the original incremental patch.
  spec2=json.loads((root/'reverse-108.json').read_text())
  chunks=sorted((root/'reverse-108').glob('*.patch'));assert len(chunks)==spec2['chunks']
  data=b''.join(x.read_bytes() for x in chunks)
  assert len(data)==spec2['bytes'] and hashlib.sha256(data).hexdigest()==spec2['sha256']
  reverse=work/'reverse.patch';reverse.write_bytes(data)
  old=work/'0.10.7';shutil.copytree(p,old)
  run('git','add','-f','.',cwd=old);assert tree(old)==tree(p), 'copy index identity'
  checks=[]
  for part in filter(None,re.split(r'(?m)(?=^diff --git )',data.decode('utf-8'))):
   path=part.splitlines()[0].split(' b/',1)[1]
   a,b=re.search(r'(?m)^index ([0-9a-f]+)\.\.([0-9a-f]+)',part).groups()
   actual=blob(old/path);assert actual.startswith(b),(path,b,actual);checks.append((path,a,actual))
  subprocess.run(['git','apply','--reverse','--index','--check',str(reverse)],cwd=old,check=True)
  subprocess.run(['git','apply','--reverse','--index',str(reverse)],cwd=old,check=True)
  for path,a,b in checks:
   actual=blob(old/path);assert actual.startswith(a),(path,a,actual)
   print('CP98_REVERSE_BLOB '+json.dumps(dict(path=path,source_108=b,recovered_107=actual,original_abbreviated_107=a)),flush=True)
  print('CP98_REVERSE_FIXTURE '+json.dumps(dict(version='0.10.7',tree=tree(old),checked=len(checks),scope='original test-loaded JS only')),flush=True)
  test=root/'test-108'/'test_curriculum_108.patch';data=test.read_bytes()
  assert len(data)==spec2['test_bytes'] and hashlib.sha256(data).hexdigest()==spec2['test_sha256']
  subprocess.run(['git','apply','--index','--check',str(test)],cwd=p,check=True)
  subprocess.run(['git','apply','--index',str(test)],cwd=p,check=True)
  fn=p/'scripts/test_curriculum_108.mjs';assert blob(fn).startswith('427ae22')
  print('CP98_REVERSE_BEGIN '+json.dumps(dict(test='test_curriculum_108',blob=blob(fn),prior='0.10.7',candidate='0.10.8')),flush=True)
  subprocess.run(['node',str(fn),str(old/'app/src/main/assets'),str(p/'app/src/main/assets')],cwd=p,check=True)
  print('CP98_REVERSE_RESULT '+json.dumps(dict(test='test_curriculum_108',status='PASS',scope='untouched original test, reverse patch verification')),flush=True)

