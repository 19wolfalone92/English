#!/usr/bin/env python3
"""Fetch only explicitly pinned public model build inputs; no credentials or learner data."""
import hashlib,json,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[1];out=R/'research-models/main-neural';out.mkdir(parents=True,exist_ok=True)
for row in json.loads((R/'research/main_neural_112_pins.json').read_text())['files']:
 p=out/row['name']
 if not p.exists():
  stage=p.with_suffix(p.suffix+'.part');urllib.request.urlretrieve(row['url'],stage)
  assert stage.stat().st_size==row['bytes'] and hashlib.sha256(stage.read_bytes()).hexdigest()==row['sha256'],'Downloaded pin mismatch'
  stage.replace(p)
 assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],'Local model pin mismatch'
print('PASS four pinned public Piper model/config files')
