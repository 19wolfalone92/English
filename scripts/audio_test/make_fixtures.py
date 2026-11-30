import sys, pathlib, zipfile, json, hashlib
src=pathlib.Path(sys.argv[1]); dest=pathlib.Path(sys.argv[2]); dest.mkdir(parents=True,exist_ok=True)
assert hashlib.sha256(src.read_bytes()).hexdigest()=='2853678b2850eaa94f132a1c7779af205050def31f0e4aaf08a417047b27d312'
with zipfile.ZipFile(src) as z:
    files={n:z.read(n) for n in z.namelist()}
m=json.loads(files['manifest.json']); tracks=m['tracks']; first=tracks[0]['file']
(dest/'tracks.tsv').write_text(m['module']+'\n'+''.join(f"{t['file']}\t{t['sha256']}\t{t['bytes']}\n" for t in tracks))
for name in ['bad_hash','bad_size','duplicate','extra','manifest_changed','missing','traversal']:
    rows=list(files.items())
    if name=='bad_hash': rows=[(k,bytes([v[0]^1])+v[1:] if k==first else v) for k,v in rows]
    if name=='bad_size': rows=[(k,v+b'x' if k==first else v) for k,v in rows]
    if name=='duplicate': rows.append((first,files[first]))
    if name=='extra': rows.append(('extra.mp3',b'extra'))
    if name=='manifest_changed': rows=[(k,v+b' ' if k=='manifest.json' else v) for k,v in rows]
    if name=='missing': rows=[(k,v) for k,v in rows if k!=first]
    if name=='traversal': rows.append(('../escape.mp3',b'escape'))
    with zipfile.ZipFile(dest/(name+'.zip'),'w',compression=zipfile.ZIP_STORED) as z:
        for k,v in rows:z.writestr(k,v)
