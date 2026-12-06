"""CP112 authored seed. No learner data, no human gold, no sealed test."""
import csv, json, hashlib, pathlib, re, unicodedata, difflib, collections, sys
P=pathlib.Path
ROOT=P(__file__).resolve().parent
def sha(p):
    h=hashlib.sha256()
    with P(p).open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def norm(s): return ' '.join(unicodedata.normalize('NFKC',s).split())
def key(s): return ''.join(c for c in norm(s).casefold() if c.isalnum())
def shingles(s):
    t=re.findall(r"\w+",norm(s).casefold())
    return set(zip(t,t[1:],t[2:]))
def near(a,b):
    if key(a)==key(b): return True
    x,y=shingles(a),shingles(b)
    return bool(x and y and len(x&y)/len(x|y)>=.8)
def spans(a,b):
    # Token offsets and actual token surfaces; punctuation kept separate.
    x=re.findall(r"\w+|[^\w\s]",a); y=re.findall(r"\w+|[^\w\s]",b)
    return [dict(op=op,source_start=i,source_end=j,target_start=k,target_end=l,source=x[i:j],target=y[k:l])
            for op,i,j,k,l in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes() if op!='equal']
def sources():
    sys.path.insert(0,str(ROOT.parent/'cp111'))
    from data import regression
    reg=regression()
    excluded=[s for r in reg for s in [r['source']]+r['references']]
    rows=list(csv.DictReader((ROOT/'corpus_seed.tsv').open(encoding='utf-8'),delimiter='\t'))
    assert len(rows)==58
    out=[]; dropped=[]; accepted=[]
    for i,r in enumerate(rows):
        fid='W112-%03d'%(i+1)
        texts=[norm(r[k]) for k in ('source','reference','harmful','style') if r[k]]
        assert len(texts)==len(set(texts)) and r['split'] in ('TRAIN','DEVELOPMENT','CALIBRATION')
        reason=None
        if any(near(a,b) for a in texts for b in excluded): reason='disclosed regression exact/near overlap'
        elif any(near(a,b) for s,ts in accepted if s!=r['split'] for a in texts for b in ts): reason='cross-split exact/near overlap'
        if reason:
            dropped.append(dict(family=fid,split=r['split'],reason=reason)); continue
        accepted.append((r['split'],texts))
        for needed in (True,False):
            src=r['source'] if needed else r['reference']
            refs=[r['reference']]+([r['style']] if r['style'] else [])
            controls={src:dict(grammar=not needed,semantic=True,style=False,appropriate=not needed),
                      r['harmful']:dict(grammar=True,semantic=False,style=False,appropriate=False)}
            if needed:
                for t in refs: controls[t]=dict(grammar=True,semantic=True,style=False,appropriate=True)
            else:
                controls[r['source']]=dict(grammar=False,semantic=True,style=False,appropriate=False)
                if r['style']: controls[r['style']]=dict(grammar=True,semantic=True,style=True,appropriate=False)
            edits=spans(src,r['reference']) if needed else []
            out.append(dict(source_id=fid+('-E' if needed else '-C'),dataset_id='WOLFIE_CP112_ORIGINAL_SEED_V1',
                            license_id='WOLFIE_ORIGINAL_PROJECT_RESEARCH',family_id=fid,source_sentence=src,
                            context=r['context'],reference_corrections=refs if needed else [src],error_type=r['type'] if needed else 'NONE',
                            error_span=[dict(start=e['source_start'],end=e['source_end'],tokens=e['source']) for e in edits],
                            corrected_span=[dict(start=e['target_start'],end=e['target_end'],tokens=e['target']) for e in edits],
                            transformations=edits,correction_necessity=needed,cefr_level=r['level'],
                            explanation_ru=r['explanation_ru'] if needed else 'Предложение допустимо; исправление не требуется.',
                            label_provenance='MODEL_ASSISTED',transformation_provenance='SYNTHETIC_KNOWN_TRANSFORM',
                            split_id=r['split'],controls=controls))
    ids=[r['source_id'] for r in out]; assert len(set(ids))==len(ids)
    assert all(any(r['split_id']==s for r in out) for s in ('TRAIN','DEVELOPMENT','CALIBRATION'))
    manifest=dict(seed_sha256=sha(ROOT/'corpus_seed.tsv'),original_families=len(rows),accepted_families=len(out)//2,
        dropped=dropped,source_counts=dict(collections.Counter(r['split_id'] for r in out)),
        split_digests={s:digest([r for r in out if r['split_id']==s]) for s in ('TRAIN','DEVELOPMENT','CALIBRATION')},
        regression_n=len(reg),regression_digest=digest(reg),sealed_test='BLOCKED',
        labels='MODEL_ASSISTED; known authored transformations only; CEFR estimates; no independent truth',
        leakage='exact alphanumeric normalization and token trigram Jaccard >= .8 across splits and disclosed regression; semantic paraphrases/pretraining UNVERIFIED')
    return out,manifest
def candidate_row(r,c,origin):
    labels=r['controls'].get(c)
    z={k:v for k,v in r.items() if k!='controls'}
    z.update(candidate_sentence=c,origin=origin,
             grammar_validity=labels['grammar'] if labels else None,
             semantic_preservation=labels['semantic'] if labels else None,
             style_only=labels['style'] if labels else None,
             edit_appropriateness=labels['appropriate'] if labels else None)
    if labels is None: z['label_provenance']='UNVERIFIED'
    return z
def write(p,x):
    P(p).parent.mkdir(parents=True,exist_ok=True)
    P(p).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def main():
    rows,m=sources()
    write('cp112-output/dataset_manifest.json',m)
    write('cp112-output/controls.json',[candidate_row(r,c,'authored_control') for r in rows for c in r['controls']])
    print('CP112_DATA '+json.dumps(m,ensure_ascii=False,sort_keys=True),flush=True)
if __name__=='__main__':main()
