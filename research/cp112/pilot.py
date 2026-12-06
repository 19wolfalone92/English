"""CP112 real T5 candidate generation and compact BERT candidate-aware research.
No production integration; new authored data only, unknown generated candidates masked."""
import pathlib,sys,json,time,random,resource,collections
import torch
from torch import nn
from torch.nn import functional as F
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM,AutoModelForMaskedLM
from huggingface_hub import snapshot_download
from peft import get_peft_model,LoraConfig,TaskType
from safetensors.torch import save_file
from corpus import sources,sha,digest,write,candidate_row,norm
from diagnostic import metrics,choose,calibrate,oracle,qualifies
P=pathlib.Path
ROOT=P('cp112-output');ROOT.mkdir(exist_ok=True)
sys.path.insert(0,'research/cp109')
from governor import Governor,Experiment
SEED=112
T5='visheratin/t5-efficient-tiny-grammar-correction';T5_REV='a98f126664317cf2e68d33234c7072fdd6b289f3'
T5_HASH={'pytorch_model.bin':'90ddeb20517df53f91ecda2a310465ebdf2eef5e6115d4dad5602c35b8c941e8','tokenizer.json':'d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335'}
BERT='google/bert_uncased_L-4_H-256_A-4';BERT_REV='e202cd790ed869c2af754c3ce19de62ccb3d5f26'
BERT_HASH={'config.json':'61716a972c73e9cc1d6f1165e27e577c1f4012a3cc480e431f427a78d5071ece','pytorch_model.bin':'01671831dfec6818302153919efbfd6ee4ad91dd9fba7f3649bdd6cb7b0f16e4','vocab.txt':'07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3'}
def log(k,v): print('CP112_'+k+' '+json.dumps(v,ensure_ascii=False,sort_keys=True,allow_nan=False),flush=True)
def exact_model(mid,rev,hashes,extra):
    path=P(snapshot_download(mid,revision=rev,allow_patterns=list(hashes)+extra))
    assert path.name==rev and all(sha(path/k)==h for k,h in hashes.items())
    log('MODEL',dict(id=mid,revision=rev,hashes={p.name:sha(p) for p in path.iterdir() if p.is_file()}))
    return path
def generate(m,tok,rows,methods):
    m.eval(); data={r['source_id']:dict() for r in rows}; elapsed={}
    for name,cfg in methods.items():
        start=time.perf_counter(); nret=cfg.get('num_return_sequences',1)
        for group in range(0,len(rows),8):
            b=rows[group:group+8]
            x=tok([r['source_sentence'] for r in b],return_tensors='pt',padding=True)
            with torch.inference_mode(): z=m.generate(**x,do_sample=False,max_new_tokens=64,**cfg)
            assert len(z)==len(b)*nret
            for i,r in enumerate(b):
                valid=[];raw=[]
                for seq in z[i*nret:(i+1)*nret].tolist():
                    raw.append(seq)
                    if seq and seq[0]==0 and 1 in seq[1:]:
                        end=seq.index(1,1)
                        if all(3<=v<32000 for v in seq[1:end]) and all(v==0 for v in seq[end+1:]):
                            s=norm(tok.decode(seq,skip_special_tokens=True))
                            if s:valid.append(s)
                data[r['source_id']][name]=dict(candidates=list(dict.fromkeys(valid)),raw_token_ids=raw)
        elapsed[name]=time.perf_counter()-start
        log('GENERATION',dict(method=name,rows=len(rows),seconds=elapsed[name]))
    return data,elapsed
def merged_pool(rows,raw):
    return {r['source_id']:list(dict.fromkeys([r['source_sentence']]+[c for x in raw[r['source_id']].values() for c in x['candidates']])) for r in rows}
def top(rows,raw,method):
    return {r['source_id']:(raw[r['source_id']][method]['candidates'] or [r['source_sentence']])[0] for r in rows}
def model_rows(rows,raw):
    entries=[]; matched=0; observed=0
    for r in rows:
        sid=r['source_id']; gen={c for x in raw[sid].values() for c in x['candidates']}
        observed+=len(gen); matched+=sum(c in r['controls'] for c in gen)
        for c in sorted(gen|set(r['controls'])):
            z=candidate_row(r,c,'real_generator' if c in gen else 'authored_control')
            z['real_methods']=[k for k,x in raw[sid].items() if c in x['candidates']]
            entries.append(z)
    return entries,dict(real_unique_candidates=observed,real_known_labels=matched,real_unknown=observed-matched)
class Heads(nn.Module):
    def __init__(self):
        super().__init__()
        self.g=nn.Sequential(nn.Linear(256,48),nn.GELU(),nn.Linear(48,1))
        self.n=nn.Sequential(nn.Linear(256,48),nn.GELU(),nn.Linear(48,1))
        self.cross=nn.Sequential(nn.Linear(256,64),nn.GELU(),nn.Linear(64,3))
    def forward(self,c,s,p): return torch.cat([self.g(c),self.n(s),self.cross(p)],dim=1)
def train_rank(rows,raw,base):
    entries,stats=model_rows(rows,raw);write(ROOT/'candidate_rows.json',entries);log('CANDIDATE_DATA',stats)
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True)
    bert=AutoModelForMaskedLM.from_pretrained(base,local_files_only=True).bert.eval()
    for p in bert.parameters():p.requires_grad_(False)
    def enc(a,b=None):
        out=[]
        for i in range(0,len(a),32):
            x=tok(a[i:i+32],None if b is None else b[i:i+32],return_tensors='pt',padding=True,truncation=True,max_length=256)
            with torch.no_grad():out.append(bert(**x).last_hidden_state[:,0])
        return torch.cat(out)
    start=time.perf_counter()
    cv=enc([r['candidate_sentence'] for r in entries])
    sv=enc([r['source_sentence'] for r in entries])
    pv=enc([r['context']+' [SEP] '+r['source_sentence'] for r in entries],[r['candidate_sentence'] for r in entries])
    embed_seconds=time.perf_counter()-start
    fields=['grammar_validity','correction_necessity','semantic_preservation','style_only','edit_appropriateness']
    y=torch.tensor([[float(r[k]) if r[k] is not None else -1. for k in fields] for r in entries])
    train=torch.tensor([i for i,r in enumerate(entries) if r['split_id']=='TRAIN'])
    dev=torch.tensor([i for i,r in enumerate(entries) if r['split_id']=='DEVELOPMENT'])
    cal=torch.tensor([i for i,r in enumerate(entries) if r['split_id']=='CALIBRATION'])
    actual_labeled=[i for i in train.tolist() if entries[i]['origin']=='real_generator' and entries[i]['edit_appropriateness'] is not None]
    known_nonidentity=[i for i in actual_labeled if entries[i]['candidate_sentence']!=entries[i]['source_sentence']]
    pairs=[]
    by=collections.defaultdict(list)
    for i in train.tolist():by[entries[i]['source_id']].append(i)
    for inds in by.values():
        for p in inds:
            if y[p,4]!=1:continue
            for n in inds:
                if y[n,4]==0:pairs.append((p,n))
    log('RANK_TRAIN_ADMISSION',dict(real_labeled=len(actual_labeled),real_nonidentity_labeled=len(known_nonidentity),
        real_pairwise_both_generated=sum(entries[p]['origin']==entries[n]['origin']=='real_generator' for p,n in pairs),
        pairwise_total=len(pairs),known_control_only=sum(entries[i]['origin']=='authored_control' for i in train.tolist())))
    # No claim of candidate-based learning if no nonidentity generated candidate was labeled.
    assert known_nonidentity and pairs, 'no labeled real changed outputs: manual annotation required'
    model=Heads();opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.01)
    def forward(ix):return model(cv[ix],sv[ix],pv[ix])
    def bce(ix):
        z=forward(ix); labels=y[ix];mask=labels>=0
        losses=F.binary_cross_entropy_with_logits(z,labels.clamp(0,1),reduction='none')
        weights=torch.tensor([2. if entries[i]['origin']=='real_generator' else 1. for i in ix.tolist()])[:,None]
        return (losses*mask*weights).sum()/(mask*weights).sum()
    best=None; bestloss=float('inf');rng=random.Random(SEED);st=time.perf_counter()
    for epoch in range(12):
        model.train()
        order=train[torch.randperm(len(train))]
        ps=list(pairs);rng.shuffle(ps)
        for j,ix in enumerate(order.split(48)):
            chunk=ps[(j*48)%len(ps):][:48] or ps[:48]
            p=torch.tensor([q[0] for q in chunk]);n=torch.tensor([q[1] for q in chunk])
            loss=bce(ix)+.5*F.softplus(forward(n)[:,4]-forward(p)[:,4]).mean()
            assert torch.isfinite(loss);opt.zero_grad();loss.backward();opt.step()
        model.eval()
        with torch.no_grad():v=float(bce(dev))
        log('RANK_EPOCH',dict(epoch=epoch+1,dev_bce=v))
        if v<bestloss:bestloss=v;best={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(best);model.eval()
    with torch.no_grad():z=model(cv,sv,pv)
    # Per-head temperature selected on calibration only (small sample, diagnostic).
    temps=[]
    for j in range(len(fields)):
        mask=y[cal,j]>=0; a=z[cal,j][mask];b=y[cal,j][mask]
        options=[(float(F.binary_cross_entropy_with_logits(a/t,b)),t) for t in (.5,.75,1.,1.5,2.,3.,5.)]
        temps.append(min(options)[1])
    prob=(z/torch.tensor(temps)).sigmoid()
    scores=collections.defaultdict(dict)
    for i,r in enumerate(entries):scores[r['source_id']][r['candidate_sentence']]=prob[i].tolist()
    head={}
    for split,ix in [('DEVELOPMENT',dev),('CALIBRATION',cal)]:
        vals={}
        for j,k in enumerate(fields):
            mask=y[ix,j]>=0;a=y[ix,j][mask];b=prob[ix,j][mask]>=.5
            vals[k]=dict(n=len(a),accuracy=float((b==a).float().mean()),positive=int((a==1).sum()),negative=int((a==0).sum()))
            if k=='semantic_preservation':
                vals[k].update(false_safe=int((b&(a==0)).sum()),false_reject=int((~b&(a==1)).sum()),
                    false_safe_rate=float(b[a==0].float().mean()) if (a==0).any() else None,
                    false_rejection_rate=float((~b[a==1]).float().mean()) if (a==1).any() else None)
        head[split]=vals
    save_file(model.state_dict(),ROOT/'bert_multitask_head.safetensors')
    return scores,dict(head_metrics=head,temperatures=temps,field_order=fields,embed_seconds=embed_seconds,training_seconds=time.perf_counter()-st,
        weights_sha256=sha(ROOT/'bert_multitask_head.safetensors'),weights_bytes=(ROOT/'bert_multitask_head.safetensors').stat().st_size,
        training_rows=len(train),real_labeled_train=len(actual_labeled),real_nonidentity_train=len(known_nonidentity),pairs=len(pairs),
        ranking_pairwise_generated=sum(entries[p]['origin']==entries[n]['origin']=='real_generator' for p,n in pairs),best_dev_bce=bestloss,
        base=BERT,base_revision=BERT_REV,scope='weak authored diagnostic; no independent semantic gold')
def main():
    torch.set_num_threads(2);torch.manual_seed(SEED);random.seed(SEED);assert not torch.cuda.is_available()
    rows,manifest=sources();write(ROOT/'dataset_manifest.json',manifest);log('DATA',manifest)
    split={s:[r for r in rows if r['split_id']==s] for s in ('TRAIN','DEVELOPMENT','CALIBRATION')}
    cfg=dict(seed=SEED,threads=2,ranker_epochs=12,generator_steps=32,lora_rank=4,lr=1e-4,base_revisions=[T5_REV,BERT_REV],
        labels='MODEL_ASSISTED, exact known matches only',thresholds=[.60,.35,.45,.99,.02],gpu=0,wall_seconds=1200)
    write(ROOT/'training_config.json',cfg)
    gov=Governor(ROOT/'governor.sqlite',approved_gpus=[],gpu_seconds_budget=0)
    # Existing protected official evaluator is available for regression; no independent expert exam.
    exp=Experiment('cp112-data-candidate-pilot-001','hybrid','CP111','candidate-domain multihead plus new scenario generator',digest(cfg),digest(manifest),sha('research/cp111/scorer.py'),SEED,0,1200,'exact CP111 pinned T5 and BERT')
    admission,why=gov.admit(exp,independent_evaluator=True);assert admission and why=='ADMITTED'
    log('GOVERNOR',dict(id=exp.id,slots=admission['slots'],scope='bounded diagnostic; independent official scorer unchanged, not independent human gold'))
    try:
        p=exact_model(T5,T5_REV,T5_HASH,['config.json','generation_config.json','tokenizer_config.json','special_tokens_map.json','spiece.model'])
        tok=AutoTokenizer.from_pretrained(p,local_files_only=True)
        model=AutoModelForSeq2SeqLM.from_pretrained(p,local_files_only=True)
        methods={'greedy':dict(num_beams=1,num_return_sequences=1),'beam':dict(num_beams=4,num_return_sequences=4,early_stopping=True),
                 'diverse':dict(num_beams=4,num_beam_groups=2,diversity_penalty=.5,num_return_sequences=4,early_stopping=True)}
        raw,elapsed=generate(model,tok,rows,methods);write(ROOT/'base_real_inference.json',raw)
        pool=merged_pool(rows,raw)
        bas={s:{**{k:metrics(rs,top(rs,raw,k)) for k in methods},'oracle':oracle(rs,pool)} for s,rs in split.items()}
        log('BASELINE_DIAGNOSTIC',bas)
        # New corpus, no repeat BLiMP experiment. Small bounded adaptation, no publication of adapter pending rights.
        model=get_peft_model(model,LoraConfig(task_type=TaskType.SEQ_2_SEQ_LM,r=4,lora_alpha=8,lora_dropout=0.,target_modules=['q','v'],bias='none'))
        opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=cfg['lr']);rng=random.Random(SEED)
        train=split['TRAIN'];st=time.perf_counter();model.train()
        for i in range(cfg['generator_steps']):
            b=rng.choices(train,k=8)
            x=tok([r['source_sentence'] for r in b],return_tensors='pt',padding=True)
            y=tok(text_target=[rng.choice(r['reference_corrections']) for r in b],return_tensors='pt',padding=True)['input_ids'];y[y==tok.pad_token_id]=-100
            opt.zero_grad(set_to_none=True);loss=model(**x,labels=y).loss;assert torch.isfinite(loss);loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step()
            if (i+1)%8==0:log('T5_STEP',dict(step=i+1,loss=float(loss.detach())))
        model.save_pretrained('cp112-private-adapter',safe_serialization=True)
        adapter=dict(sha256=sha('cp112-private-adapter/adapter_model.safetensors'),bytes=P('cp112-private-adapter/adapter_model.safetensors').stat().st_size,
            seconds=time.perf_counter()-st,steps=cfg['generator_steps'],distribution='WITHHELD pending base-model derivative rights; ephemeral runner only')
        adapted,adapt_elapsed=generate(model,tok,rows,{'adapted_greedy':methods['greedy'],'adapted_beam':methods['beam']})
        write(ROOT/'adapted_real_inference.json',adapted)
        for sid in raw:raw[sid].update(adapted[sid])
        del model
        pool=merged_pool(rows,raw)
        bpath=exact_model(BERT,BERT_REV,BERT_HASH,['tokenizer_config.json','tokenizer.json','special_tokens_map.json'])
        scores,rank=train_rank(rows,raw,bpath)
        write(ROOT/'candidate_scores.json',scores)
        cal=calibrate(split['CALIBRATION'],pool,scores);write(ROOT/'calibration.json',cal)
        selected=cal['selected']
        if selected:pred,decisions=choose(split['DEVELOPMENT'],pool,scores,selected['config'])
        else:pred={r['source_id']:r['source_sentence'] for r in split['DEVELOPMENT']};decisions={k:'ABSTAIN' for k in pred}
        result=dict(baseline=bas,adapted={s:{k:metrics(rs,top(rs,adapted,k)) for k in ('adapted_greedy','adapted_beam')} for s,rs in split.items()},
            joint_oracle={s:oracle(rs,pool) for s,rs in split.items()},ranker=rank,adapter=adapter,selected=selected,
            joint_development=metrics(split['DEVELOPMENT'],pred),decisions=decisions,base_generation_seconds=elapsed,adapted_generation_seconds=adapt_elapsed,
            peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,official_regression='NOT RUN: no independent semantic/expert gate; disclosed baselines retained',
            independent_semantics='UNVERIFIED',release='NO GO')
        result['decision']='EVALUATION_PENDING' if selected and qualifies(result['joint_development']) else 'DISCARDED'
        write(ROOT/'receipt.json',result);log('RESULT',result)
        assert gov.finish(exp.id,admission['token'],status=result['decision'],evidence_sha256=sha(ROOT/'receipt.json'))
    except BaseException as e:
        gov.finish(exp.id,admission['token'],status='FAILED',evidence_sha256=digest([type(e).__name__,str(e)]));raise
if __name__=='__main__':main()
