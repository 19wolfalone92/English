"""Use previously acquired CC0 pool for actual T5 candidate inference; not grammatical gold."""
import sys,json,time,resource,collections
import torch
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
from cp113_data import P,sha,digest,write,log
sys.path.insert(0,'research/cp112')
from pilot import exact_model,generate,T5,T5_REV,T5_HASH
def main():
    torch.set_num_threads(2);assert not torch.cuda.is_available()
    pool=json.loads(P('cp113-prior-semantic/tatoeba_unverified_pool.json').read_text())
    assert len(pool)==500 and len({r['source_id'] for r in pool})==500
    assert digest(pool)=='f0e85ac5eecc7c89859995defbdf7c943b3c685c123c2452fb17b1a8a3c60aae'
    assert all(r['license']=='CC0-1.0' and r['grammar_validity'] is None for r in pool)
    p=exact_model(T5,T5_REV,T5_HASH,['config.json','generation_config.json','tokenizer_config.json','special_tokens_map.json','spiece.model'])
    tok=AutoTokenizer.from_pretrained(p,local_files_only=True);m=AutoModelForSeq2SeqLM.from_pretrained(p,local_files_only=True)
    rows=[dict(source_id=r['source_id'],source_sentence=r['text']) for r in pool]
    methods={'greedy':dict(num_beams=1,num_return_sequences=1),'beam':dict(num_beams=4,num_return_sequences=4,early_stopping=True),
        'diverse':dict(num_beams=4,num_beam_groups=2,diversity_penalty=.5,num_return_sequences=4,early_stopping=True)}
    raw,elapsed=generate(m,tok,rows,methods);result=[];counts=collections.Counter()
    for r in pool:
        sid=r['source_id'];s=r['text'];candidates={c for v in raw[sid].values() for c in v['candidates']}
        counts['unique_generated']+=len(candidates);counts['changed_generated']+=sum(c!=s for c in candidates)
        for k in methods:
            c=raw[sid][k]['candidates']
            counts[k+'_top_changed']+=bool(c and c[0]!=s)
            counts[k+'_no_valid_output']+=not c
        result.append(dict(source_id=sid,source_sentence=s,license='CC0-1.0',candidate_pool=sorted(candidates|{s}),variants=raw[sid],label_provenance='UNVERIFIED'))
    out=P('cp113-tatoeba');write(out/'candidate_pool.json',result)
    receipt=dict(source_families=len(pool),counts=dict(counts),seconds=elapsed,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        candidate_digest=digest(result),source_digest=digest(pool),scope='actual inference on official CC0 sentences; no assumed correct input or gold correction, no training or metric claim')
    write(out/'receipt.json',receipt);log('TATOEBA_REAL_INFERENCE',receipt)
if __name__=='__main__':main()
