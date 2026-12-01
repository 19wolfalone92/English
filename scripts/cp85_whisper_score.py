import sys,json,pathlib,collections
p=pathlib.Path(sys.argv[1]);m=json.loads((p/'fixture-manifest.json').read_text());r=json.loads((p/'results.json').read_text())
assert len(m)==len(r)==28
byid={x['id']:x for x in m};groups=collections.defaultdict(list)
for row in r:
    source=byid[row['id']];assert row['reference']==source['reference'];groups[row['kind']].append(row)
    if row['kind']=='human-clean':groups['clean-'+source['gender']].append(row)
result={}
for key,rows in groups.items():
    words=sum(x['words'] for x in rows);errors=sum(x['errors'] for x in rows)
    result[key]=dict(samples=len(rows),words=words,errors=errors,wer=errors/words,mean_elapsed_ms=sum(x['elapsedMs'] for x in rows)/len(rows))
summary=dict(scope='LibriSpeech test-clean, 12 speakers 6 F/6 M by dataset metadata; derived noise/quiet/pause/speed are transformed real recordings; not accent or beginner evaluation; x86_64 Android emulator not S23',source='https://www.openslr.org/12/',license='CC BY 4.0',groups=result)
(p/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
