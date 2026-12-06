"""Bounded acquisition: official CC0 Tatoeba and SNLI 1.0, source hashes and no public raw SNLI redistribution."""
from cp113_data import P,OUT,sha,digest,write,log
import urllib.request,tarfile,zipfile,io,json,re,hashlib,collections,heapq
def fetch(url,p):
    req=urllib.request.Request(url,headers={'User-Agent':'Wolfie-English research CP113'})
    with urllib.request.urlopen(req,timeout=90) as f,open(p,'wb') as o:
        total=0
        while True:
            x=f.read(1<<20)
            if not x:break
            total+=len(x)
            if total>180*1024*1024:raise ValueError('download exceeds 180 MiB')
            o.write(x)
def key(s):return ' '.join(re.findall(r'\w+',s.casefold()))
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def snli(excluded):
    url='https://nlp.stanford.edu/projects/snli/snli_1.0.zip'
    path=P('cp113-snli.zip');fetch(url,path)
    labels={'entailment':0,'neutral':1,'contradiction':2}
    selected={};total=filtered=0
    # Fixed first 600 premise families after filtering; cap three relations per family.
    with zipfile.ZipFile(path) as z,z.open('snli_1.0/snli_1.0_train.jsonl') as f:
        for raw in f:
            total+=1;r=json.loads(raw);a,b=r['sentence1'],r['sentence2'];label=r['gold_label']
            if label not in labels or not (4<=len(a.split())<=32 and 3<=len(b.split())<=32):continue
            if key(a) in excluded or key(b) in excluded or key(a)==key(b):continue
            fid=h(key(a))
            if fid not in selected and len(selected)>=600:continue
            bucket=selected.setdefault(fid,{})
            if label not in bucket:
                bucket[label]=dict(family_id=fid,premise=a,hypothesis=b,label=labels[label],
                    source_id=r['pairID'],dataset_id='SNLI_1.0',license='CC-BY-SA-4.0')
            filtered+=1
    rows=[r for k,b in sorted(selected.items()) for r in b.values()]
    m=dict(dataset_id='SNLI_1.0',version='1.0',license='CC-BY-SA-4.0',source=url,download_sha256=sha(path),
        archive_bytes=path.stat().st_size,source_rows_scanned=total,filter_eligible_seen=filtered,selected_rows=len(rows),
        train_count=len(rows),development_count=0,calibration_count=0,families=len(selected),
        class_counts=dict(collections.Counter(r['label'] for r in rows)),digest=digest(rows),
        provenance='SNLI train human NLI gold, directional only, no GEC/semantic-equivalence gold; no raw corpus or derived weights in public artifacts')
    log('SNLI',m);return rows,m
def tatoeba(excluded):
    url='https://downloads.tatoeba.org/exports/sentences_CC0.tar.bz2'
    path=P('cp113-tatoeba.tar.bz2');fetch(url,path)
    chosen=[];seen=set();total=english=eligible=0
    with tarfile.open(path,'r:bz2') as z:
        members=[m for m in z.getmembers() if m.isfile()]
        assert len(members)==1
        for line in z.extractfile(members[0]):
            total+=1
            r=line.decode('utf-8').rstrip('\n').split('\t')
            if len(r)!=4 or r[1]!='eng':continue
            english+=1;sid,_,s,modified=r
            k=key(s)
            if not sid.isdigit() or k in excluded or k in seen or not re.fullmatch(r"[A-Z][A-Za-z0-9 ,.'?!-]{19,139}",s) or not 5<=len(s.split())<=18 or s[-1] not in '.?!':continue
            seen.add(k);eligible+=1
            rank=int(h('CP113:'+sid),16)
            item=(-rank,sid,dict(source_id=sid,text=s,modified=modified,license='CC0-1.0',grammar_validity=None,provenance='UNVERIFIED'))
            if len(chosen)<500:heapq.heappush(chosen,item)
            elif item>chosen[0]:heapq.heapreplace(chosen,item)
    rows=[x[2] for x in sorted(chosen,reverse=True)]
    m=dict(dataset_id='TATOEBA_CC0',version='download observed at run',license='CC0-1.0',source=url,
        download_sha256=sha(path),archive_bytes=path.stat().st_size,source_rows=total,english_rows=english,
        filtered_count=eligible,selected_count=len(rows),train_count=0,development_count=0,calibration_count=0,
        digest=digest(rows),provenance='official CC0-only export; grammar and translation provenance unverified; acquisition for candidate review, NOT train labels')
    write(OUT/'tatoeba_unverified_pool.json',rows);log('TATOEBA',m);return m
def course():
    files=[];rules=[];examples=[]
    for p in sorted(P('data/curriculum').glob('*.json')):
        obj=json.loads(p.read_text())
        if not isinstance(obj,list):continue
        for item in obj:
            if not isinstance(item,dict):continue
            pack=item.get('pack',item)
            if not isinstance(pack,dict):continue
            g=pack.get('grammar')
            if not isinstance(g,dict):continue
            for ex in g.get('exercises',[]):
                if isinstance(ex,list) and len(ex)>=5 and ex[0]=='choice' and isinstance(ex[2],list) and isinstance(ex[3],int) and 0<=ex[3]<len(ex[2]) and ex[1].count('___')==1:
                    examples.append(dict(source=p.name,day=pack.get('day'),level=pack.get('level'),stem=ex[1],options=ex[2],correct_index=ex[3],explanation=ex[4],provenance='authored curriculum not independently reviewed'))
            rules.append(dict(source=p.name,day=pack.get('day'),level=pack.get('level'),title=g.get('title'),rule=g.get('rule'),example=g.get('example')))
        files.append(dict(path=str(p),sha256=sha(p)))
    m=dict(files=files,rule_entries=len(rules),choice_examples=len(examples),levels=dict(collections.Counter(str(x['level']) for x in examples)),
        independent_review=False,rights='owner project content; external source chain not independently established; audit only, no automatic training labels')
    write(OUT/'course_audit.json',m);log('COURSE',m);return m
def acquire(rows):
    sys_path=None
    excluded={key(r[k]) for r in rows for k in ('source_sentence','candidate_sentence')}
    # Exact overlap with disclosed regression also removed.
    import sys
    sys.path.insert(0,'research/cp111')
    from data import regression
    for r in regression():
        excluded.update(key(x) for x in [r['source']]+r['references'])
    report={};nli=[]
    for name,fn in [('snli',snli),('tatoeba',tatoeba)]:
        try:
            v=fn(excluded)
            if name=='snli':nli,report[name]=v
            else:report[name]=v
        except Exception as e:
            report[name]=dict(status='BLOCKED',error=type(e).__name__+': '+str(e)[:250]);log('ACQUISITION_BLOCKER',dict(source=name,**report[name]))
    report['course']=course();write(OUT/'dataset_manifest.json',report)
    return nli,report
