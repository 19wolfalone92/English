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

  # Reconstruct 0.10.6 from the proven 0.10.7 fixture, using its original
  # cumulative index patch and original cumulative asset identities.
  late=pathlib.Path('docs/recovery/cp99/historical/reverse-late').resolve()
  def patch_data(key):
   files=sorted((late/key).glob('*.patch'))
   assert files
   for f in files:
    assert run('git','hash-object',str(f))==run('git','rev-parse','HEAD:'+str(f.relative_to(pathlib.Path.cwd())))
   return b''.join(f.read_bytes() for f in files)
  def apply_checked(dest,key,reverse=False):
   data=patch_data(key); patch=work/(key+'.patch');patch.write_bytes(data)
   checks=[]
   for part in filter(None,re.split(r'(?m)(?=^diff --git )',data.decode('utf-8'))):
    path=part.splitlines()[0].split(' b/',1)[1]
    a,b=re.search(r'(?m)^index ([0-9a-f]+)\.\.([0-9a-f]+)',part).groups()
    if reverse:a,b=b,a
    assert blob(dest/path).startswith(a),(key,path,a,blob(dest/path))
    checks.append((path,b))
   args=['git','apply','--index']+(['--reverse'] if reverse else [])
   subprocess.run(args+['--check',str(patch)],cwd=dest,check=True)
   subprocess.run(args+[str(patch)],cwd=dest,check=True)
   for path,b in checks:
    actual=blob(dest/path);assert actual.startswith(b),(key,path,b,actual)
    print('CP99_REVERSE_BLOB '+json.dumps(dict(group=key,path=path,actual=actual,original=b)),flush=True)
   print('CP99_REVERSE_GROUP '+json.dumps(dict(group=key,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),tree=tree(dest),checked=len(checks))),flush=True)
  def copy(src,version):
   dest=work/version;shutil.copytree(src,dest)
   run('git','add','-f','.',cwd=dest)
   assert tree(dest)==tree(src)
   return dest
  v107=old
  v106=copy(v107,'0.10.6')
  index='app/src/main/assets/index.html'
  raw=subprocess.check_output(['git','show',manifest['baseTree']+':'+index])
  (v106/index).write_bytes(raw);run('git','add',index,cwd=v106)
  apply_checked(v106,'index106')
  expected=dict(x.split(':') for x in ('active_time.js:aa7d16e context.js:8295737 context_checks_aa.js:9302d2a context_checks_ab.js:aee7917 context_checks_s.js:af3e0a7 context_checks_t.js:ac91a60 context_checks_u.js:4f7ffa4 context_checks_v.js:49b5aa4 context_checks_w.js:e12653e context_checks_x.js:0ad05e0 context_checks_y.js:e3a51f4 context_checks_z.js:bf7dff9 context_packs_a.js:84772c6 context_packs_aa.js:c636e6d context_packs_ab.js:f8bada1 context_packs_b.js:60ae6c3 context_packs_c.js:ff51b14 context_packs_d.js:81f8758 context_packs_e.js:3e5849f context_packs_f.js:282d4e6 context_packs_g.js:a6660c8 context_packs_h.js:387a2f2 context_packs_i.js:0234909 context_packs_q.js:f38e295 context_packs_r.js:e1077bb context_packs_s.js:d5fb402 context_packs_t.js:49524bd context_packs_u.js:6d33e9c context_packs_v.js:063fa8f context_packs_w.js:883fb7b context_packs_x.js:6bcbef8 context_packs_y.js:f689f5d context_packs_z.js:53b4bba diagnostic.js:36b70e9 diagnostic_bank.js:9c1859e foundation_practice.js:9e700c6 foundation_transfer.js:2ffe31b foundations.js:e19bddd foundations_data.js:c8cd743 index.html:1bc0200 neural_audio/index.js:1efcc7d neural_dialogue/index.js:4d13e19 professional.js:91631cd professional_data.js:f2b14fc professional_depth.js:dd50c7e progress.js:a341ad8 study.js:fc66933 teacher_guidance.js:3dcdfda teacher_hybrid.js:16c5f98 teacher_hybrid_ui.js:93eeff9 teacher_language.js:e3008bc').split())
  asset='app/src/main/assets/'
  for stem in ('context_checks_','context_packs_'):
   for suffix in ('ac','ad','ae'):
    path=asset+stem+suffix+'.js';assert (v106/path).exists()
    run('git','rm','-f',path,cwd=v106)
  skip={'app.js','studio.js','teacher.js','local_tools.js'}
  loaded=set(re.findall(r'<script src="([^"]+)" defer></script>',(v106/index).read_text()))-skip
  for name in sorted(loaded|{'index.html'}):
   path=asset+name
   want=expected.get(name)
   if want is None:want=run('git','rev-parse',manifest['baseTree']+':'+path)
   actual=blob(v106/path);assert actual.startswith(want),(name,want,actual)
   print('CP99_106_LOADED '+json.dumps(dict(path=name,original=want,actual=actual)),flush=True)
  assert len(loaded)>40
  print('CP99_106_FIXTURE '+json.dumps(dict(tree=tree(v106),loaded=len(loaded))),flush=True)
  v105=copy(v106,'0.10.5');apply_checked(v105,'reverse106',True)
  v104=copy(v105,'0.10.4');apply_checked(v104,'reverse105',True)
  for n,before,after,sha in [(105,v104,v105,'0b37771'),(106,v105,v106,'63787ce'),(107,v106,v107,'9347213')]:
   # Keep original test as a separate patch and verify its original Git index.
   apply_checked(after,'test'+str(n))
   fn=after/('scripts/test_curriculum_'+str(n)+'.mjs')
   actual=blob(fn);assert actual.startswith(sha)
   subprocess.run(['node',str(fn),str(before/asset),str(after/asset)],cwd=after,check=True)
   print('CP99_HISTORY_RESULT '+json.dumps(dict(id=n,status='PASS',test_blob=actual,before=tree(before),after=tree(after),scope='original test-loaded JS; reverse verified, not entire historical APK')),flush=True)
