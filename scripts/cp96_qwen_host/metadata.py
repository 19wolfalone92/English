import collections,json,os,struct,sys
p=sys.argv[1]
with open(p,'rb') as f:
    def read(n):
        if not 0<=n<=100_000_000: raise ValueError('size')
        x=f.read(n)
        if len(x)!=n: raise EOFError('truncated')
        return x
    def u32(): return struct.unpack('<I',read(4))[0]
    def u64(): return struct.unpack('<Q',read(8))[0]
    def string(): return read(u64()).decode('utf-8')
    scalar={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}
    def value(t):
        if t==8:return string()
        if t==9:
            subtype,n=u32(),u64()
            if n>10_000_000 or subtype==9:raise ValueError('array')
            if subtype==8:
                for _ in range(n):string()
            else:
                read(n*struct.calcsize('<'+scalar[subtype]))
            return {'array_type':subtype,'count':n}
        fmt='<'+scalar[t]
        return struct.unpack(fmt,read(struct.calcsize(fmt)))[0]
    assert read(4)==b'GGUF'
    version,nt,nm=u32(),u64(),u64()
    assert version in (2,3) and 0<nt<10000 and 0<nm<10000
    meta={}
    for _ in range(nm):
        key=string()
        assert key not in meta
        meta[key]=value(u32())
    tensors=[]
    for _ in range(nt):
        name=string(); nd=u32(); assert 0<nd<=4
        dims=[u64() for _ in range(nd)]; kind,offset=u32(),u64()
        assert all(d>0 for d in dims)
        tensors.append(dict(name=name,dims=dims,type=kind,offset=offset))
    alignment=meta.get('general.alignment',32)
    start=(f.tell()+alignment-1)//alignment*alignment
    assert len({t['name'] for t in tensors})==nt
    assert all(t['offset']%alignment==0 and start+t['offset']<os.path.getsize(p) for t in tensors)
    selected={k:v for k,v in meta.items() if k.startswith(('general.','tokenizer.','qwen2.'))}
    print('CP96_GGUF '+json.dumps(dict(bytes=os.path.getsize(p),version=version,tensors=nt,metadata=selected,tensor_type_counts=collections.Counter(t['type'] for t in tensors),alignment=alignment),ensure_ascii=False))
