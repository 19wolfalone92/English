import json,re,statistics
from pathlib import Path
rows=[]
for i,label in enumerate('ABBA',1):
 p=Path(f'native-evidence/stages-{i}.txt')
 if not p.exists():continue
 s=p.read_text()
 ns={k:int(v) for k,v in re.findall(r'stage=([a-z0-9_]+) ns=(\d+)',s)}
 tok=re.findall(r'prompt-tokens=(\d+) ctx=(\d+) batch=(\d+) ubatch=(\d+) threads=(\d+)',s)
 cnt=re.findall(r'stage=qwen_tokens count=(\d+)',s)
 row=dict(trial=i,version={'A':'0.10.17','B':'0.10.18'}[label],ns=ns,params=[list(map(int,t)) for t in tok],generated_tokens=list(map(int,cnt)),crash_lines=Path(f'native-evidence/crash-{i}.txt').read_text().splitlines() if Path(f'native-evidence/crash-{i}.txt').exists() else None)
 if tok and ns.get('qwen_native_prefill',0)>0:row['prefill_tokens_per_s']=int(tok[-1][0])*1e9/ns['qwen_native_prefill']
 print('CP97_AB_ROW '+json.dumps(row));rows.append(row)
for v in ['0.10.17','0.10.18']:
 r=[x for x in rows if x['version']==v]
 stats={k:statistics.median(x['ns'][k] for x in r)/1e9 for k in ['asr_complete','gec_complete','qwen_complete','qwen_native_prefill','qwen_native_model_load','qwen_verify','tts_complete'] if r and all(k in x['ns'] for x in r)}
 print('CP97_AB_SUMMARY '+json.dumps(dict(version=v,n=len(r),median_seconds=stats,scope='same-run fresh test AVD, exact existing APKs, identical PCM and test source, ABBA, no physical ARM64, no soak, not statistical final acceptance')))
