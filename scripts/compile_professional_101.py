from pathlib import Path
import json,re
root=Path(__file__).resolve().parents[1];p=root/'data/professional';items=[]
for file,pattern,start in [('rza-01-10.md',r'^## RZA-(\d{2}) — (.+)$',1),('rza-11-13.md',r'^## (\d{2})\. (.+)$',11)]:
 s=(p/file).read_text();matches=list(re.finditer(pattern,s,re.M));assert len(matches)==(10 if start==1 else 3),file
 for j,m in enumerate(matches):
  n=int(m[1]);body=s[m.end():matches[j+1].start() if j+1<len(matches) else len(s)].strip();assert len(body)>1000
  items.append(dict(id=f'RZA-{n:02}',title=m[2],body=body,status='prior-authored-draft'))
items+=json.loads((p/'rza-14-30.json').read_text());assert [x['id'] for x in items]==[f'RZA-{n:02}' for n in range(1,31)]
(root/'app/src/main/assets/professional_data.js').write_text('window.WOLFIE_PROFESSIONAL_DATA='+json.dumps(items,ensure_ascii=False,separators=(',',':'))+';\n')
print('PASS: 30 unique professional draft IDs; 13 prior lesson texts plus 17 new structured drafts')
