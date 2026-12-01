import json,re,unicodedata,pathlib,collections
p=pathlib.Path('clean-evidence')
src=json.loads((p/'sources.json').read_text());pred=[json.loads(x) for x in (p/'predictions.jsonl').read_text().splitlines()]
assert len(src)==len(pred)==40
def norm(x):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',x)).strip()
rows=[]
for i,(s,r) in enumerate(zip(src,pred)):
 assert r['index']==i and r['input']==s['text']
 rows.append(dict(id=s['id'],original=s['text'],proposal=r['output'],changed=norm(s['text'])!=norm(r['output']),status=r['status']))
ok=[r for r in rows if r['status']=='ok'];changed=sum(r['changed'] for r in ok)
summary=dict(total=len(rows),successful=len(ok),runtime_failures=len(rows)-len(ok),changed_correct_inputs=changed,change_rate=changed/len(ok) if ok else None,scope='New author-curated standard English sentences; any change is flagged for human review, not automatically a grammatical error; no independent expert.')
(p/'score.json').write_text(json.dumps(dict(summary=summary,rows=rows),indent=2));print(json.dumps(summary))
for r in rows:
 if r['changed'] or r['status']!='ok':print(json.dumps(r))
