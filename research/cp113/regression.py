"""Official diagnostic regression of new diverse beam and exact saved CP112 frozen head."""
import sys,json,time,pathlib,resource
import torch
from safetensors.torch import load_file
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM,AutoModelForMaskedLM
from cp113_data import sha,write,log,digest
sys.path.insert(0,'research/cp112')
from pilot import exact_model,generate,Heads,T5,T5_REV,T5_HASH,BERT,BERT_REV,BERT_HASH
sys.path.insert(0,'research/cp111')
from data import regression
from scorer import official
P=pathlib.Path
def main():
    torch.set_num_threads(2);assert not torch.cuda.is_available()
    rows=regression();assert len(rows)==922
    root=P('cp113-regression');root.mkdir(exist_ok=True)
    # Existing baseline predictions reused unchanged; only diverse beam inferred afresh.
    tpath=exact_model(T5,T5_REV,T5_HASH,['config.json','generation_config.json','tokenizer_config.json','special_tokens_map.json','spiece.model'])
    tok=AutoTokenizer.from_pretrained(tpath,local_files_only=True);m=AutoModelForSeq2SeqLM.from_pretrained(tpath,local_files_only=True)
    src=[dict(source_id=r['id'],source_sentence=r['source']) for r in rows]
    raw,elapsed=generate(m,tok,src,{'diverse':dict(num_beams=4,num_beam_groups=2,diversity_penalty=.5,num_return_sequences=4,early_stopping=True)})
    del m;write(root/'diverse_raw.json',raw)
    pool={r['id']:list(dict.fromkeys([r['source'],r['t5']]+[x['text'] for x in sorted(r['beam_raw'],key=lambda x:-x['logp'])]+raw[r['id']]['diverse']['candidates'])) for r in rows}
    bp=exact_model(BERT,BERT_REV,BERT_HASH,['tokenizer_config.json','tokenizer.json','special_tokens_map.json'])
    bt=AutoTokenizer.from_pretrained(bp,local_files_only=True);enc=AutoModelForMaskedLM.from_pretrained(bp,local_files_only=True).bert.eval()
    weight=P('cp112-original/bert_multitask_head.safetensors')
    assert sha(weight)=='351de5a4ba80150c2e32e8844787f224e050e3691893e09e256ebac305e0bc3b'
    head=Heads();head.load_state_dict(load_file(weight));head.eval()
    def embed(a,b=None):
        out=[]
        for i in range(0,len(a),32):
            z=bt(a[i:i+32],None if b is None else b[i:i+32],padding=True,truncation=True,max_length=256,return_tensors='pt')
            with torch.inference_mode():out.append(enc(**z).last_hidden_state[:,0])
        return torch.cat(out)
    items=[(r['id'],r['source'],c) for r in rows for c in pool[r['id']]]
    start=time.perf_counter()
    a=[s for _,s,c in items];b=[c for _,s,c in items]
    with torch.inference_mode():z=head(embed(b),embed(a),embed(['Context unavailable [SEP] '+s for s in a],b))[:,4]
    scores={}
    for (rid,s,c),v in zip(items,z.tolist()):scores.setdefault(rid,{})[c]=v
    pred={'diverse_top':{r['id']:(raw[r['id']]['diverse']['candidates'] or [r['source']])[0] for r in rows},
          'cp112_head_unrestricted':{r['id']:max(pool[r['id']],key=lambda c:scores[r['id']][c]) for r in rows}}
    # CP112 calibrated candidate is ABSTAIN_ALL by design; no re-calibration on disclosed regression.
    pred['cp112_abstain_all']={r['id']:r['source'] for r in rows}
    res=official(rows,pred,root/'official')
    diag=dict(rows=len(rows),candidate_texts=len(items),diverse_seconds=elapsed,head_seconds=time.perf_counter()-start,
        head_weight_sha256=sha(weight),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        metrics=res,context='unavailable; out-of-domain diagnostic, no tuning',semantics='UNVERIFIED',release='NO GO')
    # Stored disclosed test text is not copied into new public artifacts.
    write(root/'receipt.json',diag);log('REGRESSION',diag)
if __name__=='__main__':main()
