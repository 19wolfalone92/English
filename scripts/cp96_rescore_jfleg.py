import json,sys,pathlib,subprocess,collections,unicodedata
from nltk.tokenize import TreebankWordTokenizer,TreebankWordDetokenizer
from nltk.translate.gleu_score import corpus_gleu
root=pathlib.Path('jfleg-external/test')
src=(root/'test.src').read_text().splitlines(); refs=[(root/f'test.ref{i}').read_text().splitlines() for i in range(4)]
assert len(src)==747 and all(len(r)==747 for r in refs)
rows=[]
for l in pathlib.Path(sys.argv[1]).read_text(errors='replace').splitlines():
    marker='Z CP96_T5_ROW '
    if marker in l:
        r=json.loads(l.split(marker,1)[1]);rows.append(r)
assert len(rows)==747 and [r['index'] for r in rows]==list(range(747))
assert all(r['input']==src[r['index']] for r in rows)
assert sum(r['error'] is not None for r in rows)==11
tok=TreebankWordTokenizer();detok=TreebankWordDetokenizer()
def tokenize(s):return ' '.join(tok.tokenize(s.replace('\r',' ').replace('\n',' ')))
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def canonical(s):return norm(tokenize(detok.detokenize(s.split())))
for r in rows:r['detok']=detok.detokenize(r['input'].split())
pathlib.Path('cp96-rows.json').write_text(json.dumps(rows,ensure_ascii=False))
subprocess.run(['node','scripts/cp96_rescore_rules.mjs','cp96-rows.json',sys.argv[2],'cp96-rule-results.json'],check=True)
rules=json.loads(pathlib.Path('cp96-rule-results.json').read_text());assert len(rules)==747
allrefs=[{canonical(a[i]) for a in refs} for i in range(747)]
sources=[canonical(s) for s in src]
variants={'unchanged':src,'t5':[tokenize(r['output']) if r['output'] else '' for r in rows]}
for name in ['cp90_rules','cp90_hybrid','cp96_rules','cp96_hybrid']:
    variants[name]=[src[i] if r.get(name)==rows[i]['detok'] else tokenize(r[name]) if r.get(name) else '' for i,r in enumerate(rules)]
for name,outputs in variants.items():
    p=pathlib.Path(name+'.hyp');p.write_text(''.join(x+'\n' for x in outputs))
    h=[canonical(s) for s in outputs]; changed=[i for i in range(747) if h[i]!=sources[i]]
    clean=[i for i in range(747) if sources[i] in allrefs[i]]; errors=[i for i in range(747) if sources[i] not in allrefs[i]]
    tp=sum(h[i] in allrefs[i] for i in errors if i in changed)
    nchange=len(changed); precision=tp/nchange if nchange else None; recall=tp/len(errors)
    f05=1.25*precision*recall/(.25*precision+recall) if precision and recall else 0
    summary=dict(variant=name,n=747,nonempty=sum(bool(x) for x in outputs),exact_any=sum(h[i] in allrefs[i] for i in range(747)),changed=nchange,source_reference_exact=len(clean),changed_clean_outside_refs=sum(h[i] not in allrefs[i] for i in clean if i in changed),exact_changed_errors=tp,sentence_precision=precision,sentence_recall=recall,sentence_f05=f05,scope='sentence-level normalized reference matching; not grammar adjudication or ERRANT')
    print('CP96_RESCORE '+json.dumps(summary),flush=True)
    subprocess.run([sys.executable,'jfleg-external/eval/gleu.py','-r',*[str(root/f'test.ref{i}') for i in range(4)],'-s',str(root/'test.src'),'--hyp',str(p)],check=True)
print('CP96_STATUS '+json.dumps({v:collections.Counter(r[v] for r in rules) for v in ['cp90_status','cp96_status']}))
for r in rules:print('CP96_RULE_ROW '+json.dumps(r,ensure_ascii=False))
