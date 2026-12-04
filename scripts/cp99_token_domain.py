import pathlib, json, hashlib, subprocess, tarfile, unicodedata, collections
from tokenizers import Tokenizer
from nltk.tokenize import TreebankWordDetokenizer
p=pathlib.Path('model/tokenizer.json')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335'
tok=Tokenizer.from_file(str(p))
spec=json.loads(p.read_bytes()); assert spec['model']['type']=='Unigram' and spec['model']['unk_id']==2
special={x['id'] for x in spec['added_tokens'] if x['special']}
vocab=set(tok.get_vocab().values())
valid={i for i in range(32128) if i in vocab and i not in special}
assert len(vocab)==32100 and len(valid)==31997
assert special=={0,1,2}|set(range(32000,32100))
assert set(range(32128))-vocab==set(range(32100,32128))
# The previous guard is extracted from the actual original product source, not a surrogate model.
old=subprocess.check_output(['git','show','706ea3bfed056048b3c4f7cb6037bee7fe4e7654:app/src/main/java/com/wolfie/english/GecEngine.java'],text=True)
assert 'if(next<3||next>=32128)throw new UnrepresentableOutput();' in old
old_allowed=set(range(3,32128))
assert len(old_allowed-valid)==128 and not valid-old_allowed
new={int(x) for x in subprocess.check_output(['java','-cp','/tmp/cp99-token-domain','com.wolfie.english.Cp99TokenDomainProbe'],text=True).splitlines()}
assert new==valid
engine=pathlib.Path('app/src/main/java/com/wolfie/english/GecEngine.java').read_text()
assert 'if(!GecTokenDomain.isTextToken(next))throw new UnrepresentableOutput();' in engine
assert 'i<ids.length-1;i++)if(!GecTokenDomain.isTextToken(ids[i]))throw new UnrepresentableInput();' in engine
print('CP99_TOKEN_DOMAIN',json.dumps(dict(ids_checked=32128,previous_false_accept=len(old_allowed-valid),candidate_false_accept=len(new-valid),candidate_false_reject=len(valid-new),ordinary=len(valid),special=len(special),missing=len(set(range(32128))-vocab),model_type=spec['model']['type'],byte_fallback=spec['model'].get('byte_fallback',False),normalizer_type=spec['normalizer']['type'])))
# Demonstrate loss without printing learner data or using a fabricated model.
ids=tok.encode('The relay is open.').ids[:-1]
base=tok.decode(ids,skip_special_tokens=True)
assert base
assert tok.decode(ids[:2]+[32000]+ids[2:],skip_special_tokens=True)==base
assert tok.decode(ids[:2]+[32100]+ids[2:],skip_special_tokens=True)==base
print('CP99_SILENT_DECODE_WITNESS special=32000 missing=32100 removed=true')
def inspect(name,rows,expected_indices=None,source_indices=None):
    counts=collections.Counter(); bad=[]
    for i,s in enumerate(rows):
        e=tok.encode(s)
        if 2 not in e.ids: continue
        row_index=source_indices[i] if source_indices is not None else i
        bad.append(i)
        for tid,(a,b) in zip(e.ids,e.offsets):
            if tid!=2:continue
            chunk=s[a:b]
            for ch in chunk:
                counts[(f'U+{ord(ch):04X}',unicodedata.name(ch,'UNNAMED'),unicodedata.category(ch))]+=1
        print('CP99_OOV_ROW',json.dumps(dict(dataset=name,index=row_index,unknown_count=e.ids.count(2),source_sha256=hashlib.sha256(s.encode()).hexdigest())))
    if expected_indices is not None:assert bad==expected_indices,(name,bad)
    print('CP99_OOV_SUMMARY',json.dumps(dict(dataset=name,n=len(rows),unknown_rows=len(bad),indices=bad,characters=[dict(codepoint=k[0],name=k[1],category=k[2],count=v) for k,v in sorted(counts.items())])))
    return bad
jf=pathlib.Path('jfleg-cp98/test/test.src')
rows=jf.read_text(encoding='utf-8').splitlines();assert len(rows)==747
print('CP99_JFLEG_SHA256',hashlib.sha256(jf.read_bytes()).hexdigest())
inspect('JFLEG-test',rows,[32,63,75,86,184,198,264,321,405,436,441,447,611,620,655])
archive=pathlib.Path('wi-locness.tar.gz')
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='d5cbf68cda3da0c3af69dd672614d07287bfe996b87da0c75051d5349d76c666'
with tarfile.open(archive,'r:gz') as a:
    m=[m for m in a.getmembers() if m.isfile() and m.name.endswith('/m2/ABCN.dev.gold.bea19.m2')]
    assert len(m)==1
    full=a.extractfile(m[0]).read().decode('utf-8')
blocks=[b for b in full.strip().split('\n\n') if b.startswith('S ')]
sel=sorted(sorted(range(len(blocks)),key=lambda i:hashlib.sha256(('wolfie-cp99-bea-dev-v1:'+str(i)).encode()).digest())[:512])
gold=('\n\n'.join(blocks[i] for i in sel)+'\n\n').encode()
assert hashlib.sha256(gold).hexdigest()=='053982646c6596cd4d3dbe631216a295a6bb5222e03c3dc980e8838b8c7277e4'
detok=TreebankWordDetokenizer()
raw=[detok.detokenize(blocks[i].splitlines()[0][2:].split()) for i in sel]
assert len(inspect('BEA-dev-sample',raw,source_indices=sel))==3
print('CP99_TOKEN_DOMAIN_COMPLETE no substitution; input OOV remains explicitly rejected')
