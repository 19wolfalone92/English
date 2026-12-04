"""Non-commercial diagnostic evaluation only; public official benchmark sources, no upload of data or model."""
import cp100_common as c,torch,json,hashlib,os,subprocess
from pathlib import Path
from nltk.tokenize import TreebankWordDetokenizer
torch.set_num_threads(2)
out=Path('cp100-output');data=out/'data'
train,valid,test=c.prepare(data)
bench={};cache=out/'private-benchmarks';cache.mkdir(parents=True,exist_ok=True)
arc=c.download(c.URLS['conll'],cache/'conll.tar.gz');gold=c.member(arc,'/noalt/official-2014.combined.m2')
assert len(c.m2_blocks(gold))==1312
detok=TreebankWordDetokenizer().detokenize
for r in c.m2_rows(gold,'conll14'):
 test.append({**r,'source':detok(r['source'].split()),'target':detok(r['target'].split())})
bench['conll14']={'m2':gold}
j={}
for name in ['test.src']+['test.ref'+str(i) for i in range(4)]:
 p=c.download(f'https://raw.githubusercontent.com/keisks/jfleg/{c.JFLEG_REV}/test/{name}',cache/name);j[name]=p.read_text(encoding='utf-8').splitlines()
src=j['test.src'];refs=[j['test.ref'+str(i)] for i in range(4)]
assert len(src)==747 and all(len(r)==747 for r in refs)
assert c.sha(cache/'test.src')=='893db119162487aa7f956b65978453576919e6797cd6c1955f93b7a8b9f4bbd8'
for i,s in enumerate(src):
 for r in refs:test.append({'source':s,'target':r[i],'group':f'jfleg-test:{i}','corpus':'jfleg-test'})
bench['jfleg']={'source':src,'references':refs}
train,valid,test=c.disjoint(train,valid,test)
for name,rows in [('train',train),('valid',valid),('test',test)]:c.write_jsonl(data/(name+'.jsonl'),rows)
c.save(data/'benchmarks.json',bench)
contract=json.loads((data/'data-contract.json').read_text());contract.update(counts_after=[len(train),len(valid),len(test)],split_sha256={s:c.sha(data/(s+'.jsonl')) for s in ('train','valid','test')},benchmarks_sha256=c.sha(data/'benchmarks.json'),scope='original synthetic training only; official CoNLL and JFLEG evaluation; no test training; pretraining and near duplicate overlap unverified',benchmark_sources={'conll_archive_sha256':c.sha(arc),'conll_gold_sha256':hashlib.sha256(gold.encode()).hexdigest(),'jfleg':{name:c.sha(cache/name) for name in j}})
c.save(data/'data-contract.json',contract)
print('CP100_EXTERNAL_CONTRACT',json.dumps(contract),flush=True)
model=c.train_t5(data,out/'t5',steps=100,require_gpu=False)
t5=c.export_t5(model,out/'t5/mobile',[r['source'] for r in valid[:32]])
print('CP100_T5_MOBILE_LIMITS',json.dumps(json.loads((t5/'mobile-limits.json').read_text())),flush=True)
print('CP100_T5_EXPORT',json.dumps(json.loads((t5/'export-parity.json').read_text())),flush=True)
print('CP100_T5_HASHES',json.dumps(c.manifest(t5)),flush=True)
model=c.train_verifier(out/'verifier',steps=100,require_gpu=False)
v=c.export_verifier(model,out/'verifier/mobile',c.semantic_training_rows('valid')[:64])
print('CP100_VERIFIER_CAL',json.dumps(c.calibrate_int8(v)),flush=True)
print('CP100_VERIFIER_EXPORT',json.dumps(json.loads((v/'export-parity.json').read_text())),flush=True)
print('CP100_VERIFIER_HASHES',json.dumps(c.manifest(v)),flush=True)
repo=Path('cp100-baseline-source').resolve()
c.run('git','worktree','add','--detach',repo,c.REPO_REV)
metrics=c.evaluate(data,t5,v,v/'calibration.json',out/'qualification',repo_dir=repo)
print('CP100_EXTERNAL_METRICS',json.dumps(metrics,ensure_ascii=False),flush=True)
