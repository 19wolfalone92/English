"""CP110 GLEU-only retry; original JFLEG scorer, no model inference."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def lines(p,values):P(p).write_text(''.join(v.replace('\r',' ').replace('\n',' ')+'\n' for v in values))
r=[json.loads(l) for p in sorted(P('research/cp104/evidence/jfleg').glob('rows_*.jsonl')) for l in p.read_text().splitlines() if l.strip()]
assert len(r)==len({x['id'] for x in r})==730
for x in r:
 d=x.pop('row_digest');assert d==hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 x['beam_top']=max(x['beam_raw'],key=lambda z:z['logp'])['text'] if x['beam_raw'] else x['source']
root=P('cp110-gleu');root.mkdir(exist_ok=True);src=root/'source.txt';lines(src,[x['source'] for x in r])
refs=[root/f'ref{i}.txt' for i in range(4)]
for i,p in enumerate(refs):lines(p,[x['references'][i] for x in r])
fields=('source','t5','beam_top','cp102','syntax_independent')
hyps=[root/(f+'.hyp') for f in fields]
for f,h in zip(fields,hyps):lines(h,[x[f] for x in r])
raw=subprocess.check_output([sys.executable,'jfleg/eval/gleu.py','-r',*map(str,refs),'-s',str(src),'--hyp',*map(str,hyps)],text=True)
print('CP110_GLEU '+json.dumps(dict(n=len(r),fields=list(fields),raw=raw,source_sha=sha(src),reference_sha=[sha(p) for p in refs],hyp_sha={f:sha(h) for f,h in zip(fields,hyps)},scorer_sha=sha('jfleg/eval/gleu.py'),beam_fallback=sum(not x['beam_raw'] for x in r))),flush=True)
for expect in ('0.382695','0.384919','0.386804','0.388642'):assert expect in raw,(expect,raw)
