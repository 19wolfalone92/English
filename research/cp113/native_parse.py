"""Preserve original bytes and report actual completion causes, no automatic pedagogy pass."""
import csv,json,pathlib,statistics,collections,hashlib,sys
P=pathlib.Path
root=P('cp113-native')
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def decode(h):
    x=bytes.fromhex(h)
    try:return x.decode('utf-8'),True
    except UnicodeDecodeError:return x.decode('utf-8',errors='replace'),False
allrows={};summary={}
for p in sorted(root.glob('*.tsv')):
    rows=list(csv.DictReader(p.open(encoding='utf-8'),delimiter='\t'))
    assert len(rows)==12 and len({r['case'] for r in rows})==12
    for r in rows:
        r['text'],r['utf8_valid']=decode(r['output_hex'])
        r['prompt'],r['prompt_utf8_valid']=decode(r['prompt_hex'])
        r['template'],r['template_utf8_valid']=decode(r['template_hex'])
        r['prompt_ids_list']=[int(x) for x in r['prompt_ids'].split(',') if x]
        r['generated_ids_list']=[int(x) for x in r['tokens'].split(',') if x]
        assert len(r['prompt_ids_list'])==int(r['prompt_tokens'])
        assert len(r['generated_ids_list'])==int(r['generated'])
        assert r['termination'] in ('EOS_EOT','BUDGET')
        assert (r['termination']=='BUDGET')==(int(r['generated'])==int(r['budget']))
        assert (r['termination']=='EOS_EOT')==(int(r['eog_token'])>=0)
        r['decode_tps']=1000*max(0,int(r['generated'])-1)/max(1.,float(r['total_ms'])-float(r['first_ms']))
    name=p.stem;allrows[name]=rows
    summary[name]=dict(cases=len(rows),termination=dict(collections.Counter(r['termination'] for r in rows)),
        nonempty=sum(bool(r['text'].strip()) for r in rows),utf8_valid=sum(r['utf8_valid'] for r in rows),
        prompt_utf8_valid=sum(r['prompt_utf8_valid'] for r in rows),
        median_tokens=statistics.median(int(r['generated']) for r in rows),
        median_ttft_ms=statistics.median(float(r['first_ms']) for r in rows),
        median_total_ms=statistics.median(float(r['total_ms']) for r in rows),
        median_decode_tps=statistics.median(r['decode_tps'] for r in rows),
        templates_sha256=sorted({hashlib.sha256(bytes.fromhex(r['template_hex'])).hexdigest() for r in rows}),
        raw_tsv_sha256=sha(p),scope='host native, greedy, no independent pedagogy')
    print('CP113_NATIVE_SUMMARY '+json.dumps(dict(variant=name,**summary[name]),ensure_ascii=False),flush=True)
    for r in rows:print('CP113_NATIVE_ROW '+json.dumps(dict(variant=name,case=r['case'],generated=r['generated'],termination=r['termination'],text=r['text']),ensure_ascii=False),flush=True)
if 'old64' in allrows:
    old=P('cp112-qwen-original/decoded.json')
    assert old.is_file()
    before={r['case']:r for r in json.loads(old.read_text())}
    after={r['case']:r for r in allrows['old64']}
    assert before.keys()==after.keys()
    checks=[dict(case=k,tokens=before[k]['tokens']==after[k]['tokens'],text=before[k]['text']==after[k]['text'],
        prompt_tokens=before[k]['prompt_tokens']==after[k]['prompt_tokens']) for k in before]
    summary['cp112_64_parity']=dict(cases=len(checks),token_matches=sum(x['tokens'] for x in checks),
        text_matches=sum(x['text'] for x in checks),prompt_count_matches=sum(x['prompt_tokens'] for x in checks),checks=checks)
    print('CP113_NATIVE_PARITY '+json.dumps(summary['cp112_64_parity']),flush=True)
(root/'decoded.json').write_text(json.dumps(allrows,ensure_ascii=False,indent=2)+'\n')
(root/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
