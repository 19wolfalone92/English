"""Independent official llama-server frontend parity using exact native prompt token IDs."""
import json,urllib.request,pathlib,time,sys,hashlib
P=pathlib.Path
root=P('cp113-native')
def req(path,body=None):
    data=None if body is None else json.dumps(body).encode()
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8089'+path,data=data,headers={'Content-Type':'application/json'}),timeout=120).read())
for i in range(90):
    try:
        if req('/health').get('status')=='ok':break
    except Exception:pass
    time.sleep(1)
else:raise RuntimeError('server health not ready')
rows=json.loads((root/'decoded.json').read_text())['old64']
checks=[]
for r in rows:
    body=dict(prompt=r['prompt_ids_list'],n_predict=64,temperature=0,top_k=1,top_p=1,min_p=0,repeat_penalty=1,
        seed=0,cache_prompt=False,stream=False,ignore_eos=False,return_tokens=True)
    v=req('/completion',body)
    got=v.get('tokens')
    if not isinstance(got,list) or not all(isinstance(t,int) for t in got):got=None
    checks.append(dict(case=r['case'],request=body,response=v,text_match=v.get('content')==r['text'],
        token_match=got==r['generated_ids_list'] if got is not None else None))
out=dict(cases=len(checks),text_matches=sum(x['text_match'] for x in checks),
    token_matches=sum(x['token_match'] is True for x in checks),
    token_comparable=sum(x['token_match'] is not None for x in checks),scope='same pinned upstream llama.cpp library, separate official server frontend')
(root/'server_parity.json').write_text(json.dumps(dict(summary=out,checks=checks),ensure_ascii=False,indent=2)+'\n')
print('CP113_SERVER_PARITY '+json.dumps(out),flush=True)
