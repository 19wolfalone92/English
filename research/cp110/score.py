"""CP110: official scoring of saved outputs only; disclosed research data."""
import collections, hashlib, json, pathlib, subprocess, sys
import errant
P=pathlib.Path
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def log(k,x):print(k+' '+json.dumps(x,ensure_ascii=False,sort_keys=True),flush=True)
def lines(p,values):P(p).write_text(''.join(v.replace('\r',' ').replace('\n',' ')+'\n' for v in values))
def load(mode):
 rows=[json.loads(l) for p in sorted(P('research/cp104/evidence',mode).glob('rows_*.jsonl')) for l in p.read_text().splitlines() if l.strip()]
 assert len(rows)==len({r['id'] for r in rows})=={'cweb':192,'jfleg':730}[mode]
 for r in rows:
  d=r.pop('row_digest'); assert d==hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  r['beam_top']=max(r['beam_raw'],key=lambda x:x['logp'])['text'] if r['beam_raw'] else r['source']
 return rows
a=errant.load('en')
s=a.parse('She go to school .',tokenise=False);t=a.parse('She goes to school .',tokenise=False)
ed=a.annotate(s,t);assert any(x.o_start==1 and x.o_end==2 and x.c_str=='goes' for x in ed)
log('CP110_SMOKE',[(x.o_start,x.o_end,x.c_str,x.type) for x in ed])
root=P('cp110-out');root.mkdir(exist_ok=True)
gold={}
for d,h in [('G','0469935194e2220d0f9cc4f7d629aa2e5568585e8ba7d45ca2fb90018ff0314e'),('S','9e63a88b946c400199ef14c80eeb127b39650570c864ea9ac481c69259f763a0')]:
 p=P('cweb/data/m2',f'CWEB-{d}.test.m2');assert sha(p)==h
 for i,b in enumerate(p.read_text().strip().split('\n\n')):gold[f'cweb-{d}-{i:05d}']=b
fields=('t5','beam_top','cp102','syntax_independent')
r=load('cweb');orig=root/'source.tok';ref=root/'gold.m2';lines(orig,[gold[x['id']].splitlines()[0][2:] for x in r]);ref.write_text(''.join(gold[x['id']]+'\n\n' for x in r))
for f in fields:
 h=root/(f+'.tok');m=root/(f+'.m2')
 lines(h,[gold[x['id']].splitlines()[0][2:] if x[f]==x['source'] else ' '.join(t.text for t in a.parse(x[f],tokenise=True)) for x in r])
 subprocess.run(['errant_parallel','-orig',str(orig),'-cor',str(h),'-out',str(m)],check=True)
 raw=subprocess.check_output(['errant_compare','-hyp',str(m),'-ref',str(ref)],text=True)
 cat=subprocess.check_output(['errant_compare','-hyp',str(m),'-ref',str(ref),'-cat','3'],text=True)
 expected={'t5':'18\t148\t30','cp102':'0\t1\t38','syntax_independent':'0\t1\t38'}
 if f in expected:assert expected[f] in raw,(f,raw)
 log('CP110_ERRANT',dict(field=f,n=len(r),raw=raw,categories=cat,hyp_sha=sha(m),gold_sha=sha(ref),beam_fallback=sum(not x['beam_raw'] for x in r)))
r=load('jfleg');src=root/'jfleg.src';lines(src,[x['source'] for x in r])
refs=[root/f'ref{i}.txt' for i in range(4)]
for i,p in enumerate(refs):lines(p,[x['references'][i] for x in r])
for f in ('source',)+fields:
 h=root/(f+'.hyp');lines(h,[x[f] for x in r])
 raw=subprocess.check_output([sys.executable,'jfleg/eval/gleu.py','-r',*map(str,refs),'-s',str(src),'--hyp',str(h),'-n','4','--iter','500'],text=True)
 expected={'source':'0.382695','t5':'0.384919','cp102':'0.386804','syntax_independent':'0.388642'}
 if f in expected:assert expected[f] in raw,(f,raw)
 log('CP110_GLEU',dict(field=f,n=len(r),raw=raw,hyp_sha=sha(h),beam_fallback=sum(not x['beam_raw'] for x in r)))
