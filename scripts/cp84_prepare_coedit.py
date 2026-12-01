import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
rows=[json.loads(s) for s in p.read_text().splitlines() if s.strip()]
eligible=[]
for r in rows:
 if r.get('task')!='gec' or ':' not in r.get('src',''):continue
 src=r['src'].split(':',1)[1].strip();tgt=r['tgt'].strip()
 if not src or not tgt or '\n' in src or len(src)>500 or len(tgt)>500:continue
 eligible.append(dict(id=str(r['_id']),text=src,target=tgt))
eligible.sort(key=lambda r:hashlib.sha256(('wolfie-cp84-fixed-sample:'+r['id']).encode()).hexdigest())
selected=eligible[:120];assert len(selected)==120 and len({r['id'] for r in selected})==120
(out/'sources.json').write_text(json.dumps([dict(id=r['id'],text=r['text']) for r in selected],ensure_ascii=False))
(out/'references.json').write_text(json.dumps([dict(id=r['id'],target=r['target']) for r in selected],ensure_ascii=False))
for f in [p,out/'sources.json',out/'references.json']:print(f.name,hashlib.sha256(f.read_bytes()).hexdigest())
print('Eligible',len(eligible),'selected',len(selected),'CoEdIT validation GEC, no prior Wolfie selection; training overlap unknown')
