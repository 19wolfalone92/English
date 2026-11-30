#!/usr/bin/env python3
"""Prepare immutable transcript jobs, not audio. Existing metadata is not proof of available audio bytes."""
import argparse,hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ASSETS=ROOT/'app/src/main/assets'
def load_js(path,prefix,suffix):
 s=path.read_text();assert s.startswith(prefix) and s.endswith(suffix),path;return json.loads(s[len(prefix):-len(suffix)])
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--month02-zip',type=Path,required=True);p.add_argument('--through-day',type=int,default=150);p.add_argument('--output',type=Path,required=True);a=p.parse_args();packs=[]
 for f in sorted(ASSETS.glob('context_packs_*.js')):packs+=load_js(f,'window.WOLFIE_CONTEXT_PACKS=(window.WOLFIE_CONTEXT_PACKS||[]).concat(',');\n')
 by={x['day']:x for x in packs};assert 1<=a.through_day<=300;assert len(by)==len(packs);assert all(d in by for d in range(1,a.through_day+1))
 old=load_js(ASSETS/'neural_dialogue/index.js','window.WOLFIE_NEURAL_DIALOGUES=',';\n')
 with zipfile.ZipFile(a.month02_zip) as z:
  assert z.testzip() is None;actual=json.loads(z.read('manifest.json'))['tracks'];assert len(actual)==30
  for t in actual:assert hashlib.sha256(z.read(t['file'])).hexdigest()==t['sha256']
 prior={t['id']:t for t in old+actual};jobs=[];matching=[];changed=[];voice=[['af_heart','en-us'],['bm_george','en-gb'],['am_michael','en-us']]
 for day in range(1,a.through_day+1):
  pack=by[day];dialogue=pack['dialogue'];text_sha=digest('\n'.join(r[1] for r in dialogue));known=prior.get(pack['id'])
  if known and known['text_sha256']==text_sha:matching.append({'day':day,'id':pack['id'],'text_sha256':text_sha,'sha256':known['sha256'],'evidence':'ZIP_BYTES_VERIFIED' if 31<=day<=60 else 'METADATA_ONLY_IN_THIS_QUEUE'});continue
  if known:changed.append(day)
  roles=list(dict.fromkeys(r[0] for r in dialogue));assert 2<=len(roles)<=3
  jobs.append({'day':day,'id':pack['id'],'level':pack['level'],'text_sha256':text_sha,'dialogue':dialogue,'voices':dict(zip(roles,voice)),'speed':.98,'module':f'wolfie-neural-month{(day-1)//30+1:02}-supplement','state':'PENDING_NO_AUDIO'})
 result={'schema':1,'through_day':a.through_day,'engine':'kokoro-int8','scope':'transcript input only, no generated audio','matching_prior':matching,'changed_text_days':changed,'jobs':jobs}
 a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'jobs':len(jobs),'matching_prior':len(matching),'verified_zip_tracks':len(actual),'changed_text_days':changed,'days_pending':[j['day'] for j in jobs]}))
if __name__=='__main__':main()
