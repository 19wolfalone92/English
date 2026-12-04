"""Real CPU restart pilot on pinned CP101 models; no pedagogical promotion."""
import argparse, json, os, resource, time
from pathlib import Path
import torch
from safetensors.torch import load_file
import cp101_common as c
from parallel_checks import verified, latest_verified, inventory, sha

def equal(a,b):
 if isinstance(a,torch.Tensor):return isinstance(b,torch.Tensor) and torch.equal(a.cpu(),b.cpu())
 if isinstance(a,dict):return isinstance(b,dict) and a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
 if isinstance(a,(list,tuple)):return isinstance(b,(list,tuple)) and len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
 return a==b
def weights(p):
 for name in ('adapter_model.safetensors','model.safetensors'):
  if (p/name).exists():return load_file(str(p/name))
 raise ValueError('Missing checkpoint safetensors')
def load(p,name):return torch.load(p/name,map_location='cpu',weights_only=True)
def filehashes(p):return {str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}
def emit(name,data):print(name,json.dumps(data,sort_keys=True),flush=True)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('track',choices=['t5','verifier','qwen']);ap.add_argument('phase',choices=['baseline','interrupt','resume','compare']);a=ap.parse_args()
 torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
 assert not torch.cuda.is_available()
 root=Path('cp101-cpu')/a.track;root.mkdir(parents=True,exist_ok=True)
 batch=2 if a.track=='qwen' else 16
 if a.phase=='compare':
  reports={}
  for n in (1,2):
   p=root/'baseline'/f'checkpoint-{n}';q=root/'restart'/f'checkpoint-{n}';assert verified(p,1) and verified(q,1)
   w,v=weights(p),weights(q);assert w.keys()==v.keys()
   mx=max(float((w[k].float()-v[k].float()).abs().max()) for k in w)
   reports[str(n)]={'weights_exact':equal(w,v),'max_weight_delta':mx,'optimizer_exact':equal(load(p,'optimizer.pt'),load(q,'optimizer.pt')),'scheduler_exact':equal(load(p,'scheduler.pt'),load(q,'scheduler.pt'))}
  emit('CP101_CPU_COMPARISON',{'track':a.track,'steps':reports,'global_batch':batch*4,'scope':'real pinned models, synthetic pilot, CPU only; not GPU or final quality'})
  assert all(r['weights_exact'] and r['optimizer_exact'] and r['scheduler_exact'] for r in reports.values()),'Uninterrupted vs resumed divergence'
  return
 out=root/('baseline' if a.phase=='baseline' else 'restart')
 before=None
 if a.phase=='resume':
  p=out/'checkpoint-1';assert latest_verified(out,1)==str(p) and verified(p,1)
  before=filehashes(p);assert before==json.loads((root/'checkpoint1-before.json').read_text())
 else:assert not out.exists()
 contract={'world':1,'precision':'fp32','global_batch':batch*4,'loader_workers':0,'save_steps':1,'implementation_sha256':c.sha(Path(c.__file__))}
 os.environ.update(CP101_MODE='1',CP101_PRECISION='fp32',CP101_SAVE_STEPS='1',CP101_LOADER_WORKERS='0',CP101_TRAIN_SECONDS='1200',CP101_TRAIN_CONTRACT=json.dumps(contract,sort_keys=True))
 real_callback=c.deadline_callback
 parent=type(real_callback())
 seen=[]
 class Probe(parent):
  def on_train_begin(self,args,state,control,**kwargs):
   super().on_train_begin(args,state,control,**kwargs)
   assert state.max_steps==2 and args.gradient_accumulation_steps==4 and args.per_device_train_batch_size==batch
   assert state.global_step==(1 if a.phase=='resume' else 0)
   if a.phase=='resume':
    p=out/'checkpoint-1'
    oo=kwargs['optimizer'].state_dict();ss=kwargs['lr_scheduler'].state_dict()
    assert equal(oo,load(p,'optimizer.pt')),'Optimizer state differs at resume'
    assert equal(ss,load(p,'scheduler.pt')),'Scheduler state differs at resume'
    model=kwargs['model']
    if a.track=='qwen':
     from peft import get_peft_model_state_dict
     actual=get_peft_model_state_dict(model)
    else:actual=model.state_dict()
    saved=weights(p);assert saved and all(k in actual and torch.equal(v,actual[k].detach().cpu()) for k,v in saved.items()),'Model weights differ at resume'
    emit('CP101_CPU_RESUME_LOADED',{'track':a.track,'global_step':state.global_step,'optimizer_equal':True,'scheduler_equal':True,'model_equal':True,'checkpoint_hashes':before})
   return control
  def on_step_end(self,args,state,control,**kwargs):
   control=super().on_step_end(args,state,control,**kwargs);seen.append(state.global_step)
   emit('CP101_CPU_STEP',{'track':a.track,'phase':a.phase,'step':state.global_step,'lr':kwargs['optimizer'].param_groups[0]['lr']})
   if a.phase=='interrupt' and state.global_step==1:control.should_save=True;control.should_training_stop=True
   return control
  def on_save(self,args,state,control,**kwargs):
   control=super().on_save(args,state,control,**kwargs);p=out/f'checkpoint-{state.global_step}';assert verified(p,1)
   emit('CP101_CPU_SEAL',{'track':a.track,'phase':a.phase,'step':state.global_step,'hashes':filehashes(p)})
   return control
 c.deadline_callback=lambda *args,**kwargs:Probe()
 original_args=c.training_args
 def args(*x,**y):
  arg=original_args(*x,**y);arg.logging_steps=1;return arg
 c.training_args=args
 t=time.monotonic();kw={'steps':2,'require_gpu':False,'resume':out if a.phase=='resume' else None}
 if a.track=='t5':
  c.prepare(root/'data');c.train_t5(root/'data',out,**kw)
 elif a.track=='verifier':c.train_verifier(out,**kw)
 else:c.train_qwen(out,pilot_only=True,**kw)
 expected=[1] if a.phase=='interrupt' else ([2] if a.phase=='resume' else [1,2]);assert seen==expected
 status=json.loads((out/'training-status.json').read_text());assert status['global_step']==expected[-1]
 assert status['complete']==(a.phase!='interrupt')
 if a.phase=='interrupt':(root/'checkpoint1-before.json').write_text(json.dumps(filehashes(out/'checkpoint-1')))
 if a.phase=='resume':assert before==filehashes(out/'checkpoint-1')
 emit('CP101_CPU_PHASE',{'track':a.track,'phase':a.phase,'seen_steps':seen,'checkpoint1_unchanged':True if a.phase=='resume' else None,'wall_seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'global_batch':batch*4,'status':status})
if __name__=='__main__':main()
