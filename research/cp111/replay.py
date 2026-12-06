"""Replay the exact original logged predictions. No model training/inference."""
import pathlib,json,hashlib
from data import regression,selected64,log
from scorer import official
P=pathlib.Path
e=P('research/cp111/evidence')
meta=json.loads((e/'receipt.json').read_text())
for name,expected in [('head.safetensors',meta['ranker']['WEIGHT'][0]['sha256'])]+[(x['name'],x['sha256']) for x in meta['generator']['GEN_WEIGHT']]:
 p=e/'rejected'/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
 log('WEIGHT_READBACK',dict(name=name,bytes=p.stat().st_size,sha256=expected))
rr={r['id']:r for p in sorted(e.glob('rank_rows_*.jsonl')) for r in map(json.loads,p.read_text().splitlines())}
gr={r['id']:r for r in map(json.loads,(e/'generator_rows.jsonl').read_text().splitlines())}
rows=regression();sub=selected64(rows)
assert len(rr)==len(rows)==922 and set(rr)=={r['id'] for r in rows}
assert len(gr)==len(sub)==64 and set(gr)=={r['id'] for r in sub}
assert sum('mlm_selected' in v for v in rr.values())==64
full={'rank_unrestricted':{i:v['selected'] for i,v in rr.items()},'rank_calibrated':{i:v['calibrated'] for i,v in rr.items()},'greedy':{r['id']:r['t5'] for r in rows},'beam':{r['id']:max(r['beam_raw'],key=lambda x:x['logp'])['text'] if r['beam_raw'] else r['source'] for r in rows}}
small={k:{r['id']:v[r['id']] for r in sub} for k,v in full.items()}
small['mlm_new']={r['id']:rr[r['id']]['mlm_selected'] for r in sub}
for k in ['adapted_greedy','adapted_beam4','base_greedy','base_beam4','base_diverse8']:
 small[k]={r['id']:(gr[r['id']]['variants'][k]['pool'] or [r['source']])[0] for r in sub}
out={'full':official(rows,full,P('cp111-replay/full')),'subset':official(sub,small,P('cp111-replay/subset'))}
log('REPLAY_RESULT',out)
