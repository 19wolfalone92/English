import json,sys,unicodedata,re
from pathlib import Path
root=Path(sys.argv[1]);pred=[json.loads(l) for l in (root/'predictions.jsonl').read_text().splitlines()];src=json.loads((root/'sources.json').read_text());ref=json.loads((root/'references.json').read_text())
assert len(pred)==len(src)==len(ref)==120
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s)).strip()
out=[]
for i,(p,s,r) in enumerate(zip(pred,src,ref)):
 assert p['index']==i and p['input']==s['text'] and s['id']==r['id']
 a,b,c=map(norm,[s['text'],r['target'],p['output']]);out.append(dict(id=s['id'],status=p['status'],reference_clean=a==b,changed=c!=a,exact=c==b,identity_exact=a==b))
summary=dict(scope='external CoEdIT validation sample; one reference; training overlap unknown; exact NFC/space only, case and punctuation retained; not ERRANT or semantic proof',total=len(out),runtime_failures=sum(x['status']!='ok' for x in out),exact=sum(x['exact'] for x in out),identity_exact=sum(x['identity_exact'] for x in out),changed=sum(x['changed'] for x in out),reference_clean=sum(x['reference_clean'] for x in out),false_positive_reference_clean=sum(x['reference_clean'] and x['changed'] for x in out))
(root/'score.json').write_text(json.dumps(dict(summary=summary,rows=out),indent=2));print(json.dumps(summary))
