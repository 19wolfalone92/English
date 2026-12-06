"""CP111 research-only: BLiMP CC BY 4.0 grammar labels, not semantic gold.
Warstadt et al. (2020), https://github.com/alexwarstadt/blimp.
Never train or calibrate on CP104/CP110 disclosed regression rows."""
import hashlib,json,pathlib,re,unicodedata,collections
P=pathlib.Path
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def log(k,x):print('CP111_'+k+' '+json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False),flush=True)
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def key(s):return ''.join(c for c in norm(s) if c.isalnum())
def shingles(s):
 w=re.findall(r"\w+",norm(s));return set(zip(w,w[1:],w[2:]))
def regression():
 rows=[]
 for c in ('cweb','jfleg'):
  rs=[json.loads(l) for p in sorted(P('research/cp104/evidence',c).glob('rows_*.jsonl')) for l in p.read_text().splitlines() if l.strip()]
  assert len(rs)==len({r['id'] for r in rs})=={'cweb':192,'jfleg':730}[c]
  for r in rs:
   assert r.pop('row_digest')==digest(r);r['corpus']=c
  rows+=rs
 return rows
def splits(rows):
 paths=sorted(P('blimp/data').glob('*.jsonl'))
 assert len(paths)==67
 prior=sorted(paths,key=lambda p:hashlib.sha256(('CP110-42:'+p.name).encode()).hexdigest())[:12]
 rest=sorted(set(paths)-set(prior),key=lambda p:digest(['CP111-family-v1',p.name]))
 groups={'REGRESSION_BLIMP':prior,'CALIBRATION':rest[:9],'DEVELOPMENT':rest[9:17],'TRAIN':rest[17:]}
 seen=set(); index=collections.defaultdict(set); texts={}
 def add(s):
  k=key(s);seen.add(k);g=shingles(s);texts[k]=g
  for x in g:index[x].add(k)
 def blocked(s):
  if key(s) in seen:return True
  g=shingles(s)
  if not g:return False
  near=set().union(*(index[x] for x in g))
  return any(len(g&texts[k])/len(g|texts[k])>=.8 for k in near if texts[k])
 for r in rows:
  for s in [r['source']]+r['references']:add(s)
 selected={};removed={};family_counts={}
 for split,fs in groups.items():
  rs=[];rejected=0;limit={'TRAIN':96,'DEVELOPMENT':32,'CALIBRATION':32,'REGRESSION_BLIMP':16}[split]
  for p in fs:
   raw=[json.loads(l) for l in p.read_text().splitlines() if l.strip()]
   raw.sort(key=lambda r:digest(['CP111-row-v1',p.name,r['sentence_good'],r['sentence_bad']]))
   count=0
   for r in raw:
    g,b=r['sentence_good'],r['sentence_bad']
    if key(g)==key(b) or blocked(g) or blocked(b):rejected+=1;continue
    x=dict(source_sentence=b,reference_correction=g,error_type=r.get('linguistics_term'),cefr_level=None,semantic_preservation=None,correction_necessity='grammar_pair_label',style_only=None,source_id=p.stem+':'+str(r['pairID']),dataset_id='BLiMP@3e56b06fcabca9b30822fc66435fca6b1aa40bb1',family_id=p.stem,split_id=split,label_provenance='linguist-authored templates; grammatical acceptability only')
    rs.append(x);add(g);add(b);count+=1
    if count==limit:break
   family_counts[p.stem]=count
  selected[split]=rs;removed[split]=rejected
 assert all(selected.values())
 for a,fs in groups.items():
  assert not any(set(fs)&set(v) for b,v in groups.items() if a!=b)
 assert len({r['source_id'] for rs in selected.values() for r in rs})==sum(map(len,selected.values()))
 manifest=dict(counts={k:len(v) for k,v in selected.items()},digests={k:digest(v) for k,v in selected.items()},families={k:[p.stem for p in v] for k,v in groups.items()},file_sha256={p.name:sha(p) for p in paths},rejected=removed,family_counts=family_counts,regression_digest=digest(rows),exact_normalized_overlap=0,near_filter='token-trigram Jaccard >= .8; no semantic paraphrase or pretraining guarantee',sealed_test=None,license='CC BY 4.0; Warstadt et al. 2020')
 return selected,manifest
def pool(r):
 return list(dict.fromkeys([r['source'],r['t5']]+[x['text'] for x in sorted(r['beam_raw'],key=lambda x:-x['logp'])]+[r['cp102'],r['syntax_independent']]))
def selected64(rows):
 return [r for c in ('cweb','jfleg') for r in sorted([q for q in rows if q['corpus']==c],key=lambda q:hashlib.sha256(('CP110-fixed-42:'+q['id']).encode()).hexdigest())[:32]]
