import csv,json,collections
rows=list(csv.DictReader(open('qwen-scores.tsv'),delimiter='\t'))
assert len(rows)==96
groups=collections.defaultdict(dict)
for r in rows:
    id,kind=r['case'].rsplit(':',1)
    groups[id][kind]=float(r['score'])
    print('CP97_QWEN_SCORE '+json.dumps(r))
assert len(groups)==48 and all(set(x)=={'good','bad'} for x in groups.values())
for sp in ['development','calibration','validation','heldout']:
    g=[v for k,v in groups.items() if k.startswith(sp+':')]
    print('CP97_QWEN_PAIR '+json.dumps(dict(split=sp,n=len(g),correct=sum(v['good']>v['bad'] for v in g),ties=sum(v['good']==v['bad'] for v in g),good_positive=sum(v['good']>0 for v in g),bad_negative=sum(v['bad']<0 for v in g))))
for r in csv.DictReader(open('qwen-open.tsv'),delimiter='\t'):
    print('CP97_QWEN_OPEN '+json.dumps(dict(**r,output=bytes.fromhex(r['output_hex']).decode('utf-8',errors='replace')),ensure_ascii=False))
