import csv,json,pathlib,statistics
p=pathlib.Path('cp112-output-qwen');p.mkdir(exist_ok=True)
rows=list(csv.DictReader((p/'native.tsv').open(),delimiter='\t'))
assert len(rows)==12 and len({r['case'] for r in rows})==12
for r in rows:r['text']=bytes.fromhex(r['output_hex']).decode('utf-8',errors='strict')
(p/'decoded.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
print('CP112_QWEN '+json.dumps(dict(cases=len(rows),nonempty=sum(bool(r['text'].strip()) for r in rows),median_ms=statistics.median(float(r['total_ms']) for r in rows),max_ms=max(float(r['total_ms']) for r in rows),human_pedagogy='UNVERIFIED',scope='exact CP96 pinned GGUF native host; 12 single-turn cases, not multi-turn or Android'),ensure_ascii=False),flush=True)
for r in rows:print('CP112_QWEN_ROW '+json.dumps(r,ensure_ascii=False),flush=True)
