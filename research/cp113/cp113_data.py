"""CP113: immutable CP112 artifact readback and model-assisted candidate annotations.
No regeneration, no claim of independent linguistic gold."""
import pathlib,json,hashlib,collections,difflib,re,sys,math
P=pathlib.Path
ROOT=P('research/cp113')
OUT=P('cp113-semantic');OUT.mkdir(exist_ok=True)
def sha(p):
    h=hashlib.sha256()
    with P(p).open('rb') as f:
        for x in iter(lambda:f.read(1<<20),b''): h.update(x)
    return h.hexdigest()
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def write(p,x):
    P(p).parent.mkdir(parents=True,exist_ok=True)
    P(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
def log(tag,x):print('CP113_'+tag+' '+json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False),flush=True)
def edits(a,b):
    x=re.findall(r"\w+|[^\w\s]",a);y=re.findall(r"\w+|[^\w\s]",b)
    return [dict(op=op,source_start=i,source_end=j,target_start=k,target_end=l,source=x[i:j],target=y[k:l])
            for op,i,j,k,l in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes() if op!='equal']
def load():
    base=P('cp112-original')
    expected={'candidate_rows.json':'f4b95f3b6ae81d4223f1533a5c75baebfed1498ab3fa7a00de51e48bd75aa2b4',
        'candidate_scores.json':'48d97437d032f59b742876bc9bf9365cc07cd32d05d8f9bbd3df73f45ce3d876',
        'bert_multitask_head.safetensors':'351de5a4ba80150c2e32e8844787f224e050e3691893e09e256ebac305e0bc3b'}
    assert all(sha(base/k)==v for k,v in expected.items())
    rows=json.loads((base/'candidate_rows.json').read_text())
    scores=json.loads((base/'candidate_scores.json').read_text())
    a=json.loads((ROOT/'annotations.json').read_text())['annotations']
    unknown={i for i,r in enumerate(rows) if r['label_provenance']=='UNVERIFIED'}
    assert len(rows)==563 and unknown==set(map(int,a)) and len(unknown)==195
    counts=collections.Counter(); categories=collections.Counter();queue=[]
    for i,r in enumerate(rows):
        r['original_index']=i
        r['candidate_edit_spans']=edits(r['source_sentence'],r['candidate_sentence'])
        r['semantic_change_type']='AUTHORED_CONTROL'
        r['annotation_confidence']='MODEL_ASSISTED_ORIGINAL'
        if i not in unknown:continue
        code,kind=a[str(i)];needed=r['correction_necessity']
        g,s={'S':(True,True),'H':(True,False),'P':(False,True),'X':(False,False),'U':(None,None),'Q':(None,None)}[code]
        r.update(grammar_validity=g,semantic_preservation=s,
                 edit_appropriateness=(bool(needed and g and s) if g is not None and s is not None else None),
                 style_only=(not needed if code=='S' else (False if code in ('H','P','X') else None)),
                 label_provenance=('MODEL_ASSISTED' if s is not None else 'UNVERIFIED'),
                 annotation_confidence=('CONSERVATIVE_MODEL_ASSISTED' if s is not None else 'UNKNOWN'),
                 semantic_change_type=kind,annotation_code=code,
                 annotation_reason={'S':'same proposition or acceptable form variant','H':'changed proposition or intended reference',
                   'P':'remaining form error with recoverable intended proposition','X':'form error and proposition change',
                   'U':'context or interpretation insufficient','Q':'form and/or interpretation uncertain'}[code])
        counts[(r['split_id'],code)]+=1;categories[kind]+=1
        score=scores[r['source_id']][r['candidate_sentence']]
        queue.append(dict(index=i,source_id=r['source_id'],split=r['split_id'],category=kind,code=code,
            previous_semantic_probability=score[2],
            priority=(3 if s is False and score[2]>=.5 else 2 if s is None else 1)+abs(score[2]-.5)))
    queue.sort(key=lambda r:(r['split']!='TRAIN',-r['priority'],r['index']))
    m=dict(original_rows=len(rows),reviewed=len(unknown),counts={s:{k:v for (a,k),v in counts.items() if a==s} for s in ('TRAIN','DEVELOPMENT','CALIBRATION')},
        semantic_categories=dict(categories),original_sha256=expected,annotated_sha256=digest(rows),
        family_counts={s:len({r['family_id'] for r in rows if r['split_id']==s}) for s in ('TRAIN','DEVELOPMENT','CALIBRATION')},
        remaining_unknown=sum(r['semantic_preservation'] is None for r in rows),labels='MODEL_ASSISTED; not human gold')
    write(OUT/'candidate_annotations.json',rows);write(OUT/'active_learning_queue.json',queue);write(OUT/'annotation_manifest.json',m);log('ANNOTATION',m)
    return rows,scores,m
if __name__=='__main__':load()
