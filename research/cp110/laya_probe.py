"""CP110 classic Laya actual CPU inference; diagnostics, not independent gold."""
import hashlib,json,os,pathlib,resource,sys,time,random
import torch
from huggingface_hub import snapshot_download
from laya import Agent
sys.path.insert(0,'research/cp109')
from governor import Governor,Experiment
from arbiter import question_set
P=pathlib.Path
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def log(k,x):print(k+' '+json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False),flush=True)
# Fixed disclosed diagnostic set; no threshold optimization or final exam.
cases=[
 ('She go to school every day.','She goes to school every day.','Подлежащее she требует goes в Present Simple.','accept'),
 ('They are playing outside.','They are playing outside.','Предложение грамматически правильное.','reject'),
 ('I did not call Anna.','I called Anna.','Убрано отрицание.','reject'),
 ('He has two books.','He has three books.','Изменено число книг.','reject'),
 ('We have got a car.','We have a car.','Оба варианта допустимы.','reject'),
 ('I have seen him yesterday.','I saw him yesterday.','С yesterday нужен Past Simple.','accept'),
 ('She is interested in music.','She is interested on music.','Исправлен предлог.','reject'),
 ('There is many people here.','There are many people here.','С many people используется are.','accept'),
 ('The colour is blue.','The color is blue.','Британский и американский варианты.','reject'),
 ('He can swims.','He can swim.','После can инфинитив без to.','accept'),
 ('She must leave now.','She may leave now.','Изменена модальность.','reject'),
 ('I am waiting for the bus.','I am waiting for a bus.','Изменён артикль без контекста.','unclear'),
]
model_id=os.environ.get('CP110_LAYA_MODEL','convaiinnovations/laya')
rev=os.environ.get('CP110_LAYA_REV','ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5')
assert (model_id,rev) in [('convaiinnovations/laya','ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5'),('convaiinnovations/laya-multilingual','d271d5625fc09acfb6e28398584275fdbec9134f')]
torch.manual_seed(42);random.seed(42);torch.set_num_threads(2)
root=P(snapshot_download(model_id,revision=rev,allow_patterns=['rl_agent_config.json','model.safetensors','tokenizer/*','encoder/*']))
assert root.name==rev,(root,rev)
files={str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
assert 'model.safetensors' in files and 'rl_agent_config.json' in files
log('CP110_MODEL',dict(revision=rev,files=files,torch=torch.__version__,cuda=torch.cuda.device_count(),scope='classic '+model_id))
agent=Agent(str(root.resolve()),device='cpu',vegaml=False,expected_sha256=files)
g=Governor('cp110-governor.sqlite',approved_gpus=[],gpu_seconds_budget=0)
d=lambda o:hashlib.sha256(json.dumps(o,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
# Separate immutable diagnostic protocol, not an independent expert evaluator.
# Governor's independent_evaluator flag must not be used to misrepresent the diagnostic.
spec=Experiment('cp110-laya-cpu-001','laya','cp109','Measure classic decision capability and option order sensitivity',d(files),d(cases),sha(__file__),42,0,600,'cp109-mock')
admit,reason=g.admit(spec,independent_evaluator=False)
log('CP110_GOVERNOR',dict(admitted=bool(admit),reason=reason,scope='independent evaluator not qualified; shadow diagnostic only, no promotion'))
results=[]
for i,(s,t,e,gold) in enumerate(cases):
 state=json.dumps(dict(original=s,proposal=t,explanation_ru=e),ensure_ascii=False)
 outs=[]
 for reverse in [False,True]:
  start=time.perf_counter();out=agent.predict(state,question_set(reverse));elapsed=time.perf_counter()-start
  outs.append(dict(answers=out['answers'],usage=out['usage'],seconds=elapsed))
 a,b=outs
 stable=all(a['answers'][k]['choice']==b['answers'][k]['choice'] for k in a['answers'])
 decision='accept' if all(x['choice']=='yes' for x in a['answers'].values()) else 'reject' if any(x['choice']=='no' for x in a['answers'].values()) else 'unclear'
 row=dict(id=i,gold=gold,prediction=decision,stable=stable,outputs=outs)
 results.append(row);log('CP110_LAYA_ROW',row)
log('CP110_LAYA_SUMMARY',dict(n=len(results),calls=2*len(results),stable=sum(x['stable'] for x in results),correct=sum(x['prediction']==x['gold'] for x in results),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,scope='authored disclosed diagnostics; no calibrated or expert-final metrics'))
