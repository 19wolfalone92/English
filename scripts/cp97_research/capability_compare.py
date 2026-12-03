import csv,json,statistics,collections
from pathlib import Path
allrows={}
for label in ['small','larger']:
    r=list(csv.DictReader(Path(label+'-score.tsv').open(),delimiter='\t'))
    o=list(csv.DictReader(Path(label+'-open.tsv').open(),delimiter='\t'))
    assert len(r)==96 and len(o)==8
    groups=collections.defaultdict(dict)
    for x in r:
        k,kind=x['case'].rsplit(':',1)
        groups[k][kind]=float(x['score'])
        print('CP97_CAPABILITY_SCORE '+json.dumps(dict(model=label,**x)))
    assert len(groups)==48 and all(set(x)=={'good','bad'} for x in groups.values())
    allrows[label]=groups
    for x in o:
        print('CP97_CAPABILITY_OPEN '+json.dumps(dict(model=label,**x,output=bytes.fromhex(x['output_hex']).decode('utf-8',errors='replace')),ensure_ascii=False))
    for split in ['development','calibration','validation','heldout']:
        g=[x for k,x in groups.items() if k.startswith(split+':')]
        print('CP97_CAPABILITY_PAIR '+json.dumps(dict(model=label,split=split,n=len(g),correct=sum(x['good']>x['bad'] for x in g),ties=sum(x['good']==x['bad'] for x in g),good_positive=sum(x['good']>0 for x in g),bad_negative=sum(x['bad']<0 for x in g))))
    print('CP97_CAPABILITY_SUMMARY '+json.dumps(dict(model=label,correct=sum(x['good']>x['bad'] for x in groups.values()),n=len(groups),median_score_ms=statistics.median(float(x['ms']) for x in r),median_open_ms=statistics.median(float(x['ms']) for x in o),scope='same-run host diagnostic, known previously exposed tasks, not an independent pedagogical exam')))
assert set(allrows['small'])==set(allrows['larger'])
g=allrows['small'];h=allrows['larger']
a={k:g[k]['good']>g[k]['bad'] for k in g};b={k:h[k]['good']>h[k]['bad'] for k in h}
print('CP97_CAPABILITY_PAIRED '+json.dumps(dict(both_correct=sum(a[k] and b[k] for k in a),small_only=sum(a[k] and not b[k] for k in a),larger_only=sum(not a[k] and b[k] for k in a),both_wrong=sum(not a[k] and not b[k] for k in a),scope='descriptive, correlated template families, no independent final inference')))
