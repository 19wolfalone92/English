
import sys,json,time,resource,random,hashlib,copy
from pathlib import Path
import torch
from torch.nn import functional as F
from transformers import AutoTokenizer,AutoModelForCausalLM
from peft import PeftModel
from teacher_v3 import prompt,check,SYSTEM
def main():
 p,ds,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True,parents=True)
 torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(128);random.seed(128)
 start=time.perf_counter();rows=json.loads(ds.read_text())['rows']
 train=[r for r in rows if r['split']=='TRAIN'];cal=[r for r in rows if r['split']=='CALIBRATION'];dev=[r for r in rows if r['split']=='DEVELOPMENT'];fresh=[r for r in rows if r['split']=='FRESH']
 assert [len(train),len(cal),len(dev),len(fresh)]==[276,29,31,12]
 tok=AutoTokenizer.from_pretrained(p,local_files_only=True,use_fast=True)
 assert tok.eos_token_id==151645 and tok.pad_token_id==151643
 model,info=AutoModelForCausalLM.from_pretrained(p,local_files_only=True,dtype=torch.bfloat16,attn_implementation='sdpa',output_loading_info=True)
 assert not info['missing_keys'] and not info['unexpected_keys'] and not info['mismatched_keys'],info
 assert sum(p.numel() for p in model.parameters())==494032768
 model.eval()
 def encode(row):
    user=prompt(row['authority'])
    prefix=tok.apply_chat_template([{'role':'system','content':SYSTEM},{'role':'user','content':user}],tokenize=True,add_generation_prompt=True)
    y=tok.encode(json.dumps(row['target'],ensure_ascii=False,separators=(',',':')),add_special_tokens=False)+[151645]
    assert all(x<151643 for x in y[:-1]) and len(prefix)+len(y)<=768,(row['id'],len(prefix)+len(y))
    return prefix,y
 inputs={r['id']:encode(r) for r in rows}
 def loss(m,r):
    pr,y=inputs[r['id']]
    ids=torch.tensor([pr+y[:-1]])
    # The last prompt token predicts the first assistant token; no prompt loss.
    out=m(input_ids=ids,use_cache=False,logits_to_keep=len(y)).logits[0].float()
    assert out.shape[0]==len(y)
    return F.cross_entropy(out,torch.tensor(y))
 @torch.no_grad()
 def ce(m,rs):return sum(float(loss(m,r)) for r in rs)/len(rs)
 @torch.inference_mode()
 def generate(m,r):
    pr,_=inputs[r['id']];x=torch.tensor([pr]);t=time.perf_counter()
    ids=m.generate(input_ids=x,attention_mask=torch.ones_like(x),max_new_tokens=256,do_sample=False,
      eos_token_id=[151645,151643],pad_token_id=151643,use_cache=True)[0,len(pr):].tolist()
    stop='EOS' if ids and ids[-1] in (151645,151643) else 'LIMIT'
    # Keep any other special token in output so the independent verifier can reject it.
    body=ids[:-1] if stop=='EOS' else ids
    text=tok.decode(body,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    ngrams=[tuple(body[i:i+8]) for i in range(max(0,len(body)-7))]
    return dict(id=r['id'],state=r['authority']['decision'],source=r['authority']['source'],reference=r['target'],text=text,ids=ids,stop=stop,
                repeat8=len(set(ngrams))!=len(ngrams),verifier=check(r['authority'],text),seconds=time.perf_counter()-t)
 model=PeftModel.from_pretrained(model,str(Path(__file__).parent/'prior'),is_trainable=True)
 model.eval()
 base_cal=ce(model,cal);base_dev=ce(model,dev)
 # Previous CP128 evaluation already preserved: no repeated FRESH generation before training.
 base_gen=[]
 print('CP128 adapter loaded; calibration',base_cal,'development',base_dev,flush=True)
 trainable=[p for p in model.parameters() if p.requires_grad]
 assert sum(p.numel() for p in trainable)==147456
 assert all('lora_' in n for n,p in model.named_parameters() if p.requires_grad)
 opt=torch.optim.AdamW(trainable,lr=.0002,weight_decay=.01)
 maxepochs=1;sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=len(train)*maxepochs,eta_min=.00005)
 history=[];curves=[];best=base_cal;best_epoch=0
 for epoch in range(maxepochs):
    order=list(train);random.Random(128+epoch).shuffle(order)
    model.train()
    for r in order:
        opt.zero_grad(set_to_none=True)
        l=loss(model,r);assert torch.isfinite(l);l.backward()
        assert all(p.grad is None for p in model.parameters() if not p.requires_grad)
        norm=torch.nn.utils.clip_grad_norm_(trainable,1.);assert torch.isfinite(norm)
        opt.step();sched.step()
        history.append(dict(step=len(history)+1,row=r['id'],epoch=epoch+1,loss=float(l.detach()),lr=opt.param_groups[0]['lr'],grad=float(norm)))
        if len(history)%25==0:print('step',len(history),'loss',history[-1]['loss'],flush=True)
    model.eval();val=ce(model,cal)
    curves.append(dict(epoch=epoch+1,steps=len(history),calibration_loss=val))
    directory=out/f'epoch_{epoch+1}';directory.mkdir(exist_ok=True)
    model.save_pretrained(directory,safe_serialization=True)
    torch.save(dict(optimizer=opt.state_dict(),scheduler=sched.state_dict(),rng=torch.get_rng_state(),python_rng=random.getstate(),
       cursor=len(history),epoch=epoch+1,order=[r['id'] for r in order],history=history,dataset_sha256=hashlib.sha256(ds.read_bytes()).hexdigest()),directory/'training_state.pt')
    print('epoch',epoch+1,'calibration',val,flush=True)
    if val<best:
        best=val;best_epoch=epoch+1
    else:break
 # If trained candidate did not improve CAL loss, still evaluate last rejected candidate, no promotion.
 from safetensors.torch import load_file
 from peft import set_peft_model_state_dict
 selected=best_epoch or len(curves)
 ck=load_file(str(out/f'epoch_{selected}/adapter_model.safetensors'))
 info2=set_peft_model_state_dict(model,ck)
 assert not info2.unexpected_keys,info2
 model.eval();trained_cal=ce(model,cal);trained_dev=ce(model,dev);trained_gen=[generate(model,r) for r in fresh]
 def counts(rs):
    return dict(n=len(rs),eos=sum(x['stop']=='EOS' for x in rs),repeat8=sum(x['repeat8'] for x in rs),
      structural=sum(x['verifier']['structural_ok'] for x in rs),delivery=sum(x['verifier']['delivery'] for x in rs))
 result=dict(original_parameters=494032768,loading_info=info,train=len(train),calibration=len(cal),dev=len(dev),fresh=len(fresh),steps=len(history),trainable=147456,
     base_cal=base_cal,base_dev=base_dev,trained_cal=trained_cal,trained_dev=trained_dev,curves=curves,best_epoch=best_epoch,evaluated_epoch=selected,base={'scope':'previous CP128 independent evidence; no redundant generation'},trained=counts(trained_gen),base_generation=base_gen,trained_generation=trained_gen,
     total_seconds=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
     scope='actual original upstream Qwen official runtime; synthetic authority and learner history fixtures; structural validation does not qualify grammar, pedagogy or exercises; no production delivery')
 (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 print({k:v for k,v in result.items() if k not in ('base_generation','trained_generation')},flush=True)
if __name__=='__main__':main()
