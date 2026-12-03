import csv,json,statistics,sys
from pathlib import Path
runs=[]
for name in ['reload-1','persistent-1','persistent-2','reload-2']:
    rows=list(csv.DictReader(Path(name+'.tsv').open(),delimiter='\t'))
    assert len(rows)==12 and len({r['case'] for r in rows})==12
    for r in rows:
        r['output']=bytes.fromhex(r['output_hex']).decode('utf-8',errors='replace')
        print('CP96_QWEN_ROW '+json.dumps(dict(run=name,**r),ensure_ascii=False))
    runs.append((name,rows))
reference={r['case']:r['tokens'] for r in runs[0][1]}
for name,rows in runs:
    choices=[]
    for r in rows:
        if int(r['key']):
            try: choice=json.loads(r['output'])['choice']
            except (ValueError,TypeError,KeyError):choice=None
            choices.append((choice,int(r['key'])))
    print('CP96_QWEN_SUMMARY '+json.dumps(dict(run=name,token_parity=sum(r['tokens']==reference[r['case']] for r in rows),n=len(rows),median_load_ms=statistics.median(float(r['load_ms']) for r in rows),median_prefill_ms=statistics.median(float(r['prefill_ms']) for r in rows),median_total_ms=statistics.median(float(r['total_ms']) for r in rows),pair_correct=sum(c==k for c,k in choices),first_choice=sum(c==1 for c,k in choices),pairs=len(choices))))
