"""Specialized semantic classifier; compare frozen vs actual encoder adaptation and contrastive loss."""
import sys,time,random,collections,resource,json,math
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from transformers import AutoTokenizer,AutoModelForMaskedLM
from huggingface_hub import snapshot_download
from safetensors.torch import save_file
from cp113_data import P,ROOT,OUT,sha,digest,write,log,load
from semantic_metrics import measures,curves,calibration
from acquire import acquire
sys.path.insert(0,'research/cp109')
from governor import Governor,Experiment
MODEL='google/bert_uncased_L-4_H-256_A-4';REV='e202cd790ed869c2af754c3ce19de62ccb3d5f26'
HASH={'config.json':'61716a972c73e9cc1d6f1165e27e577c1f4012a3cc480e431f427a78d5071ece','pytorch_model.bin':'01671831dfec6818302153919efbfd6ee4ad91dd9fba7f3649bdd6cb7b0f16e4','vocab.txt':'07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3'}
def pack(rs):return ([r['context']+' [SEP] '+r['source_sentence'] for r in rs],[r['candidate_sentence'] for r in rs])
def evaluation(rows,ps):
    result={};cal=[r for r in rows if r['split_id']=='CALIBRATION'];dev=[r for r in rows if r['split_id']=='DEVELOPMENT']
    def ys(rs):return [int(r['semantic_preservation']) for r in rs]
    def preds(rs):return [ps[r['original_index']] for r in rs]
    c=calibration(ys(cal),preds(cal));result['calibration']=c
    for name,rs in [('DEVELOPMENT',dev),('CALIBRATION',cal)]:
        y=ys(rs);p=preds(rs)
        cats={}
        for cat in sorted({r['semantic_change_type'] for r in rs}):
            rr=[r for r in rs if r['semantic_change_type']==cat];cats[cat]=measures(ys(rr),preds(rr),.5)
        result[name]=dict(at_half=measures(y,p,.5),curves=curves(y,p),categories=cats,
            selected=measures(y,p,c['selected']['threshold']) if c['selected'] else None,
            families=len({r['family_id'] for r in rs}))
    return result
def main():
    torch.set_num_threads(2);torch.manual_seed(113);random.seed(113);assert not torch.cuda.is_available()
    allrows,old,manifest=load();nli,acq=acquire(allrows)
    rows=[r for r in allrows if r['semantic_preservation'] is not None]
    train=[r for r in rows if r['split_id']=='TRAIN'];ev=[r for r in rows if r['split_id']!='TRAIN']
    assert not {r['family_id'] for r in train}&{r['family_id'] for r in ev}
    base=P(snapshot_download(MODEL,revision=REV,allow_patterns=list(HASH)+['tokenizer_config.json','tokenizer.json','special_tokens_map.json']))
    assert base.name==REV and all(sha(base/k)==v for k,v in HASH.items())
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True)
    by=collections.defaultdict(list)
    for i,r in enumerate(train):by[r['source_id']].append(i)
    pairs=[(p,n) for ix in by.values() for p in ix for n in ix if train[p]['semantic_preservation'] and not train[n]['semantic_preservation']]
    assert pairs and train and ev
    gov=Governor(OUT/'governor.sqlite',approved_gpus=[],gpu_seconds_budget=0)
    config=dict(seed=113,epochs=3,batch=24,head_lr=.002,encoder_lr=.00008,contrastive_weight=.5,
                nli_epochs=1,threshold_scope='diagnostic only; fixed CP100 product gates',gpu=0)
    write(OUT/'training_config.json',config)
    oldps={r['original_index']:old[r['source_id']][r['candidate_sentence']][2] for r in ev}
    results={'CP112_SAVED_SCORES':evaluation(ev,oldps)}
    variants=[('FROZEN_BCE',False,False,0),('TOP2_BCE',True,False,0),('TOP2_PAIRWISE',True,True,0)]
    if nli:
        variants += [('TOP2_NLI_200_PAIRWISE',True,True,200),('TOP2_NLI_600_PAIRWISE',True,True,600)]
    for name,adapt,contrast,nfamilies in variants:
        torch.manual_seed(113);rng=random.Random(113)
        cfg=dict(config,variant=name,adapt_top2=adapt,contrast=contrast,nli_families=nfamilies)
        spec=Experiment('cp113-'+name.lower(),'bert','CP112','specialized binary semantics, compare encoder adaptation and auxiliary directional NLI',
            digest(cfg),digest([manifest['annotated_sha256'],acq.get('snli',{}).get('digest') if nfamilies else None]),
            sha(ROOT/'semantic_metrics.py'),113,0,1200,'exact saved CP112 predictions and same families')
        lease,reason=gov.admit(spec,independent_evaluator=True);assert lease and reason=='ADMITTED'
        start=time.perf_counter()
        try:
            enc=AutoModelForMaskedLM.from_pretrained(base,local_files_only=True).bert
            for p in enc.parameters():p.requires_grad_(False)
            if adapt:
                for layer in enc.encoder.layer[-2:]:
                    for p in layer.parameters():p.requires_grad_(True)
            head=nn.Sequential(nn.Linear(256,64),nn.GELU(),nn.Linear(64,1))
            nlihead=nn.Linear(256,3)
            ep=[p for p in enc.parameters() if p.requires_grad]
            before={k:sha_tensor(v) for k,v in enc.named_parameters() if v.requires_grad}
            opt=torch.optim.AdamW([{'params':ep,'lr':cfg['encoder_lr']},{'params':list(head.parameters())+list(nlihead.parameters()),'lr':cfg['head_lr']}],weight_decay=.01)
            def embed(a,b):
                z=tok(a,b,padding=True,truncation=True,max_length=96,return_tensors='pt')
                return enc(**z).last_hidden_state[:,0]
            def score(rs):
                a,b=pack(rs);return head(embed(a,b)).squeeze(-1)
            nli_train=[]
            if nfamilies:
                fam=sorted({x['family_id'] for x in nli})[:nfamilies]
                fs=set(fam);nli_train=[x for x in nli if x['family_id'] in fs];rng.shuffle(nli_train)
                enc.train();nlihead.train()
                for i in range(0,len(nli_train),24):
                    batch=nli_train[i:i+24];y=torch.tensor([r['label'] for r in batch])
                    z=nlihead(embed([r['premise'] for r in batch],[r['hypothesis'] for r in batch]))
                    loss=F.cross_entropy(z,y);assert torch.isfinite(loss)
                    opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(ep+list(nlihead.parameters()),1.);opt.step()
            pos=sum(bool(r['semantic_preservation']) for r in train);neg=len(train)-pos
            pw=torch.tensor(neg/pos)
            for epoch in range(cfg['epochs']):
                enc.train(adapt);head.train();ids=list(range(len(train)));rng.shuffle(ids)
                ps=list(pairs);rng.shuffle(ps);losses=[]
                for i in range(0,len(ids),24):
                    rs=[train[k] for k in ids[i:i+24]]
                    y=torch.tensor([float(r['semantic_preservation']) for r in rs]);z=score(rs)
                    loss=F.binary_cross_entropy_with_logits(z,y,pos_weight=pw)
                    if contrast:
                        pair=ps[(i//24*12)%len(ps):][:12] or ps[:12]
                        a=score([train[x] for x,y in pair]);b=score([train[y] for x,y in pair])
                        loss=loss+.5*F.softplus(b-a).mean()
                    assert torch.isfinite(loss);opt.zero_grad(set_to_none=True);loss.backward()
                    torch.nn.utils.clip_grad_norm_(ep+list(head.parameters()),1.);opt.step();losses.append(float(loss.detach()))
                log('EPOCH',dict(variant=name,epoch=epoch+1,loss=sum(losses)/len(losses)))
            trainsec=time.perf_counter()-start;enc.eval();head.eval()
            st=time.perf_counter();ps={}
            with torch.inference_mode():
                for i in range(0,len(ev),24):
                    batch=ev[i:i+24];z=score(batch).sigmoid().tolist()
                    ps.update({r['original_index']:v for r,v in zip(batch,z)})
            inference=time.perf_counter()-st
            after={k:sha_tensor(v) for k,v in enc.named_parameters() if v.requires_grad}
            changed=sum(before[k]!=after[k] for k in before)
            assert (changed>0)==adapt
            # Research weight digest only. Do not redistribute un-cleared derivative weights.
            path=P('cp113-local-'+name+'.safetensors')
            sd={('encoder.'+k):v.detach().contiguous() for k,v in enc.state_dict().items() if k in before}
            sd.update({'head.'+k:v.detach().contiguous() for k,v in head.state_dict().items()})
            save_file(sd,path)
            result=evaluation(ev,ps);result['resources']=dict(trainable_encoder_parameters=sum(p.numel() for p in ep),
                trainable_semantic_head_parameters=sum(p.numel() for p in head.parameters()),changed_encoder_tensors=changed,
                training_seconds=trainsec,inference_seconds=inference,eval_rows=len(ev),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                weight_bytes=path.stat().st_size,weight_sha256=sha(path),nli_rows=len(nli_train),
                nli_families=len({x['family_id'] for x in nli_train}),weight_storage='runner only; derivative redistribution not cleared')
            result['decision']='EVALUATION_PENDING' if result['calibration']['selected'] else 'DISCARDED'
            results[name]=result;write(OUT/('scores_'+name+'.json'),ps)
            write(OUT/('result_'+name+'.json'),result)
            log('SEMANTIC_RESULT',dict(variant=name,dev=result['DEVELOPMENT']['at_half'],dev_auc=result['DEVELOPMENT']['curves']['roc_auc'],
                dev_brier=result['DEVELOPMENT']['curves']['brier'],cal_selected=result['calibration']['selected'],
                dev_at_cal=result['DEVELOPMENT']['selected'],resources=result['resources'],decision=result['decision']))
            assert gov.finish(spec.id,lease['token'],status=result['decision'],evidence_sha256=sha(OUT/('result_'+name+'.json')))
            del enc,head,nlihead,opt,sd
        except BaseException as e:
            gov.finish(spec.id,lease['token'],status='FAILED',evidence_sha256=digest([type(e).__name__,str(e)]));raise
    write(OUT/'semantic_results.json',results)
    log('SEMANTIC_SUMMARY',dict(old=results['CP112_SAVED_SCORES']['DEVELOPMENT']['at_half'],variants=list(results),labeled_train=len(train),pairs=len(pairs),
        independent='UNVERIFIED',release='NO GO'))
def sha_tensor(t):
    import hashlib
    return hashlib.sha256(t.detach().cpu().contiguous().numpy().tobytes()).hexdigest()
if __name__=='__main__':main()
