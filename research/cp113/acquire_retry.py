"""Alternative owner-hosted SNLI parquet; no repeat of prior successful corpus acquisition."""
import json,re,hashlib,collections,sys
import pyarrow.parquet as pq
from cp113_data import P,OUT,sha,digest,write,log
from acquire import fetch,key,h
def acquire(rows):
    path=P('cp113-snli-train.parquet')
    rev='cdb5c3d5eed6ead6e5a341c8e56e669bb666725b'
    url='https://huggingface.co/datasets/stanfordnlp/snli/resolve/'+rev+'/plain_text/train-00000-of-00001.parquet'
    fetch(url,path)
    assert sha(path)=='ef9a7b25d97390a62aeda7abe26aec8640600f50b818eaeb9107097d60ac6620'
    excluded={key(r[k]) for r in rows for k in ('source_sentence','candidate_sentence')}
    sys.path.insert(0,'research/cp111')
    from data import regression
    for r in regression():excluded.update(key(x) for x in [r['source']]+r['references'])
    src=pq.ParquetFile(path)
    selected={};total=filtered=0
    for batch in src.iter_batches(batch_size=8192,columns=['premise','hypothesis','label']):
        for r in batch.to_pylist():
            i=total;total+=1
            a,b,label=r['premise'],r['hypothesis'],r['label']
            if label not in (0,1,2) or not (4<=len(a.split())<=32 and 3<=len(b.split())<=32):continue
            if key(a) in excluded or key(b) in excluded or key(a)==key(b):continue
            fid=h(key(a))
            if fid not in selected and len(selected)>=600:continue
            bucket=selected.setdefault(fid,{})
            if label not in bucket:bucket[label]=dict(family_id=fid,premise=a,hypothesis=b,label=label,
                source_id='train-row-'+str(i),dataset_id='SNLI_1.0',license='CC-BY-SA-4.0')
            filtered+=1
    assert total==550152 and len(selected)==600
    nli=[r for k,b in sorted(selected.items()) for r in b.values()]
    m=dict(dataset_id='SNLI_1.0',version=rev,license='CC-BY-SA-4.0',source=url,download_sha256=sha(path),
        archive_bytes=path.stat().st_size,source_rows_scanned=total,filter_eligible_seen=filtered,
        selected_rows=len(nli),train_count=len(nli),development_count=0,calibration_count=0,families=len(selected),
        class_counts=dict(collections.Counter(r['label'] for r in nli)),digest=digest(nli),
        provenance='Stanford NLP official dataset repository; original SNLI train human directional NLI gold, not semantic equivalence; no raw SNLI/derived weights published')
    write(OUT/'dataset_manifest.json',{'snli':m});log('SNLI_ALTERNATE',m);return nli,{'snli':m}
