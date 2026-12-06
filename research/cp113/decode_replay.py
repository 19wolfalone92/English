"""CP113 terminal-token audit: re-decode already saved beams; official scorer unchanged."""
import sys,json,time,collections,resource
import torch
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
from cp113_data import P,sha,digest,write,log
sys.path.insert(0,'research/cp112')
from pilot import exact_model,T5,T5_REV,T5_HASH
from diagnostic import metrics,oracle
from corpus import sources
sys.path.insert(0,'research/cp111')
from data import regression
from scorer import official
def decode(seq,tok,relaxed):
    if not seq or seq[0]!=0 or 1 not in seq[1:]:return None,'START_OR_EOS'
    end=seq.index(1,1);payload=seq[1:end];tail=seq[end+1:]
    if not all(3<=v<32000 for v in payload):return None,'PAYLOAD'
    if any(v not in ((0,1) if relaxed else (0,)) for v in tail):return None,'POST_EOS'
    s=' '.join(tok.decode(payload,skip_special_tokens=True).strip().split())
    return (s,'VALID') if s else (None,'EMPTY')
def pools(rows,raw,tok):
    result={};counts=collections.Counter()
    for r in rows:
        sid=r['source_id'];s=r['source_sentence'];seqs=raw[sid]
        res={}
        for policy,relaxed in [('strict',False),('terminal_special_only',True)]:
            candidates=[];reasons=[]
            for seq in seqs:
                v,why=decode(seq,tok,relaxed);counts[policy+'_'+why]+=1;reasons.append(why)
                if v:candidates.append(v)
            res[policy]=list(dict.fromkeys(candidates))
            counts[policy+'_no_candidates']+=not candidates
        # The old accepted candidates must never disappear under terminal-only policy.
        assert set(res['strict'])<=set(res['terminal_special_only'])
        result[sid]=res
    return result,dict(counts)
def main():
    torch.set_num_threads(2);assert not torch.cuda.is_available()
    root=P('cp113-decode');root.mkdir(exist_ok=True)
    p=exact_model(T5,T5_REV,T5_HASH,['config.json','generation_config.json','tokenizer_config.json','special_tokens_map.json','spiece.model'])
    tok=AutoTokenizer.from_pretrained(p,local_files_only=True);m=AutoModelForSeq2SeqLM.from_pretrained(p,local_files_only=True).eval()
    cfg=dict(tokenizer_pad=tok.pad_token_id,tokenizer_eos=tok.eos_token_id,model_pad=m.config.pad_token_id,
        model_eos=m.config.eos_token_id,generation_pad=m.generation_config.pad_token_id,generation_eos=m.generation_config.eos_token_id,
        decoder_start=m.config.decoder_start_token_id,model_revision=T5_REV,
        generation_config_sha256=sha(p/'generation_config.json') if (p/'generation_config.json').is_file() else None)
    assert tok.pad_token_id==0 and tok.eos_token_id==1 and m.config.decoder_start_token_id==0
    log('DECODER_CONFIG',cfg)
    r112,manifest=sources()
    orig=json.loads(P('cp112-original/base_real_inference.json').read_text())
    raw={sid:v['beam']['raw_token_ids'] for sid,v in orig.items()}
    pp,c112=pools(r112,raw,tok)
    # Strict decode must reproduce original recorded outputs, not silently change decoder semantics.
    assert all(pp[sid]['strict']==v['beam']['candidates'] for sid,v in orig.items())
    t=json.loads(P('cp113-tatoeba-original/candidate_pool.json').read_text());assert len(t)==500
    tr=[dict(source_id=r['source_id'],source_sentence=r['source_sentence']) for r in t]
    rt={r['source_id']:r['variants']['beam']['raw_token_ids'] for r in t}
    pt,ct=pools(tr,rt,tok)
    assert all(pt[r['source_id']]['strict']==r['variants']['beam']['candidates'] for r in t)
    # Reject actual lexical content after EOS, even under terminal-only policy.
    assert decode([0,100,1,1],tok,False)[0] is None
    assert decode([0,100,1,1],tok,True)[0] is not None
    assert decode([0,100,1,57],tok,True)[0] is None
    assert decode([0,100,0],tok,True)[0] is None
    d={}
    for s in ('TRAIN','DEVELOPMENT','CALIBRATION'):
        rr=[r for r in r112 if r['split_id']==s];d[s]={}
        for k in ('strict','terminal_special_only'):
            pred={r['source_id']:(pp[r['source_id']][k] or [r['source_sentence']])[0] for r in rr}
            d[s][k]=metrics(rr,pred)
    write(root/'cp112_redecoded.json',pp);write(root/'tatoeba_redecoded.json',pt)
    log('DECODE_SAVED',dict(cp112=c112,tatoeba=ct,controlled_diagnostic=d))
    rows=regression();rr=[dict(source_id=r['id'],source_sentence=r['source']) for r in rows]
    raw={};st=time.perf_counter()
    for i in range(0,len(rr),8):
        batch=rr[i:i+8];x=tok([r['source_sentence'] for r in batch],return_tensors='pt',padding=True)
        with torch.inference_mode():z=m.generate(**x,do_sample=False,max_new_tokens=64,num_beams=4,num_return_sequences=4,early_stopping=True)
        assert len(z)==4*len(batch)
        for j,r in enumerate(batch):raw[r['source_id']]=z[4*j:4*j+4].tolist()
    generated=time.perf_counter()-st;rp,cr=pools(rr,raw,tok)
    pred={k:{r['source_id']:(rp[r['source_id']][k] or [r['source_sentence']])[0] for r in rr} for k in ('strict','terminal_special_only')}
    scores=official(rows,pred,root/'official')
    receipt=dict(config=cfg,cp112=c112,tatoeba=ct,controlled_diagnostic=d,regression=cr,official=scores,
        raw_regression_digest=digest(raw),generated_seconds=generated,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        tests='4/4 terminal structure; exact strict replay of 616 inputs; terminal-only policy does not validate linguistic content',release='NO GO')
    write(root/'receipt.json',receipt);log('DECODE_RESULT',receipt)
if __name__=='__main__':main()
