"""Independent fixed evaluator; no training or threshold selection."""
import pathlib,subprocess,sys,json
from data import regression,log,sha
P=pathlib.Path
sys.path.insert(0,'research/cp110')
from generator_eval import gold_cweb,lines
def official(rows,preds,root):
 import errant
 root=P(root);root.mkdir(exist_ok=True,parents=True)
 a=errant.load('en');gold=gold_cweb('cweb')
 out={}
 c=[r for r in rows if r['corpus']=='cweb']
 j=[r for r in rows if r['corpus']=='jfleg']
 orig=root/'cweb.src';ref=root/'cweb.gold.m2'
 lines(orig,[gold[r['id']][0] for r in c]);ref.write_text(''.join(gold[r['id']][2]+'\n\n' for r in c))
 src=root/'jfleg.src';lines(src,[r['source'] for r in j])
 refs=[root/f'ref{i}' for i in range(4)]
 for i,p in enumerate(refs):lines(p,[r['references'][i] for r in j])
 for name,p in preds.items():
  assert set(p)=={r['id'] for r in rows}
  h=root/(name+'.tok');m=root/(name+'.m2');jh=root/(name+'.hyp')
  lines(h,[gold[r['id']][0] if p[r['id']]==r['source'] else ' '.join(t.text for t in a.parse(p[r['id']],tokenise=True)) for r in c])
  subprocess.run(['errant_parallel','-orig',str(orig),'-cor',str(h),'-out',str(m)],check=True)
  raw=subprocess.check_output(['errant_compare','-hyp',str(m),'-ref',str(ref)],text=True)
  lines(jh,[p[r['id']] for r in j])
  gleu=subprocess.check_output([sys.executable,'jfleg/eval/gleu.py','-r',*map(str,refs),'-s',str(src),'--hyp',str(jh),'-n','4','--iter','500'],text=True)
  clean=[r for r in rows if r['clean_proxy']=='all-unchanged'];need=[r for r in rows if r['clean_proxy']=='all-different']
  out[name]=dict(cweb_n=len(c),jfleg_n=len(j),errant=raw,gleu=gleu,clean_proxy_n=len(clean),clean_proxy_changed=sum(p[r['id']]!=r['source'] for r in clean),needed_proxy_n=len(need),coverage=sum(p[r['id']]!=r['source'] for r in rows)/len(rows),m2_sha256=sha(m),gleu_hyp_sha256=sha(jh),semantic='UNVERIFIED')
  log('OFFICIAL',dict(name=name,**out[name]))
 return out
