"""CP100 reproducible research utilities; no network access at import time."""
import collections, hashlib, json, os, pathlib, random, re, shutil, subprocess, sys, tarfile, tempfile, time, unicodedata, urllib.request
from pathlib import Path
SEED=100
T5_ID='visheratin/t5-efficient-tiny-grammar-correction'
T5_REV='a98f126664317cf2e68d33234c7072fdd6b289f3'
T5_SHA={'encoder_model_quant.onnx':'ba0b3277cd0b956070d41d9fd57d36620171a4325e1a2a946afaee2354dd784d','init_decoder_quant.onnx':'472a1609d7cc004424826ed61dc99a59dc7ec07d9c43e9394fbeb3595734a596','tokenizer.json':'d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335'}
BERT_ID='google/bert_uncased_L-4_H-256_A-4'; BERT_REV='e202cd790ed869c2af754c3ce19de62ccb3d5f26'
QWEN_ID='Qwen/Qwen2.5-0.5B-Instruct'; QWEN_REV='7ae557604adf67be50417f59c2c2f167def9a775'; LLAMA_REV='a7a98e0fffed794396b3fbad4dcdbbc184963645'
REPO_REV='c810edd09f643fd9915cba0c8d249079a5bf049d'
TARGETS={'precision':.60,'recall':.35,'f05':.45,'meaning':.99,'clean_false_rate':.02}
URLS={'wi':'https://www.cl.cam.ac.uk/research/nl/bea2019st/data/wi+locness_v2.1.bea19.tar.gz','fce':'https://www.cl.cam.ac.uk/research/nl/bea2019st/data/fce_v2.1.bea19.tar.gz','conll':'https://www.comp.nus.edu.sg/~nlp/conll14st/conll14st-test-data.tar.gz','m2':'https://www.comp.nus.edu.sg/~nlp/sw/m2scorer.tar.gz'}
ARCHIVE_SHA={'wi':'d5cbf68cda3da0c3af69dd672614d07287bfe996b87da0c75051d5349d76c666','fce':'c574c1cdba6d3ab5a87280f180133cdcf0609848f5dc87cfa2c3f4b0c07ec67e','m2':'90745075f01f9e326ea3556d592aec5de7e5da8c69426b880724b911b117d926'}
JFLEG_REV='ee06ff806a208aba815ac45313f4e750a48330a5'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8');tmp.replace(p)
def read_jsonl(p):return [json.loads(x) for x in Path(p).read_text(encoding='utf-8').splitlines() if x.strip()]
def write_jsonl(p,rows):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in rows),encoding='utf-8')
def manifest(root):
 root=Path(root);return {str(p.relative_to(root)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(root.rglob('*')) if p.is_file() and p.name!='manifest.sha256.json'}
def run(*args,**kw):return subprocess.run(list(map(str,args)),check=True,**kw)
def download(url,path,expected=None,max_bytes=512*1024*1024):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():
  if expected and sha(path)!=expected:raise ValueError(f'Bad cached hash: {path}')
  return path
 tmp=path.with_suffix(path.suffix+'.part');total=0
 try:
  with urllib.request.urlopen(url,timeout=90) as r,tmp.open('wb') as f:
   while b:=r.read(1024*1024):
    total+=len(b)
    if total>max_bytes:raise ValueError('Download size limit')
    f.write(b)
  if expected and sha(tmp)!=expected:raise ValueError(f'Hash mismatch {url}')
  tmp.replace(path)
 finally:tmp.unlink(missing_ok=True)
 return path
def member(path,suffix):
 with tarfile.open(path,'r:*') as a:
  m=[x for x in a.getmembers() if x.isfile() and x.name.endswith(suffix)]
  if len(m)!=1:raise ValueError(f'{suffix}: {len(m)} matching files')
  if m[0].size>64*1024*1024:raise ValueError('Archive member too large')
  return a.extractfile(m[0]).read().decode('utf-8')
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().replace('’',"'").split())
def leakkey(s):return ''.join(c for c in norm(s) if c.isalnum())
def m2_blocks(s):
 blocks=[b for b in re.split(r'\n\s*\n',s.strip()) if b.startswith('S ')]
 if not blocks:raise ValueError('No M2 blocks')
 return blocks
def m2_rows(s,corpus):
 rows=[]
 for i,b in enumerate(m2_blocks(s)):
  lines=b.splitlines();src=lines[0][2:];t=src.split();ann=collections.defaultdict(list)
  for line in lines[1:]:
   if not line.startswith('A '):continue
   fields=line[2:].split('|||');a,z=map(int,fields[0].split());aid=fields[-1];ann[aid]
   if a<0 or fields[1].lower() in {'noop','unk','um'}:continue
   if not 0<=a<=z<=len(t):raise ValueError('Invalid M2 span')
   ann[aid].append((a,z,fields[2].split() if fields[2]!='-NONE-' else []))
  for aid,edits in sorted((ann or {'0':[]}).items()):
   edits=sorted(edits,key=lambda x:(x[0],x[1]));last=0;out=[]
   for a,z,repl in edits:
    if a<last:raise ValueError('Overlapping annotator edits')
    out.extend(t[last:a]);out.extend(repl);last=z
   out.extend(t[last:]);rows.append({'source':src,'target':' '.join(out),'group':f'{corpus}:{i}','corpus':corpus,'annotator':aid})
 return rows
def disjoint(train,valid,test):
 # Whole groups stay together; both source and target protected. Test wins, then validation.
 keys=lambda rows:{leakkey(r[k]) for r in rows for k in ('source','target') if leakkey(r[k])}
 def filtered(rows,ban):
  by=collections.defaultdict(list)
  for r in rows:by[r['group']].append(r)
  return [r for g in by.values() if not(keys(g)&ban) for r in g]
 valid=filtered(valid,keys(test));train=filtered(train,keys(test)|keys(valid))
 assert not(keys(train)&keys(valid) or keys(train)&keys(test) or keys(valid)&keys(test))
 assert not({r['group'] for r in train}&{r['group'] for r in valid}|{r['group'] for r in train}&{r['group'] for r in test}|{r['group'] for r in valid}&{r['group'] for r in test})
 return train,valid,test
# Original author-created synthetic examples. Split by lexical/template families; not independent educator data.
FAMILIES={
 'train':(['technician','engineer','driver','student','doctor','teacher','operator','mechanic'],['panel','cabinet','relay','transformer','motor','battery','meter','circuit']),
 'valid':(['inspector','nurse','electrician'],['switchboard','generator','sensor']),
 'test':(['supervisor','assistant','researcher'],['inverter','contactor','fuse'])}
def synthetic(split):
 people,devices=FAMILIES[split];out=[]
 for person in people:
  for device in devices:
   patterns=[('A1','agreement',f'The {person} check the {device}.',f'The {person} checks the {device}.','В Present Simple после подлежащего в третьем лице единственного числа нужна форма с -s.'),('A1','be',f'The {device} are ready.',f'The {device} is ready.','С существительным в единственном числе употребляется is.'),('A2','auxiliary',f'The {person} did not checked the {device}.',f'The {person} did not check the {device}.','После did употребляется начальная форма глагола.'),('A2','modal',f'The {person} must to check the {device}.',f'The {person} must check the {device}.','После must используется инфинитив без to.'),('B1','perfect',f'The {person} has already check the {device}.',f'The {person} has already checked the {device}.','После has в Present Perfect нужна третья форма глагола.'),('B1','reported_question',f'The {person} asked where was the {device}.',f'The {person} asked where the {device} was.','В косвенном вопросе используется прямой порядок слов.'),('B2','conditional',f'If the {person} had check the {device}, we would have known.',f'If the {person} had checked the {device}, we would have known.','В условии о прошлом после had нужна третья форма глагола.'),('A0','plural',f'I see two {device}.',f'I see two {device}s.','После two нужно множественное число исчисляемого существительного.')]
   for level,kind,s,t,ex in patterns:
    group=f'synthetic:{split}:{person}:{device}:{kind}'
    out.append(dict(source=s,target=t,group=group,corpus='CP100-original-synthetic',level=level,kind=kind,explanation=ex))
    out.append(dict(source=t,target=t,group=group,corpus='CP100-original-synthetic',level=level,kind='clean',explanation='В данном предложении исправление не требуется.'))
 return list({(r['source'],r['target']):r for r in out}.values())
def rank0():
 return int(os.environ.get('RANK','0'))==0

def sync():
 import torch.distributed as dist
 if dist.is_available() and dist.is_initialized():dist.barrier()

def runtime(out,require_gpu=True):
 import torch
 out=Path(out);out.mkdir(parents=True,exist_ok=True);random.seed(SEED);torch.manual_seed(SEED)
 if require_gpu and not torch.cuda.is_available():raise RuntimeError('Enable a free Kaggle GPU; no paid fallback')
 if torch.cuda.is_available():torch.cuda.manual_seed_all(SEED)
 if rank0():save(out/'runtime.json',{'python':sys.version,'torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,'seed':SEED,'targets':TARGETS})
 if rank0():
  with (out/'pip-freeze.txt').open('w') as f:run(sys.executable,'-m','pip','freeze',stdout=f)
 sync()
 return torch

def frozen_contract(out,contract,resume=None):
 if not rank0():
  sync();return
 if os.environ.get('CP101_MODE')=='1':
  from parallel_checks import import_checkpoints
  contract={**contract,'parallel':json.loads(os.environ['CP101_TRAIN_CONTRACT'])}
  existing=Path(out)/'contract.json'
  if existing.exists() and json.loads(existing.read_text())!=contract:raise ValueError('Changed training contract')
  if resume:import_checkpoints(Path(resume),Path(out),contract)
  resume=None
 out=Path(out);out.mkdir(parents=True,exist_ok=True);p=out/'contract.json'
 if p.exists() and json.loads(p.read_text())!=contract:raise ValueError('Changed training contract')
 if resume:
  prev=Path(resume); q=prev/'contract.json'
  if not q.exists() or json.loads(q.read_text())!=contract:raise ValueError('Resume contract mismatch')
  if prev.resolve()!=out.resolve():
   for x in prev.glob('checkpoint-*'):
    if x.is_dir() and (x/'trainer_state.json').exists():shutil.copytree(x,out/x.name,dirs_exist_ok=True)
 save(p,contract);sync()

def latest_checkpoint(out):
 if os.environ.get('CP101_MODE')=='1':
  from parallel_checks import latest_verified
  return latest_verified(Path(out),int(os.environ.get('WORLD_SIZE','1')))
 paths=[x for x in Path(out).glob('checkpoint-*') if x.is_dir() and (x/'trainer_state.json').exists() and (x/'optimizer.pt').exists() and (x/'scheduler.pt').exists()]
 return str(max(paths,key=lambda p:int(p.name.split('-')[-1]))) if paths else None

def finish(out):save(Path(out)/'manifest.sha256.json',manifest(out))

def prepare(out,allow_research=False,extra_m2=(),bea_source=None,independent=None):
 from nltk.tokenize import TreebankWordDetokenizer
 out=Path(out); cache=out/'private-corpora'; cache.mkdir(parents=True,exist_ok=True)
 train,valid,test=[synthetic(x) for x in ('train','valid','test')];bench={};provenance=[]
 detok=TreebankWordDetokenizer().detokenize
 def convert(rows):
  return [{**r,'source':detok(r['source'].split()),'target':detok(r['target'].split())} for r in rows]
 def add_m2(name,txt,split):
  rows=convert(m2_rows(txt,name));provenance.append({'corpus':name,'split':split,'sha256':hashlib.sha256(txt.encode()).hexdigest(),'pairs':len(rows)})
  if split=='train':train.extend(rows)
  elif split=='valid':valid.extend(rows)
  else:test.extend(rows);bench[name]={'m2':txt}
 if allow_research:
  a={k:download(URLS[k],cache/(k+'.tar.gz'),ARCHIVE_SHA.get(k)) for k in ('wi','fce','conll')}
  for level in 'ABC':add_m2('wi-train-'+level,member(a['wi'],f'/{level}.train.gold.bea19.m2'),'train')
  add_m2('wi-dev',member(a['wi'],'/ABCN.dev.gold.bea19.m2'),'valid')
  for split in ('train','dev','test'):add_m2('fce-'+split,member(a['fce'],f'/fce.{split}.gold.bea19.m2'),{'train':'train','dev':'valid','test':'test'}[split])
  add_m2('conll14',member(a['conll'],'/noalt/official-2014.combined.m2'),'test')
  jf={}
  for part in ('dev','test'):
   for name in [part+'.src']+[part+'.ref'+str(j) for j in range(4)]:
    p=download(f'https://raw.githubusercontent.com/keisks/jfleg/{JFLEG_REV}/{part}/{name}',cache/name);jf[name]=p.read_text(encoding='utf-8').splitlines()
   src=jf[part+'.src'];refs=[jf[part+'.ref'+str(j)] for j in range(4)];assert len(src)==(754 if part=='dev' else 747) and all(len(x)==len(src) for x in refs)
   dst=valid if part=='dev' else test
   for i,s in enumerate(src):
    for r in refs:dst.append(dict(source=s,target=r[i],group=f'jfleg-{part}:{i}',corpus='jfleg-'+part))
   if part=='test':bench['jfleg']={'source':src,'references':refs}
  if bea_source:raw=Path(bea_source).read_text(encoding='utf-8')
  else:
   with tarfile.open(a['wi'],'r:*') as ar:
    names=[m.name for m in ar.getmembers() if m.isfile() and 'ABCN.test' in m.name and m.name.endswith('.orig')]
   if len(names)!=1:raise RuntimeError('Attach official BEA-2019 ABCN test source; required for leakage exclusion')
   raw=member(a['wi'],names[0])
  bea=raw.splitlines();assert len(bea)==4477
  test.extend(dict(source=s,target=s,group=f'bea-blind:{i}',corpus='bea-blind') for i,s in enumerate(bea));bench['bea-blind']={'source':bea}
  for item in extra_m2:
   if not item.get('authorized') or item.get('name') not in ('NUCLE','Lang-8','other'):raise ValueError('Missing source-specific permission')
   p=Path(item['path']);assert sha(p)==item['sha256'];add_m2(item['name']+'-train',p.read_text(encoding='utf-8'),'train')
 elif extra_m2:raise ValueError('Research corpus consent missing')
 if independent:
  for r in read_jsonl(independent):
   assert r.get('reviewer') and r.get('reviewed') is True and r.get('level') in ('A0','A1','A2','B1','B2')
   test.append({**r,'group':'independent:'+str(r['group']),'corpus':'independent-human'})
 # Only training-side corrected references are used as copy targets.
 train.extend({**r,'source':r['target'],'kind':'clean-derived'} for r in list(train) if r['source']!=r['target'])
 train=list({(r['source'],r['target']):r for r in train}.values())
 counts0=[len(train),len(valid),len(test)];train,valid,test=disjoint(train,valid,test)
 for split,rows in [('train',train),('valid',valid),('test',test)]:write_jsonl(out/(split+'.jsonl'),rows)
 save(out/'benchmarks.json',bench);save(out/'data-contract.json',{'research_license_accepted':allow_research,'counts_before':counts0,'counts_after':[len(train),len(valid),len(test)],'split_sha256':{s:sha(out/(s+'.jsonl')) for s in ('train','valid','test')},'benchmarks_sha256':sha(out/'benchmarks.json'),'exact_normalized_source_target_overlap':0,'near_duplicate_and_pretraining_overlap':'UNVERIFIED','provenance':provenance,'independent_review':bool(independent),'scope':'research only; no automatic rights for product distribution'})
 return train,valid,test

def deadline_callback(max_seconds=7*3600):
 from transformers import TrainerCallback
 class Deadline(TrainerCallback):
  def on_train_begin(self,args,state,control,**kwargs):self.start=time.monotonic()
  def on_save(self,args,state,control,**kwargs):
   if os.environ.get('CP101_MODE')=='1':
    from parallel_checks import seal_checkpoint
    sync()
    if rank0():
     from parallel_checks import verified
     world=int(os.environ.get('WORLD_SIZE','1'));root=Path(args.output_dir);seal_checkpoint(root/f'checkpoint-{state.global_step}',world)
     good=sorted((p for p in root.glob('checkpoint-*') if p.is_dir() and p.name.split('-')[-1].isdigit() and verified(p,world)),key=lambda p:int(p.name.split('-')[-1]))
     for old in good[:-2]:shutil.rmtree(old)
    sync()
   return control
  def on_step_end(self,args,state,control,**kwargs):
   stop=time.monotonic()-self.start>=float(os.environ.get('CP101_TRAIN_SECONDS',max_seconds)) or time.monotonic()>=float(os.environ.get('CP101_TRAIN_END','inf'))
   if os.environ.get('CP101_MODE')=='1':
    import torch,torch.distributed as dist
    if dist.is_initialized():
     flag=torch.tensor(int(stop),device=args.device);dist.all_reduce(flag,op=dist.ReduceOp.MAX);stop=bool(flag.item())
    if state.global_step>=state.max_steps:control.should_save=True
   if stop:control.should_save=True;control.should_training_stop=True
   return control
 return Deadline()

def training_args(out,steps,batch,lr,seq=False):
 import torch
 from transformers import TrainingArguments,Seq2SeqTrainingArguments
 cls=Seq2SeqTrainingArguments if seq else TrainingArguments
 world=int(os.environ.get('WORLD_SIZE','1'));parallel=os.environ.get('CP101_MODE')=='1'
 if 4%world:raise ValueError('World size must divide original gradient accumulation')
 precision=os.environ.get('CP101_PRECISION','fp32') if parallel else None
 return cls(output_dir=str(out),max_steps=steps,per_device_train_batch_size=batch,per_device_eval_batch_size=batch,gradient_accumulation_steps=4//world,learning_rate=lr,weight_decay=.01,warmup_ratio=.05,logging_steps=10,eval_strategy='steps',eval_steps=100,save_strategy='steps',save_steps=int(os.environ.get('CP101_SAVE_STEPS','100')),save_total_limit=None if parallel else 2,seed=SEED,data_seed=SEED,report_to=[],fp16=precision=='fp16',bf16=(precision=='bf16') if parallel else torch.cuda.is_available() and torch.cuda.is_bf16_supported(),dataloader_num_workers=int(os.environ.get('CP101_LOADER_WORKERS','0')),ddp_find_unused_parameters=False if world>1 else None,save_safetensors=True,remove_unused_columns=True,optim='adamw_torch')

def train_t5(data,out,steps=1500,resume=None,require_gpu=True):
 from transformers import AutoModelForSeq2SeqLM,AutoTokenizer,Seq2SeqTrainer,DataCollatorForSeq2Seq,LogitsProcessor,LogitsProcessorList
 from datasets import Dataset
 from huggingface_hub import snapshot_download
 import torch
 out=Path(out);runtime(out,require_gpu);data=Path(data)
 root=Path(snapshot_download(T5_ID,revision=T5_REV,allow_patterns=['config.json','generation_config.json','pytorch_model.bin','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json','spiece.model','README.md']))
 assert sha(root/'tokenizer.json')==T5_SHA['tokenizer.json']
 assert sha(root/'pytorch_model.bin')=='90ddeb20517df53f91ecda2a310465ebdf2eef5e6115d4dad5602c35b8c941e8'
 tok=AutoTokenizer.from_pretrained(root,local_files_only=True);model=AutoModelForSeq2SeqLM.from_pretrained(root,local_files_only=True)
 assert model.config.vocab_size==32128
 contract={'model':T5_ID,'revision':T5_REV,'base_files':manifest(root),'data':json.loads((data/'data-contract.json').read_text()),'steps':steps,'batch':16,'grad_accum':4,'lr':1e-4,'seed':SEED,'targets':TARGETS}
 frozen_contract(out,contract,resume)
 def allowed(s):
  ids=tok(s,add_special_tokens=True)['input_ids'];return 2<=len(ids)<=256 and ids[-1]==1 and all(3<=x<32000 for x in ids[:-1])
 def ds(split):
  rows=read_jsonl(data/(split+'.jsonl'));kept=[r for r in rows if allowed(r['source']) and allowed(r['target'])];print(split,'kept',len(kept),'rejected OOV/limit',len(rows)-len(kept));assert kept
  return Dataset.from_list(kept).map(lambda r:dict(tok(r['source']),labels=tok(text_target=r['target'])['input_ids']),remove_columns=list(kept[0]))
 train,valid=ds('train'),ds('valid');args=training_args(out,steps,16,1e-4,True)
 trainer=Seq2SeqTrainer(model=model,args=args,train_dataset=train,eval_dataset=valid,data_collator=DataCollatorForSeq2Seq(tok,model=model),processing_class=tok,callbacks=[deadline_callback()])
 ck=latest_checkpoint(out);print('Resume checkpoint',ck)
 trainer.train(resume_from_checkpoint=ck);trainer.save_model(out/'model');tok.save_pretrained(out/'model');trainer.save_state();save(out/'training-log.json',trainer.state.log_history);save(out/'training-status.json',{'global_step':trainer.state.global_step,'target_steps':steps,'complete':trainer.state.global_step>=steps});finish(out)
 return out/'model'

def anchor_signature(s):
 # Deliberately conservative; semantic equivalence requires independent human labels.
 words=re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)?",s.lower().replace('’',"'"));expanded=[]
 for w in words:
  if w=='cannot':expanded.extend(['can','not'])
  elif w.endswith("n't"):expanded.extend([{"can't":'can',"won't":'will',"shan't":'shall'}.get(w,w[:-3]),'not'])
  else:expanded.append(w)
 return {'signed_numbers':re.findall(r'[+−-]?\d+(?:[.,]\d+)?',s),'technical_ids':re.findall(r'(?<![A-Za-z0-9])[A-Za-z]+[-_]?\d+[A-Za-z0-9_-]*(?![A-Za-z0-9])',s),'engineering_units':re.findall(r'(?<![A-Za-z0-9])(?:[+−-]?\d+(?:[.,]\d+)?)\s*(kV|mV|V|kA|mA|A|kHz|Hz|ms|s|kΩ|MΩ|Ω|ohms?|MW|kW|W|MVA|kVA|VA|%)(?![A-Za-z0-9])',s),'operational_terms':[w for w in words if w in {'open','closed','close','opens','closes','opened','trip','trips','tripped','reset','resets','energize','energized','deenergize','deenergized','enable','enabled','disable','disabled','block','blocked','unblock','unblocked'}], 'numbers':re.findall(r'\d+(?:[.,]\d+)?',s),'negative':[w for w in expanded if w in {'not','no','never','neither','nor','without'}],'modal':[w for w in expanded if w in {'can','could','must','may','might','shall','should','will','would'}],'terms':[w for w in expanded if w in {'relay','relays','transformer','transformers','breaker','breakers','voltage','current','trip','interlock','ground','earthing'}],'names':re.findall(r'(?<!^)(?<![.!?] )\b[A-Z][a-z]+\b',s)}

def semantic_training_rows(split):
 rows=[]
 for r in synthetic(split):
  s,t=r['source'],r['target'];g=r['group'];rows.append(dict(source=s,proposal=t,label=1,group=g))
  # Only explicit meaning-changing counterfactuals; avoid labeling mere tense grammar errors as meaning changes.
  for a,b in [('did not','did'),('must','may'),('already','not yet'),('checks','does not check'),(' is ready',' is not ready'),('two ','three ')]:
   if a in t:rows.append(dict(source=s,proposal=t.replace(a,b,1),label=0,group=g))
 return list({(r['source'],r['proposal'],r['label']):r for r in rows}.values())
def train_verifier(out,steps=1000,resume=None,require_gpu=True,reviewed_train=None,reviewed_valid=None):
 from transformers import AutoTokenizer,AutoModelForSequenceClassification,Trainer,DataCollatorWithPadding
 from datasets import Dataset
 from huggingface_hub import snapshot_download
 import numpy as np,torch
 out=Path(out);runtime(out,require_gpu)
 root=Path(snapshot_download(BERT_ID,revision=BERT_REV,allow_patterns=['config.json','vocab.txt','tokenizer.json','tokenizer_config.json','pytorch_model.bin','model.safetensors']))
 tok=AutoTokenizer.from_pretrained(root,local_files_only=True);model=AutoModelForSequenceClassification.from_pretrained(root,local_files_only=True,num_labels=2)
 train=semantic_training_rows('train');valid=semantic_training_rows('valid')
 for rows,path in [(train,reviewed_train),(valid,reviewed_valid)]:
  if path:
   for r in read_jsonl(path):
    assert r.get('reviewed') is True and r.get('reviewer') and r['label'] in (0,1);rows.append(r)
 def key(r):return (leakkey(r['source']),leakkey(r['proposal']))
 assert not({key(r) for r in train}&{key(r) for r in valid});assert not({r['group'] for r in train}&{r['group'] for r in valid})
 contract={'model':BERT_ID,'revision':BERT_REV,'base_files':manifest(root),'train_sha':digest(train),'valid_sha':digest(valid),'steps':steps,'lr':2e-5,'seed':SEED,'targets':TARGETS};frozen_contract(out,contract,resume)
 def ds(rows):
  return Dataset.from_list([dict(source=r['source'],proposal=r['proposal'],labels=r['label']) for r in rows]).map(lambda r:tok(r['source'],r['proposal'],truncation=True,max_length=256),remove_columns=['source','proposal'])
 tr,va=ds(train),ds(valid);trainer=Trainer(model=model,args=training_args(out,steps,16,2e-5),train_dataset=tr,eval_dataset=va,data_collator=DataCollatorWithPadding(tok),processing_class=tok,callbacks=[deadline_callback()])
 trainer.train(resume_from_checkpoint=latest_checkpoint(out));trainer.save_model(out/'model');tok.save_pretrained(out/'model');trainer.save_state();save(out/'training-log.json',trainer.state.log_history);save(out/'training-status.json',{'global_step':trainer.state.global_step,'target_steps':steps,'complete':trainer.state.global_step>=steps})
 logits=trainer.predict(va).predictions;prob=torch.softmax(torch.tensor(logits),dim=-1)[:,1].numpy();labels=np.array([r['label'] for r in valid]);cal=[]
 for t in [.5,.7,.8,.9,.95,.97,.99,.995]:
  yes=prob>=t;tp=int((yes&(labels==1)).sum());fp=int((yes&(labels==0)).sum());cal.append(dict(threshold=t,accepted=tp+fp,precision=tp/max(1,tp+fp),recall=tp/max(1,int((labels==1).sum())),unsafe_accepted=fp))
 ok=[x for x in cal if x['accepted']>=20 and x['precision']>=.99 and x['recall']>=.35];selected=max(ok,key=lambda x:x['recall']) if ok else None
 save(out/'calibration.json',{'metrics':cal,'selected':selected,'human_reviewed_validation':bool(reviewed_valid),'qualification':'UNVERIFIED; calibration not independent evidence'});finish(out)
 return out/'model'

def teacher_examples(split):
 out=[]
 for r in synthetic(split):
  # Training examples, never runtime templates. Correction is supplied by the verified upstream teacher.
  user={'level':r['level'],'learner':r['source'],'verified_correction':r['target'],'status':'unchanged' if r['source']==r['target'] else 'verified','request':'Объясни по-русски и задай короткий вопрос для практики.'}
  answer={'correction':r['target'],'explanation_ru':r['explanation'],'followup_en':'Can you make another sentence with the same pattern?','uncertain':False}
  out.append(dict(group=r['group'],messages=[{'role':'system','content':'You are Wolfie, a bilingual English teacher. Preserve meaning, do not invent corrections, explain in Russian at the given level. Return JSON.'},{'role':'user','content':json.dumps(user,ensure_ascii=False)},{'role':'assistant','content':json.dumps(answer,ensure_ascii=False)}]))
 return out

def train_qwen(out,steps=800,resume=None,require_gpu=True,reviewed_train=None,reviewed_valid=None,base_revision=None,pilot_only=True):
 from transformers import AutoTokenizer,AutoModelForCausalLM,Trainer,DataCollatorForSeq2Seq
 from peft import LoraConfig,get_peft_model
 from datasets import Dataset
 from huggingface_hub import snapshot_download,model_info
 import torch
 out=Path(out);runtime(out,require_gpu)
 if not pilot_only and not(reviewed_train and reviewed_valid):raise ValueError('Production research requires educator-reviewed dialogue and explanation train/validation sets')
 if resume:
  old=json.loads((Path(resume)/'contract.json').read_text());base_revision=old['revision']
 revision=base_revision or QWEN_REV
 assert re.fullmatch('[a-f0-9]{40}',revision)
 root=Path(snapshot_download(QWEN_ID,revision=revision,allow_patterns=['*.json','*.safetensors','*.txt','LICENSE','README.md']))
 tok=AutoTokenizer.from_pretrained(root,local_files_only=True);model=AutoModelForCausalLM.from_pretrained(root,local_files_only=True,torch_dtype=torch.float32)
 model.config.use_cache=False;model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=.05,target_modules=['q_proj','k_proj','v_proj','o_proj'],task_type='CAUSAL_LM'))
 train=teacher_examples('train');valid=teacher_examples('valid')
 for rows,path in [(train,reviewed_train),(valid,reviewed_valid)]:
  if path:
   for r in read_jsonl(path):
    assert r.get('reviewed') is True and r.get('reviewer');rows.append(r)
 def prompts(rows):return {digest([m for m in r['messages'] if m['role']!='assistant']) for r in rows}
 assert not(prompts(train)&prompts(valid));assert not({r['group'] for r in train}&{r['group'] for r in valid})
 contract={'model':QWEN_ID,'revision':revision,'base_files':manifest(root),'train_sha':digest(train),'valid_sha':digest(valid),'steps':steps,'lr':1e-4,'seed':SEED,'pilot_only':pilot_only,'lora':{'r':8,'alpha':16,'modules':['q_proj','k_proj','v_proj','o_proj']},'targets':TARGETS};frozen_contract(out,contract,resume)
 def ds(rows):
  result=[]
  for r in rows:
   msgs=r['messages'];assert msgs[-1]['role']=='assistant'
   prompt=tok.apply_chat_template(msgs[:-1],tokenize=True,add_generation_prompt=True)
   full=tok.apply_chat_template(msgs,tokenize=True,add_generation_prompt=False)
   if full[:len(prompt)]!=prompt:raise ValueError('Chat template boundary mismatch')
   if len(full)>768 or len(full)<=len(prompt):continue
   result.append(dict(input_ids=full,attention_mask=[1]*len(full),labels=[-100]*len(prompt)+full[len(prompt):]))
  assert result
  return Dataset.from_list(result)
 args=training_args(out,steps,2,1e-4);model.enable_input_require_grads();model.gradient_checkpointing_enable()
 trainer=Trainer(model=model,args=args,train_dataset=ds(train),eval_dataset=ds(valid),data_collator=DataCollatorForSeq2Seq(tok,label_pad_token_id=-100,pad_to_multiple_of=8),processing_class=tok,callbacks=[deadline_callback()])
 trainer.train(resume_from_checkpoint=latest_checkpoint(out));trainer.save_model(out/'adapter');sync()
 if rank0():
  tok.save_pretrained(out/'adapter');trainer.save_state();save(out/'training-log.json',trainer.state.log_history);save(out/'training-status.json',{'global_step':trainer.state.global_step,'target_steps':steps,'complete':trainer.state.global_step>=steps})
 sync()
 if os.environ.get('CP101_MODE')=='1':
  if rank0():finish(out)
  sync();return out/'adapter'
 # No claim of exact identity with original product GGUF; original source revision must be confirmed before promotion.
 model=model.merge_and_unload();model.config.use_cache=True;model.half().save_pretrained(out/'merged',safe_serialization=True);tok.save_pretrained(out/'merged');finish(out)
 return out/'merged'

def export_qwen(out):
 out=Path(out).resolve();merged=out/'merged';assert (merged/'config.json').exists()
 # Converter dependencies differ from the training stack. Use a disposable isolated CPU env.
 with tempfile.TemporaryDirectory(prefix='cp100-llama-') as tmp:
  root=Path(tmp)/'llama.cpp';venv=Path(tmp)/'converter'
  run('git','init',root);run('git','remote','add','origin','https://github.com/ggml-org/llama.cpp.git',cwd=root)
  run('git','fetch','--depth','1','origin',LLAMA_REV,cwd=root);run('git','checkout','--detach','FETCH_HEAD',cwd=root)
  assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==LLAMA_REV
  req=root/'requirements'/'requirements-convert_hf_to_gguf.txt'
  if not req.exists():raise RuntimeError('Pinned converter requirements unavailable; inspect exact source')
  run(sys.executable,'-m','venv',venv);py=venv/'bin/python'
  run(py,'-m','pip','install','--index-url','https://download.pytorch.org/whl/cpu','torch==2.6.0')
  run(py,'-m','pip','install','-r',req)
  run('cmake','-S',root,'-B',root/'build','-DGGML_CUDA=OFF','-DLLAMA_CURL=OFF','-DLLAMA_BUILD_TESTS=OFF','-DLLAMA_BUILD_EXAMPLES=OFF','-DLLAMA_BUILD_TOOLS=ON')
  run('cmake','--build',root/'build','--target','llama-quantize','-j','2')
  mobile=out/'mobile';mobile.mkdir(exist_ok=True);f16=mobile/'qwen-f16.gguf';q4=mobile/'qwen-q4_k_m.gguf'
  run(py,root/'convert_hf_to_gguf.py',merged,'--outfile',f16,'--outtype','f16');run(root/'build/bin/llama-quantize',f16,q4,'Q4_K_M')
  with q4.open('rb') as f:assert f.read(4)==b'GGUF'
  with (mobile/'converter-freeze.txt').open('w') as f:run(py,'-m','pip','freeze',stdout=f)
  save(mobile/'export.json',{'llama_revision':LLAMA_REV,'size':q4.stat().st_size,'size_baseline':491400032,'within_baseline_size':q4.stat().st_size<=491400032,'sha256':sha(q4),'qualification':'UNVERIFIED; requires native inference and human pedagogy evaluation'});finish(mobile)
 return q4

def export_t5(model_path,out,check_texts):
 import torch,numpy as np,onnx,onnxruntime as ort
 from transformers import AutoModelForSeq2SeqLM,AutoTokenizer
 from onnxruntime.quantization import quantize_dynamic,QuantType
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 model=AutoModelForSeq2SeqLM.from_pretrained(model_path,local_files_only=True).cpu().float().eval();tok=AutoTokenizer.from_pretrained(model_path,local_files_only=True)
 assert model.config.vocab_size==32128 and model.config.decoder_start_token_id==0 and model.config.eos_token_id==1
 class Encoder(torch.nn.Module):
  def __init__(self,m):super().__init__();self.m=m
  def forward(self,input_ids,attention_mask):return self.m.encoder(input_ids=input_ids,attention_mask=attention_mask,return_dict=False)[0]
 class Decoder(torch.nn.Module):
  def __init__(self,m):super().__init__();self.m=m
  def forward(self,input_ids,encoder_attention_mask,encoder_hidden_states):
   h=self.m.decoder(input_ids=input_ids,encoder_hidden_states=encoder_hidden_states,encoder_attention_mask=encoder_attention_mask,use_cache=False,return_dict=False)[0]
   if self.m.config.tie_word_embeddings:h=h*(self.m.model_dim**-0.5)
   return self.m.lm_head(h)
 x=tok('The relay is ready.',return_tensors='pt');enc=Encoder(model);dec=Decoder(model)
 with torch.no_grad():h=enc(x.input_ids,x.attention_mask)
 for name,module,args,inputs,outputs,axes in [('encoder_model',enc,(x.input_ids,x.attention_mask),['input_ids','attention_mask'],['hidden_states'],{'input_ids':{0:'batch',1:'source'},'attention_mask':{0:'batch',1:'source'},'hidden_states':{0:'batch',1:'source'}}),('init_decoder',dec,(torch.tensor([[0,3]]),x.attention_mask,h),['input_ids','encoder_attention_mask','encoder_hidden_states'],['logits'],{'input_ids':{0:'batch',1:'target'},'encoder_attention_mask':{0:'batch',1:'source'},'encoder_hidden_states':{0:'batch',1:'source'},'logits':{0:'batch',1:'target'}})]:
  fp=out/(name+'.onnx');quant=out/(name+'_quant.onnx')
  torch.onnx.export(module,args,fp,input_names=inputs,output_names=outputs,dynamic_axes=axes,opset_version=17,dynamo=False)
  onnx.checker.check_model(str(fp));quantize_dynamic(str(fp),str(quant),weight_type=QuantType.QInt8,op_types_to_quantize=['MatMul','Gemm','Gather']);onnx.checker.check_model(str(quant))
 tok.save_pretrained(out)
 if sha(out/'tokenizer.json')!=T5_SHA['tokenizer.json']:
  # Preserve original Android tokenizer exactly when equivalence has been verified; never silently alter token IDs.
  from huggingface_hub import hf_hub_download
  original=Path(hf_hub_download(T5_ID,'tokenizer.json',revision=T5_REV));assert sha(original)==T5_SHA['tokenizer.json']
  from tokenizers import Tokenizer
  a,b=Tokenizer.from_file(str(out/'tokenizer.json')),Tokenizer.from_file(str(original));assert a.get_vocab()==b.get_vocab() and all(a.encode(s).ids==b.encode(s).ids for s in check_texts)
  shutil.copyfile(original,out/'tokenizer.json')
 a=OrtT5(out,quant=False);b=OrtT5(out,quant=True)
 rows=[]
 for s in check_texts:
  z1,e1=a(s);z2,e2=b(s);ids=tok(s,return_tensors='pt');
  with torch.inference_mode():pt=tok.decode(model.generate(**ids,do_sample=False,num_beams=1,max_new_tokens=128)[0],skip_special_tokens=True).strip()
  rows.append({'source_sha256':digest(s),'pt_fp32_equal':e1 is None and z1==pt,'fp32_int8_equal':e1 is None and e2 is None and z1==z2,'errors':[e1,e2]})
 assert rows
 from huggingface_hub import hf_hub_download
 originals={}
 for name,expected in T5_SHA.items():
  f=Path(hf_hub_download(T5_ID,name,revision=T5_REV));assert sha(f)==expected;originals[name]=f.stat().st_size
 candidate={name:(out/name).stat().st_size for name in T5_SHA}
 save(out/'mobile-limits.json',{'original_bytes':originals,'candidate_bytes':candidate,'all_files_within_android_store_limit':all(x<=32*1024*1024 for x in candidate.values()),'no_growth':sum(candidate.values())<=sum(originals.values()),'scope':'existing GecModelStore 32 MiB cap; no automatic integration'})
 save(out/'export-parity.json',{'n':len(rows),'pt_fp32_equal':sum(r['pt_fp32_equal'] for r in rows),'fp32_int8_equal':sum(r['fp32_int8_equal'] for r in rows),'rows':rows,'qualification':'not promoted; Android and external accuracy required'});finish(out)
 return out

class OrtT5:
 def __init__(self,root,quant=True):
  import onnxruntime as ort
  from tokenizers import Tokenizer
  root=Path(root);tail='_quant.onnx' if quant else '.onnx';self.tok=Tokenizer.from_file(str(root/'tokenizer.json'));o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
  self.e=ort.InferenceSession(str(root/('encoder_model'+tail)),o,providers=['CPUExecutionProvider']);self.d=ort.InferenceSession(str(root/('init_decoder'+tail)),o,providers=['CPUExecutionProvider'])
 def __call__(self,s):
  import numpy as np
  try:
   ids=self.tok.encode(s).ids
   if not 2<=len(ids)<=256 or ids[-1]!=1 or not all(3<=i<32000 for i in ids[:-1]):raise ValueError('unsupported input')
   x=np.array([ids],dtype=np.int64);mask=np.ones_like(x);h=self.e.run(['hidden_states'],{'input_ids':x,'attention_mask':mask})[0];p=[0]
   for _ in range(128):
    v=self.d.run(['logits'],{'input_ids':np.array([p],dtype=np.int64),'encoder_attention_mask':mask,'encoder_hidden_states':h})[0][0,-1]
    if v.shape!=(32128,) or not np.isfinite(v).all():raise ValueError('logits')
    n=int(v.argmax())
    if n==1:
     t=self.tok.decode(p[1:],skip_special_tokens=True).strip()
     if not t:raise ValueError('empty')
     return t,None
    if not 3<=n<32000:raise ValueError('unsupported output')
    p.append(n)
   raise ValueError('no EOS')
  except Exception as e:return s,type(e).__name__+': '+str(e)

def export_verifier(model_path,out,examples):
 import torch,numpy as np,onnx,onnxruntime as ort
 from transformers import AutoTokenizer,AutoModelForSequenceClassification
 from onnxruntime.quantization import quantize_dynamic,QuantType
 out=Path(out);out.mkdir(parents=True,exist_ok=True);tok=AutoTokenizer.from_pretrained(model_path,local_files_only=True);model=AutoModelForSequenceClassification.from_pretrained(model_path,local_files_only=True).cpu().eval()
 class Wrapper(torch.nn.Module):
  def __init__(self,m):super().__init__();self.m=m
  def forward(self,input_ids,attention_mask,token_type_ids):return self.m(input_ids=input_ids,attention_mask=attention_mask,token_type_ids=token_type_ids).logits
 x=tok('The relay is open.','The relay is closed.',return_tensors='pt');names=['input_ids','attention_mask','token_type_ids'];fp=out/'verifier.onnx';q=out/'verifier_int8.onnx'
 torch.onnx.export(Wrapper(model),tuple(x[k] for k in names),fp,input_names=names,output_names=['logits'],dynamic_axes={**{k:{0:'batch',1:'sequence'} for k in names},'logits':{0:'batch'}},opset_version=17,dynamo=False)
 onnx.checker.check_model(str(fp));quantize_dynamic(str(fp),str(q),weight_type=QuantType.QInt8,op_types_to_quantize=['MatMul','Gemm','Gather']);onnx.checker.check_model(str(q));tok.save_pretrained(out)
 a=ort.InferenceSession(str(fp),providers=['CPUExecutionProvider']);b=ort.InferenceSession(str(q),providers=['CPUExecutionProvider']);delta=[];agreement=[]
 for r in examples:
  x=tok(r['source'],r['proposal'],return_tensors='np',truncation=True,max_length=256);pa=a.run(None,{k:x[k] for k in names})[0];pb=b.run(None,{k:x[k] for k in names})[0];delta.append(float(np.max(np.abs(pa-pb))));agreement.append(int(pa.argmax()==pb.argmax()))
 assert delta;save(out/'export-parity.json',{'n':len(delta),'class_agreement':sum(agreement),'max_logit_delta':max(delta),'qualification':'unverified; calibrate and independently test INT8, not just FP32'});finish(out)
 return out

def scorer_runtime(cache):
 cache=Path(cache);cache.mkdir(parents=True,exist_ok=True)
 # Original NUS M2Scorer 3.2, isolated Python 2 runtime, no rewrite of scoring logic.
 py=shutil.which('python2')
 if not py:
  name='pypy2.7-v7.3.20-linux64';arc=download('https://downloads.python.org/pypy/'+name+'.tar.bz2',cache/(name+'.tar.bz2'),'aa3bb92dbb529fa2d4920895b16d67a810b0c709207857d56cfe4a6e3b41e02a')
  base=cache/name
  if not (base/'bin/pypy').exists():
   # Python 3.12+ data filter rejects unsafe archive members.
   with tarfile.open(arc,'r:bz2') as t:t.extractall(cache,filter='data')
  py=str(base/'bin/pypy');run(py,'--version')
 arc=download(URLS['m2'],cache/'m2scorer.tar.gz',ARCHIVE_SHA['m2']);dest=cache/'m2scorer';dest.mkdir(exist_ok=True)
 with tarfile.open(arc,'r:gz') as t:
  for m in t.getmembers():
   p=Path(m.name)
   if not m.isfile() or p.suffix!='.py':continue
   if p.is_absolute() or '..' in p.parts or m.size>4*1024*1024:raise ValueError('unsafe scorer member')
   q=dest/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(t.extractfile(m).read())
 candidates=list(dest.rglob('m2scorer.py'));assert len(candidates)==1
 return py,candidates[0]
def write_lines(p,rows):
 if any('\n' in s or '\r' in s for s in rows):raise ValueError('one sentence per line required')
 Path(p).write_text(''.join(s+'\n' for s in rows),encoding='utf-8')
def run_capture(args,log):
 p=subprocess.run(list(map(str,args)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);Path(log).write_text(p.stdout,encoding='utf-8');p.check_returncode();return p.stdout

def evaluate(data,t5_mobile,verifier_mobile,verifier_calibration,out,reviewed_predictions=None,repo_dir=None):
 import numpy as np,onnxruntime as ort
 from huggingface_hub import hf_hub_download
 from transformers import AutoTokenizer
 from nltk.tokenize import TreebankWordDetokenizer,TreebankWordTokenizer
 out=Path(out);out.mkdir(parents=True,exist_ok=True);data=Path(data)
 contract=json.loads((data/'data-contract.json').read_text());bench=json.loads((data/'benchmarks.json').read_text());assert sha(data/'benchmarks.json')==contract['benchmarks_sha256'];results={}
 for split in ('train','valid','test'):assert sha(data/(split+'.jsonl'))==contract['split_sha256'][split]
 base=out/'baseline-original';base.mkdir(exist_ok=True)
 for name,expected in T5_SHA.items():
  p=Path(hf_hub_download(T5_ID,name,revision=T5_REV));assert sha(p)==expected;shutil.copyfile(p,base/name)
 a=OrtT5(base);b=OrtT5(t5_mobile)
 if repo_dir is None:
  repo_dir=out/'source';
  if not repo_dir.exists():run('git','clone','--filter=blob:none','--no-checkout','https://github.com/19wolfalone92/English.git',repo_dir)
  run('git','checkout','--detach',REPO_REV,cwd=repo_dir)
 repo_dir=Path(repo_dir);assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo_dir,text=True).strip()==REPO_REV
 gate=repo_dir/'scripts/cp99_gec_eval.mjs';assert gate.is_file()
 if not shutil.which('node'):raise RuntimeError('Node.js required for exact product hybrid comparison')
 vt=AutoTokenizer.from_pretrained(verifier_mobile,local_files_only=True);vs=ort.InferenceSession(str(Path(verifier_mobile)/'verifier_int8.onnx'),providers=['CPUExecutionProvider']);cal=json.loads(Path(verifier_calibration).read_text());assert cal.get('model_sha256')==sha(Path(verifier_mobile)/'verifier_int8.onnx');selected=cal['selected'];threshold=selected['threshold'] if selected else None
 detok=TreebankWordDetokenizer();tb=TreebankWordTokenizer();blinded=[]
 def infer(name,src,original):
  sets={};errors={}
  for label,model in [('baseline',a),('candidate',b)]:
   rows=[];start=time.monotonic()
   for i,s in enumerate(src):
    z,e=model(s);rows.append({'index':i,'source':s,'output':z,'error':e})
   errors[label]=sum(r['error'] is not None for r in rows)
   save(out/(name+'-'+label+'-inference.json'),rows)
   inp=out/(name+'-'+label+'-inference.json');dest=out/(name+'-'+label+'-decisions.json');run('node',gate,inp,dest)
   decisions=json.loads(dest.read_text());assert len(decisions)==len(src) and [r['index'] for r in decisions]==list(range(len(src)))
   sets[label+'-t5']=[r['output'] for r in rows];sets[label+'-hybrid']=[r['hybrid'] for r in decisions]
   if label=='candidate':
    candidate=[]
    for r,d in zip(rows,decisions):
     s,z=r['source'],r['output'];h=d['hybrid']
     # Existing approved rule-supported edits are retained; model-only edits need a calibrated verifier.
     if h==s and not r['error'] and z!=s and threshold is not None and anchor_signature(s)==anchor_signature(z):
      full=vt(s,z,return_tensors='np',truncation=False)
      if full['input_ids'].shape[1]<=256 and vt.unk_token_id not in full['input_ids']:
       logits=vs.run(None,{k:full[k] for k in ('input_ids','attention_mask','token_type_ids')})[0][0];p=np.exp(logits-logits.max());p=float(p[1]/p.sum())
       if p>=threshold:h=z
     candidate.append(h)
    sets['candidate-verifier-hybrid']=candidate
   print(name,label,'inference seconds',round(time.monotonic()-start,2),'errors',errors[label])
  for label,hyp in sets.items():
   assert len(hyp)==len(src);write_lines(out/(name+'-'+label+'.raw'),hyp)
   if original is not None:write_lines(out/(name+'-'+label+'.hyp'),[o if h==s else ' '.join(tb.tokenize(h)) for o,s,h in zip(original,src,hyp)])
   for i,(s,h) in enumerate(zip(src,hyp)):
    if name=='independent-human' and h!=s:
     rid=digest([name,i,s,h]);blinded.append({'id':rid,'source':s,'proposal':h})
  return sets,errors
 if bench:
  py,m2=scorer_runtime(out/'scorers')
  for name in ('conll14','fce-test'):
   if name not in bench:continue
   txt=bench[name]['m2'];gold=out/(name+'.m2');gold.write_text(txt,encoding='utf-8');orig=[x.splitlines()[0][2:] for x in m2_blocks(txt)];src=[detok.detokenize(x.split()) for x in orig];sets,errors=infer(name,src,orig);metrics={}
   for label in sets:
    hyp=out/(name+'-'+label+'.hyp');log=run_capture([py,m2,hyp,gold],out/(name+'-'+label+'-m2.log'));vals=[float(re.search(k+r'\s*:\s*([0-9.]+)',log).group(1)) for k in ('Precision','Recall','F_0.5')];metrics[label]=dict(zip(('precision','recall','f05'),vals))
    if name=='fce-test':
     source=out/(name+'.src');write_lines(source,orig);hm=out/(name+'-'+label+'.m2');run('errant_parallel','-orig',source,'-cor',hyp,'-out',hm);run_capture(['errant_compare','-hyp',hm,'-ref',gold],out/(name+'-'+label+'-errant.log'))
   results[name]={'n':len(src),'errors':errors,'metrics':metrics,'source_roundtrip_equal':sum(' '.join(tb.tokenize(s))==o for s,o in zip(src,orig)),'tokenization':'Treebank detokenize/retokenize; unchanged source preserved; changed text may differ from original spaCy tokenization'}
  if 'jfleg' in bench:
   j=bench['jfleg'];src=j['source'];sets,errors=infer('jfleg',src,None);source=out/'jfleg.src';write_lines(source,src);refs=[]
   for i,r in enumerate(j['references']):p=out/f'jfleg.ref{i}';write_lines(p,r);refs.append(p)
   gleu=download(f'https://raw.githubusercontent.com/keisks/jfleg/{JFLEG_REV}/eval/gleu.py',out/'scorers/gleu.py');metrics={}
   for label in sets:
    log=run_capture([sys.executable,gleu,'-r',*refs,'-s',source,'--hyp',out/('jfleg-'+label+'.raw')],out/('jfleg-'+label+'-gleu.log'));metrics[label]=log.strip()
   results['jfleg']={'n':len(src),'errors':errors,'official_gleu_logs':metrics}
  if 'bea-blind' in bench:
   orig=bench['bea-blind']['source'];src=[detok.detokenize(x.split()) for x in orig];sets,errors=infer('bea2019',src,orig)
   results['bea2019']={'n':len(src),'errors':errors,'qualification':'UNVERIFIED; submit *.hyp to official Codabench; hidden gold not locally available'}
 # Independent A0–B2 examples require genuine external educator annotation.
 rows=[r for r in read_jsonl(data/'test.jsonl') if r['corpus']=='independent-human'];reviews={}
 if rows:
  sets,errors=infer('independent-human',[r['source'] for r in rows],None);results['independent-human']={}
  for label,hyp in sets.items():
   clean=[(r,h) for r,h in zip(rows,hyp) if r['source']==r['target']];changed=[(i,r,h) for i,(r,h) in enumerate(zip(rows,hyp)) if r['source']!=h];results['independent-human'][label]={'n':len(rows),'clean_n':len(clean),'clean_false_rate':sum(h!=r['source'] for r,h in clean)/len(clean) if clean else None,'changed_n':len(changed),'exact_reference_rate':sum(h==r['target'] for r,h in zip(rows,hyp))/len(rows),'meaning':'UNVERIFIED'}
   if reviewed_predictions:
    reviewed=read_jsonl(reviewed_predictions);assert len({r['id'] for r in reviewed})==len(reviewed);rev={r['id']:r for r in reviewed};ids=[digest(['independent-human',i,r['source'],h]) for i,r,h in changed];matched=[rev[k] for k in ids if k in rev and rev[k].get('reviewer') and rev[k].get('reviewed') is True and type(rev[k].get('meaning_preserved')) is bool];n=len(ids)
    results['independent-human'][label].update(reviewed=len(matched),meaning=sum(r['meaning_preserved'] for r in matched)/n if n and len(matched)==n else 'UNVERIFIED')
 else:results['independent-human']={'status':'BLOCKED: independent educator dataset absent'}
 blinded=list({r['id']:r for r in blinded}.values());random.Random(SEED).shuffle(blinded);write_jsonl(out/'blind-semantic-review.jsonl',blinded)
 results['targets']=TARGETS;results['qualification']='NO GO pending all independent tests, official BEA score, semantic review, integration and physical Android; no auto promotion';save(out/'evaluation.json',results);finish(out);return results

def calibrate_int8(verifier_mobile,reviewed_valid=None):
 import numpy as np,onnxruntime as ort
 from transformers import AutoTokenizer
 root=Path(verifier_mobile);tok=AutoTokenizer.from_pretrained(root,local_files_only=True);s=ort.InferenceSession(str(root/'verifier_int8.onnx'),providers=['CPUExecutionProvider']);rows=semantic_training_rows('valid')
 if reviewed_valid:
  for r in read_jsonl(reviewed_valid):
   assert r.get('reviewed') is True and r.get('reviewer') and r['label'] in (0,1);rows.append(r)
 prob=[];labels=[]
 for r in rows:
  x=tok(r['source'],r['proposal'],return_tensors='np',truncation=False)
  if x['input_ids'].shape[1]>256 or tok.unk_token_id in x['input_ids']:p=-1
  else:
   v=s.run(None,{k:x[k] for k in ('input_ids','attention_mask','token_type_ids')})[0][0];v=np.exp(v-v.max());p=float(v[1]/v.sum())
  prob.append(p);labels.append(r['label'])
 prob=np.array(prob);labels=np.array(labels);cal=[]
 for t in [.5,.7,.8,.9,.95,.97,.99,.995]:
  yes=prob>=t;tp=int((yes&(labels==1)).sum());fp=int((yes&(labels==0)).sum());cal.append(dict(threshold=t,accepted=tp+fp,precision=tp/max(1,tp+fp),recall=tp/max(1,int((labels==1).sum())),unsafe_accepted=fp))
 ok=[x for x in cal if x['accepted']>=20 and x['precision']>=.99 and x['recall']>=.35];selected=max(ok,key=lambda x:x['recall']) if ok else None
 save(root/'calibration.json',{'metrics':cal,'selected':selected,'human_reviewed_validation':bool(reviewed_valid),'model_sha256':sha(root/'verifier_int8.onnx'),'scope':'INT8 calibration only; not independent qualification'});finish(root)
 return selected

def evaluate_qwen(out,independent=None,reviewed_train=None,reviewed_valid=None):
 from transformers import AutoTokenizer,AutoModelForCausalLM
 from huggingface_hub import snapshot_download
 import torch
 out=Path(out);c=json.loads((out/'contract.json').read_text());revision=c['revision']
 if not independent:
  save(out/'pedagogy-evaluation.json',{'status':'BLOCKED','reason':'independent educator-reviewed dialogue and CEFR benchmark absent'});return
 tests=read_jsonl(independent);assert tests and all(r.get('reviewed') is True and r.get('reviewer') and r.get('level') in ('A0','A1','A2','B1','B2') for r in tests)
 def promptkey(r):return digest([m for m in r['messages'] if m['role']!='assistant'])
 tr=teacher_examples('train')+teacher_examples('valid')
 for path in (reviewed_train,reviewed_valid):
  if path:tr.extend(read_jsonl(path))
 assert not({promptkey(r) for r in tr}&{promptkey(r) for r in tests})
 assert not({r['group'] for r in tr}&{r['group'] for r in tests})
 base=snapshot_download(QWEN_ID,revision=revision,allow_patterns=['*.json','*.safetensors','*.txt','LICENSE','README.md']);blind=[]
 for label,path in [('baseline',base),('lora-merged',out/'merged')]:
  tok=AutoTokenizer.from_pretrained(path,local_files_only=True);model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32).eval().to('cuda' if torch.cuda.is_available() else 'cpu');rows=[]
  for i,r in enumerate(tests):
   messages=[m for m in r['messages'] if m['role']!='assistant'];prompt=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True);x=tok(prompt,return_tensors='pt',add_special_tokens=False).to(model.device)
   start=time.monotonic()
   with torch.inference_mode():ids=model.generate(**x,max_new_tokens=256,do_sample=False)
   answer=tok.decode(ids[0,x['input_ids'].shape[1]:],skip_special_tokens=True).strip();rid=digest([i,messages,answer]);rows.append({'id':rid,'model':label,'latency_s':time.monotonic()-start,'answer_sha256':digest(answer)});blind.append({'id':rid,'level':r['level'],'messages':messages,'answer':answer,'reference':r.get('reference')})
  write_jsonl(out/('pedagogy-'+label+'.jsonl'),rows);del model
  if torch.cuda.is_available():torch.cuda.empty_cache()
 random.Random(SEED).shuffle(blind);write_jsonl(out/'pedagogy-blind-review.jsonl',list({r['id']:r for r in blind}.values()));save(out/'pedagogy-evaluation.json',{'status':'UNVERIFIED','n_per_model':len(tests),'review_dimensions':['grammatical correctness','meaning','Russian explanation','CEFR adaptation','dialogue coherence','calibrated uncertainty'],'scope':'PT before/after; exact original GGUF and new GGUF native evaluation remain required'})
