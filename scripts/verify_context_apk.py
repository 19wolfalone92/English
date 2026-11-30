#!/usr/bin/env python3
import hashlib,json,sys,zipfile
from build_context_audio import load
from pathlib import Path
assets=Path(__file__).resolve().parents[1]/'app/src/main/assets'
expected=json.loads((assets.parents[3]/'data/curriculum/inventory.json').read_text())
for name in sys.argv[1:]:
    with zipfile.ZipFile(name) as z:
        records=json.loads(z.read('assets/context_audio/manifest.json'))
        assert len(records)==expected['contexts']
        packs={p['id']:p for p in load()}
        assert set(packs)=={r['id'] for r in records}
        new_days={1,*range(11,31)}
        for r in records:
            p=packs[r['id']]
            assert r['text_sha256']==hashlib.sha256('\n'.join(x[1] for x in p['dialogue']).encode()).hexdigest()
            if p['day'] in new_days: assert 30<=r['seconds']<=90,(r['id'],r['seconds'])
        for r in records:
            b=z.read('assets/context_audio/'+r['file'])
            assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
        reading=json.loads(z.read('assets/reading_audio/manifest.json'))
        assert len(reading)==expected['contexts']+50 and len({r['id'] for r in reading})==expected['contexts']+50
        assert {r['id'] for r in reading if r['level']!='legacy'}=={r['id'] for r in records}
        assert {r['id'] for r in reading if r['level']=='legacy'}=={f'legacy-{i}' for i in range(50)}
        for r in reading:
            b=z.read('assets/reading_audio/'+r['file'])
            assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
        neural=json.loads(z.read('assets/neural_audio/manifest.json'))
        assert len(neural)==6 and len({r['id'] for r in neural})==3
        assert {r['locale'] for r in neural}=={'en-us','en-gb'}
        for r in neural:
            b=z.read('assets/neural_audio/'+r['file'])
            assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
        assert z.read('assets/neural_audio/index.js')==(assets/'neural_audio/index.js').read_bytes()
        dialogue=json.loads(z.read('assets/neural_dialogue/manifest.json'))
        pins=json.loads((assets.parents[3]/'research/month01_neural_pins.json').read_text())
        assert len(dialogue)==21 and {r['id'] for r in dialogue}==set(pins)
        for r in dialogue:
            b=z.read('assets/neural_dialogue/'+r['file'])
            assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']==pins[r['id']]
        assert z.read('assets/neural_dialogue/index.js')==(assets/'neural_dialogue/index.js').read_bytes()
        for f in sorted(p.name for p in assets.iterdir() if p.is_file() and p.suffix in {'.js','.css','.html'}):
            assert z.read('assets/'+f)==(assets/f).read_bytes(),f
        from compile_foundations_104 import load as load_foundations
        frows=json.loads(z.read('assets/foundation_audio/manifest.json'))
        fpacks={p['id']:p for p in load_foundations()}
        assert len(frows)==120 and {(r['id'],r['kind']) for r in frows}=={(k,t) for k in fpacks for t in ('dialogue','dictation')}
        for r in frows:
            p=fpacks[r['id']]; txt='\n'.join(t for _,t in p['dialogue']) if r['kind']=='dialogue' else p['dictation']
            assert r['engine']=='espeak-fallback-not-neural' and r['text_sha256']==hashlib.sha256(txt.encode()).hexdigest()
            b=z.read('assets/foundation_audio/'+r['file']);assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
        from compile_foundation_practice_105 import load as load_practice
        prows=json.loads(z.read('assets/foundation_practice_audio/manifest.json'));supp=load_practice()
        assert len(prows)==120 and {(r['id'],r['kind']) for r in prows}=={(k,t) for k in supp for t in ('listening','extra-dictation')}
        for r in prows:
            field='passage' if r['kind']=='listening' else 'dictation';txt=supp[r['id']][field]
            assert r['file']==r['id']+'-'+r['kind']+'.mp3' and r['engine']=='espeak-fallback-not-neural' and r['text_sha256']==hashlib.sha256(txt.encode()).hexdigest()
            b=z.read('assets/foundation_practice_audio/'+r['file']);assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
        main=json.loads(z.read('assets/main_neural/manifest.json'))['tracks']
        assert len(main)==300 and {r['day'] for r in main}==set(range(1,301))
        expected_main={p['id']:p for p in list(fpacks.values())+[p for p in packs.values() if p['day']>60]}
        assert set(expected_main)=={r['id'] for r in main}
        for r in main:
            text='\n'.join(t[1] for t in expected_main[r['id']]['dialogue'])
            assert r['transcript']==text and r['text_sha256']==hashlib.sha256(text.encode()).hexdigest()
            b=z.read('assets/main_neural/'+r['file'])
            assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
        assert z.read('assets/main_neural/index.js')==(assets/'main_neural/index.js').read_bytes()
        assert b'context_packs_a.js' in z.read('assets/index.html')
    print(f'PASS: {name}: {len(records)} dialogue + {len(reading)} reading + 6 neural reading alternate + 21 neural dialogue MP3s and context source assets byte-identical to checked build inputs')
