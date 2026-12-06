"""Fixed weak-label diagnostic; NOT ERRANT, GLEU, or independent semantic gold."""
import itertools, math
def metrics(rows,pred):
    n=len(rows); need=sum(r['correction_necessity'] for r in rows); clean=n-need
    changed=tp=clean_changed=safe=known_harm=unknown=0
    for r in rows:
        c=pred[r['source_id']]; s=r['source_sentence']
        if c==s: continue
        changed+=1; clean_changed+=not r['correction_necessity']
        label=r['controls'].get(c)
        tp+=bool(r['correction_necessity'] and label and label['appropriate'])
        safe+=bool(label and label['semantic'])
        known_harm+=bool(label and not label['semantic'])
        unknown+=label is None
    fp=changed-tp; fn=need-tp
    return dict(n=n,needed=need,clean=clean,tp=tp,fp_lower_bound_experiment=fp,fn=fn,changed=changed,
        precision_lower=tp/changed if changed else None,recall_lower=tp/need if need else None,
        f05_lower=1.25*tp/(1.25*tp+fp+.25*fn) if 1.25*tp+fp+.25*fn else None,
        clean_false_rate=clean_changed/clean if clean else None,coverage=changed/n if n else None,
        semantic_lower=safe/changed if changed else None,known_harmful=known_harm,unknown_changed=unknown,
        scope='source-level controlled weak labels, unknown outputs not credited; not official ERRANT/semantic')
def choose(rows,pool,scores,config):
    out={}; decisions={}
    for r in rows:
        sid=r['source_id']; s=r['source_sentence']; vals=scores[sid]
        eligible=[c for c in pool[sid] if c!=s and vals[c][0]>=config[0] and vals[c][1]>=config[1]
                  and vals[c][2]>=config[2] and vals[c][3]<.5 and vals[c][4]-vals[s][4]>=config[3]]
        if eligible:
            out[sid]=max(eligible,key=lambda c:vals[c][4]);decisions[sid]='ACCEPT'
        else:
            out[sid]=s;decisions[sid]='REJECT' if vals[s][1]<config[1] else 'ABSTAIN'
    return out,decisions
def qualifies(x):
    return x['precision_lower'] is not None and x['precision_lower']>=.60 and x['recall_lower']>=.35 and x['f05_lower']>=.45 and x['clean_false_rate']<=.02 and x['semantic_lower'] is not None and x['semantic_lower']>=.99
def calibrate(rows,pool,scores):
    grid=[]
    for cfg in itertools.product((.4,.6,.8),(.4,.6,.8),(.5,.7,.9,.99),(0.,.1,.2)):
        p,d=choose(rows,pool,scores,cfg); m=metrics(rows,p)
        grid.append(dict(config=cfg,metrics=m))
    ok=[x for x in grid if qualifies(x['metrics'])]
    best=max(ok,key=lambda x:(x['metrics']['f05_lower'],x['metrics']['recall_lower'])) if ok else None
    return dict(grid=grid,selected=best,scope='weak calibration only; no human/independent gate')
def oracle(rows,pool):
    needed=[r for r in rows if r['correction_necessity']]
    hits=sum(any(r['controls'].get(c,{}).get('appropriate',False) for c in pool[r['source_id']]) for r in needed)
    return dict(needed=len(needed),known_whole_candidate_hits=hits,known_whole_candidate_oracle_lower=hits/len(needed) if needed else None)
