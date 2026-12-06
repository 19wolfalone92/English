"""Fixed CP110 diagnostic evaluator, no model-training or threshold mutation."""
import collections,hashlib,json,pathlib,subprocess,sys,unicodedata
import errant
P=pathlib.Path
def norm(x):return ' '.join(unicodedata.normalize('NFC',x).split())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def load(p):return [json.loads(l) for l in P(p).read_text().splitlines() if l.strip()]
def lines(p,ss):P(p).write_text(''.join(s.replace('\r',' ').replace('\n',' ')+'\n' for s in ss))
def stats(t,p,n):return dict(tp=t,fp=p,fn=n,precision=t/(t+p) if t+p else None,recall=t/(t+n) if t+n else None,f05=1.25*t/(1.25*t+p+.25*n) if t+p+n else None)
def gold_cweb(root):
 d={}
 for domain,h in [('G','0469935194e2220d0f9cc4f7d629aa2e5568585e8ba7d45ca2fb90018ff0314e'),('S','9e63a88b946c400199ef14c80eeb127b39650570c864ea9ac481c69259f763a0')]:
  p=P(root)/'data/m2'/f'CWEB-{domain}.test.m2';assert sha(p)==h
  for i,b in enumerate(p.read_text().strip().split('\n\n')):
   ls=b.splitlines();g=collections.defaultdict(set)
   for l in ls[1:]:
    if l.startswith('A '):
     z=l[2:].split('|||');a,e=map(int,z[0].split());g[z[-1]]
     if a>=0 and z[1] not in ('noop','UNK','Um'):g[z[-1]].add((a,e,'' if z[2]=='-NONE-' else z[2]))
   d[f'cweb-{domain}-{i:05d}']=(ls[0][2:],list(g.values()),b)
 return d
def evaluate(rows_path,preds_path,cweb_root,out):
 rows=load(rows_path);pr=load(preds_path);pred={}
 for x in pr:
  y=pred.setdefault(x['id'],{});assert not(set(y)&set(x['variants']));y.update(x['variants'])
 assert set(pred)=={x['id'] for x in rows}
 names=['stored_greedy','stored_beam3','stored_syntax','base_greedy','base_beam4','base_diverse8','adapted_greedy','adapted_beam4']
 a=errant.load('en');gold=gold_cweb(cweb_root);result={}
 def eset(s,t):
  if norm(t)==norm(s.text):return set()
  t=a.parse(t,tokenise=True);t=a.parse(' '.join(x.text for x in t),tokenise=False)
  return {(x.o_start,x.o_end,x.c_str) for x in a.annotate(s,t)}
 for corpus in ['cweb','jfleg']:
  rs=[r for r in rows if r['corpus']==corpus];assert len(rs)==32
  result[corpus]={}
  for name in names:
   count=collections.Counter();lat=[];pairs=0
   for r in rs:
    s=r['source'];ref=r['references']
    if name=='stored_greedy':pool=[r['t5']];err=r['error']
    elif name=='stored_beam3':pool=[x['text'] for x in sorted(r['beam_raw'],key=lambda x:-x['logp'])] or [s];err=r['beam_error']
    elif name=='stored_syntax':pool=[r['syntax_independent']];err=None
    else:
     z=pred[r['id']][name];pool=z['pool'];err=z['error'];lat.append(z['seconds'])
    count['rows']+=1;count['errors']+=int(bool(err));count['unique_candidates']+=len(set(pool));top=pool[0]
    count['changed']+=int(norm(top)!=norm(s))
    if r['clean_proxy']=='all-unchanged':
     count['clean']+=1;count['clean_changed']+=int(norm(top)!=norm(s))
    if corpus=='cweb':src=a.parse(gold[r['id']][0],tokenise=False);gs=gold[r['id']][1]
    else:
     src=a.parse(' '.join(t.text for t in a.parse(s,tokenise=True)),tokenise=False)
     gs=[set() if norm(x)==norm(s) else eset(src,x) for x in ref]
    def edits(z):return set() if norm(z)==norm(s) else eset(src,z)
    ps=[edits(z) for z in pool];p=ps[0]
    for g in gs:
     pairs+=1;count['gold']+=len(g);count['tp']+=len(g&p);count['fp']+=len(p-g);count['fn']+=len(g-p)
     un=set().union(*(g&q for q in ps));count['oracle_tp']+=len(un)
     b=max(ps,key=lambda q:(len(g&q),-len(q-g)));count['best_tp']+=len(g&b);count['best_fp']+=len(b-g);count['best_fn']+=len(g-b)
   lat=sorted(lat);c=count
   result[corpus][name]=dict(counts=dict(c),pairs=pairs,top=stats(c['tp'],c['fp'],c['fn']),atomic=stats(c['oracle_tp'],0,c['gold']-c['oracle_tp']),whole=stats(c['best_tp'],c['best_fp'],c['best_fn']),clean_false_rate=c['clean_changed']/c['clean'] if c['clean'] else None,latency_p50=lat[len(lat)//2] if lat else None,latency_p95=lat[max(0,(95*len(lat)+99)//100-1)] if lat else None)
 P(out).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print('CP110_GENERATOR_EVAL '+json.dumps(result,sort_keys=True),flush=True)
 return result
if __name__=='__main__':evaluate(*sys.argv[1:])
