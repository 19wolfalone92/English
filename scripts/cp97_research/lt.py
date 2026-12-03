import json,base64,subprocess,statistics,resource,sys
from pathlib import Path
from nltk.tokenize import TreebankWordDetokenizer
dt=TreebankWordDetokenizer()
sel=json.loads(Path('selection.json').read_text())
src=Path('jfleg-external/test/test.src').read_text().splitlines()
old=[json.loads(l) for l in Path('docs/recovery/cp96/t5.jsonl').read_text().splitlines()]
g={r['index']:r for r in map(json.loads,Path('docs/recovery/cp97/cp97_jfleg_verify.jsonl').read_text().splitlines()) if r['changed']}
rows=[(r['good'],r['bad']) for r in sel]+[(dt.detokenize(src[i].split()),old[i]['output']) for i in sorted(g)]
p=Path(sys.argv[1])
cp=str(p/'languagetool.jar')+':'+str(p/'libs/*')+':.'
subprocess.run(['javac','-cp',cp,'scripts/cp97_research/LTProbe.java','-d','.'],check=True)
raw=''.join(base64.b64encode(s.encode()).decode()+'\n' for pair in rows for s in pair)
proc=subprocess.run(['java','-Xmx1500m','-XX:ActiveProcessorCount=2','-cp',cp,'LTProbe'],input=raw,text=True,stdout=subprocess.PIPE,check=True)
lines=proc.stdout.splitlines();assert len(lines)==2*len(rows),(len(lines),len(rows))
def parse(l):
 a,b,c,d=l.split('\t');return dict(grammar=int(a),all=int(b),ms=float(c),rules=d.split(',') if d else [])
results=[parse(l) for l in lines]
for i,r in enumerate(sel):
 a,b=results[2*i:2*i+2];print('CP97_LT_BLIMP '+json.dumps(dict(split=r['split'],family=r['family'],index=r['index'],good=a,bad=b)))
for split in sorted(set(r['split'] for r in sel)):
 ix=[i for i,r in enumerate(sel) if r['split']==split]
 pairs=[results[2*i:2*i+2] for i in ix]
 print('CP97_LT_METRICS '+json.dumps(dict(split=split,n=len(pairs),strict_pair_correct=sum(a['grammar']<b['grammar'] for a,b in pairs),ties=sum(a['grammar']==b['grammar'] for a,b in pairs),good_clear=sum(a['grammar']==0 for a,b in pairs),bad_flagged=sum(b['grammar']>0 for a,b in pairs),scope='grammar category only; rule count rank; ties are not wins')))
accepted=[]
for j,i in enumerate(sorted(g)):
 a,b=results[2*(len(sel)+j):2*(len(sel)+j)+2]
 accept=a['grammar']>0 and b['grammar']==0
 r=dict(index=i,original=a,candidate=b,accepted_development_only=accept,original_reference_match=g[i]['original_reference_match'],candidate_reference_match=g[i]['candidate_reference_match'])
 if accept:accepted.append(r)
 print('CP97_LT_JFLEG '+json.dumps(r))
print('CP97_LT_COMBINED '+json.dumps(dict(changed_candidates=len(g),accepted=len(accepted),reference_exact_fixes=sum(not r['original_reference_match'] and r['candidate_reference_match'] for r in accepted),changed_original_reference_match_outside_refs=sum(r['original_reference_match'] and not r['candidate_reference_match'] for r in accepted),median_ms=statistics.median(r['ms'] for r in results),child_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,scope='development only; not semantic equivalence or Android qualification')))
