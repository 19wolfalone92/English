"""CP103 independent construction proofs. Research only; no thresholds and no
references used by proposal/acceptance. Local rules derived from published grammar,
not a semantic equivalence oracle. Reject ambiguous / technical contexts."""
import re, json, sys, time, subprocess, shutil, collections
from pathlib import Path
import coverage as cv
import cp101_common as c
import lt_corroboration as lt
SOURCES={
 'object-case':'https://dictionary.cambridge.org/grammar/british-grammar/subject-and-object-pronouns',
 'particle-object':'https://learnenglish.britishcouncil.org/free-resources/grammar/c1/word-order-phrasal-verbs',
 'enough-postmodifier':'https://dictionary.cambridge.org/grammar/british-grammar/enough',
 'so-such':'https://dictionary.cambridge.org/grammar/british-grammar/such-or-so',
}
PR={'I':'me','he':'him','she':'her','we':'us','they':'them'}
SUB=r'(?:I|You|He|She|We|They|It|[A-Z][a-z]+|(?:The|My|Our|Their|Your|His|Her|A) [a-z]+)'
# Conservative lexical categories, not a general POS tagger.
ADJ=r'(?:warm|cold|hot|old|young|light|heavy|strong|weak|quiet|loud|fast|slow|big|small|tall|short|rich|poor|ready|safe|clear|careful|polite|difficult|easy|expensive|cheap|good|bad|patient|kind|friendly|useful|unusual|happy|sad|tired|bright|dark|comfortable|clean|busy|large|deep|wide|narrow|soft|hard|thin|thick)'
ADV=r'(?:clearly|carefully|politely|quietly|slowly|quickly|loudly|softly|patiently|fluently|well|badly|fast|hard|early|late)'
COP=r'(?:is|am|are|was|were|seems|seemed|looks|looked|feels|felt|became)'
PHRASAL={'turn':('off','on'),'turned':('off','on'),'pick':('up',),'picked':('up',),'put':('away','on','down'),'throw':('away',),'threw':('away',),'switch':('on','off'),'switched':('on','off'),'hand':('in','back'),'handed':('in','back'),'give':('back','away'),'gave':('back','away'),'take':('off','out','back'),'took':('off','out','back'),'send':('back',),'sent':('back',),'bring':('back',),'brought':('back',),'write':('down',),'wrote':('down',)}
TECH=re.compile(r'\d|[<>=≥≤≠]|["“”]|(?:\b(?:relay|voltage|current|threshold|setpoint|breaker|interlock|trip|energize|deenergize|before|until|unless|if|when|only|except|otherwise)\b)',re.I)
def proofs(s):
 if not re.fullmatch(r"[A-Za-z][A-Za-z ',\-]*[.!?]",s) or TECH.search(s):return []
 out=[]
 def add(z,rule):
  if z!=s and cv.safe(s,z):out.append(dict(text=z,rule=rule,source=SOURCES[rule]))
 # Terminal object after an unambiguous preposition; never rewrite a subject of a clause.
 m=re.search(r'\b(with|to|for|from|about|beside|behind|by|at|of) (I|he|she|we|they)([.!?])$',s)
 if m:add(s[:m.start(2)]+PR[m[2]]+s[m.end(2):],'object-case')
 # Simple explicit subject, known transitive finite verb, bounded complement.
 m=re.fullmatch(SUB+r' (?:invited|saw|called|helped|met|thanked|asked|visited|photographed|followed|found|heard|recognized|recognised|watched|greeted) (I|he|she|we|they)(?: (?:to|at|in|outside|yesterday|today|there|again|after|near)\b[^.!?]*)?[.!?]',s)
 if m:add(s[:m.start(1)]+PR[m[1]]+s[m.end(1):],'object-case')
 m=re.fullmatch(SUB+r' (?:gave|sent|showed|offered|brought|lent|taught) (I|he|she|we|they) (?:a|an|the|my|his|her|our|their) [A-Za-z][A-Za-z ]*[.!?]',s)
 if m:add(s[:m.start(1)]+PR[m[1]]+s[m.end(1):],'object-case')
 # Known separable phrasal verb, personal object pronoun, same words except adjacent permutation.
 m=re.fullmatch(r'(?:'+SUB+r' |Please )?([A-Za-z]+) ([a-z]+) (me|you|him|her|it|us|them)(?: (?:yesterday|today|again|now|later))?[.!?]',s)
 if m and m[1].lower() in PHRASAL and m[2] in PHRASAL[m[1].lower()]:
  add(s[:m.start(2)]+m[3]+' '+m[2]+s[m.end(3):],'particle-object')
 # Postmodify adjectives / manner adverbs, NOT attributive enough + adjective + noun.
 m=re.fullmatch(SUB+r' '+COP+r' enough ('+ADJ+r')(?: (?:to|for) [A-Za-z][A-Za-z ]*)?[.!?]',s)
 if not m:m=re.fullmatch(SUB+r' (?:spoke|speaks|answered|answers|moved|moves|walked|walks|worked|works|read|reads|wrote|writes|ran|runs|talked|talks) enough ('+ADV+r')(?: (?:to|for) [A-Za-z][A-Za-z ]*)?[.!?]',s)
 if m:
  start=m.start(1)-7;assert s[start:m.start(1)]=='enough '
  add(s[:start]+m[1]+' enough'+s[m.end(1):],'enough-postmodifier')
 # so + adjective / such + noun phrase, narrow unambiguous copular constructions.
 m=re.fullmatch(SUB+r' '+COP+r' (so) (?:a|an) '+ADJ+r' [a-z]+(?: [a-z]+)*[.!?]',s)
 if m:add(s[:m.start(1)]+'such'+s[m.end(1):],'so-such')
 m=re.fullmatch(SUB+r' '+COP+r' (such) '+ADJ+r'(?: outside| today| yesterday| now)?[.!?]',s)
 if m:add(s[:m.start(1)]+'so'+s[m.end(1):],'so-such')
 return list({(x['text'],x['rule']):x for x in out}.values())

FRESH=[
 ('prepositional_object_case','The guide spoke with she.',['The guide spoke with her.']),
 ('prepositional_object_case','This note is for he.',['This note is for him.']),
 ('prepositional_object_case','The coach thanked they after practice.',['The coach thanked them after practice.']),
 ('prepositional_object_case','My sister sent we a message.',['My sister sent us a message.']),
 ('prepositional_object_case','I know she is busy.',['I know she is busy.']),
 ('prepositional_object_case','They spoke to him.',['They spoke to him.']),
 ('prepositional_object_case','She asked him to wait.',['She asked him to wait.']),
 ('prepositional_object_case','The teacher heard he was ill.',['The teacher heard he was ill.']),
 ('particle_new_lexemes','Please switch on it.',['Please switch it on.']),
 ('particle_new_lexemes','She handed in them.',['She handed them in.']),
 ('particle_new_lexemes','They gave back it.',['They gave it back.']),
 ('particle_new_lexemes','He took off it.',['He took it off.']),
 ('particle_new_lexemes','She looked at him.',['She looked at him.']),
 ('particle_new_lexemes','He ran into her.',['He ran into her.']),
 ('particle_new_lexemes','He took his coat off.',['He took his coat off.']),
 ('particle_new_lexemes','I will turn it off tomorrow.',['I will turn it off tomorrow.']),
 ('enough_purpose_manner','The hall is enough quiet for the meeting.',['The hall is quiet enough for the meeting.']),
 ('enough_purpose_manner','He was enough strong to lift the box.',['He was strong enough to lift the box.']),
 ('enough_purpose_manner','She answered enough politely.',['She answered politely enough.']),
 ('enough_purpose_manner','They moved enough slowly.',['They moved slowly enough.']),
 ('enough_purpose_manner','We bought enough big envelopes.',['We bought enough big envelopes.']),
 ('enough_purpose_manner','There is enough time.',['There is enough time.']),
 ('enough_purpose_manner','We have enough old books.',['We have enough old books.']),
 ('enough_purpose_manner','The room is warm enough.',['The room is warm enough.']),
 ('intensifier_copular_scope','It was so an unusual event.',['It was such an unusual event.']),
 ('intensifier_copular_scope','He is so a patient person.',['He is such a patient person.']),
 ('intensifier_copular_scope','The test was such difficult.',['The test was so difficult.']),
 ('intensifier_copular_scope','The soup is such hot.',['The soup is so hot.']),
 ('intensifier_copular_scope','So a new plan began.',['So a new plan began.']),
 ('intensifier_copular_scope','It was so difficult a task.',['It was so difficult a task.']),
 ('intensifier_copular_scope','We met such friendly people.',['We met such friendly people.']),
 ('intensifier_copular_scope','She is so patient.',['She is so patient.']),
]
def compare(rs):
 for r in rs:
  s=r['source'];ps=proofs(s);r['syntax_proposals']=ps
  pool=set(r['pool']);unique={x['text']:x for x in ps}
  def pick(allow_independent):
   old=r['pool_checked']
   p={z:x for z,x in unique.items() if z in pool or allow_independent}
   if len(p)!=1:return old,'baseline-or-no-unique-proof'
   z,x=next(iter(p.items()))
   if old!=s and old!=z:return s,'conflicting-independent-proofs'
   assert cv.safe(s,z)
   # Explicit local grammar derivation, not a general bypass of event/semantic screen.
   return z,x['rule']
  r['syntax_corroborated'],r['syntax_corroborated_reason']=pick(False)
  r['syntax_independent'],r['syntax_independent_reason']=pick(True)
  r['expanded_pool']=list(dict.fromkeys(r['pool']+[x['text'] for x in ps]))
 out={f:cv.metric(rs,f) for f in ('t5','cp102','beam_checked','pool_checked','syntax_corroborated','syntax_independent')}
 return dict(n=len(rs),metrics=out,oracle=cv.oracle(rs,'expanded_pool'),families={f:{'n':len(x),'metrics':{k:cv.metric(x,k) for k in ('cp102','syntax_independent')}} for f in sorted({r['family'] for r in rs}) if (x:=[r for r in rs if r['family']==f])})
def run():
 jar=Path(sys.argv[1]).resolve();port=8095;proc=subprocess.Popen(['java','-Xmx2g','-cp',str(jar),'org.languagetool.server.HTTPServer','--port',str(port)],cwd=jar.parent,stdout=subprocess.DEVNULL,stderr=sys.stderr)
 try:
  for _ in range(60):
   if proc.poll() is not None:raise RuntimeError('LanguageTool stopped')
   try:lt.request(port,'languages');break
   except Exception:time.sleep(1)
  else:raise RuntimeError('LanguageTool unavailable')
  old=[]
  for name in ('calibration','development','cp102_fresh','cp103_fresh'):
   old.extend(json.loads(Path(f'research/cp103/evidence/{name}.json').read_text())['rows'])
  assert len(old)==118
  fresh=[dict(id=f'cp103b-{i:03d}',family=f,source=s,references=refs,split='cp103b-frozen-development',document_id=f'cp103b-doc-{i:03d}') for i,(f,s,refs) in enumerate(FRESH)]
  assert not ({cv.norm(x['source']) for x in old}&{cv.norm(x['source']) for x in fresh})
  assert not ({x['family'] for x in old}&{x['family'] for x in fresh})
  print('CP103B_FROZEN '+json.dumps(dict(cases=fresh,sources=SOURCES,scope='targeted construction transfer; related broad grammar categories; no independent human review or calibration',policy='exact local rule proof and unchanged anchors; no threshold fitting',final_test=[]),ensure_ascii=False),flush=True)
  from huggingface_hub import hf_hub_download
  base=Path('cp103-base');base.mkdir(exist_ok=True)
  for name,expected in c.T5_SHA.items():
   p=Path(hf_hub_download(c.T5_ID,name,revision=c.T5_REV));assert c.sha(p)==expected;shutil.copyfile(p,base/name)
  model=c.OrtT5(base);cv.evaluate(fresh,model,port,'cp103b')
  result={}
  for label,rs in [('cp102_disclosed88',old[:88]),('cp103_disclosed30',old[88:]),('fresh32',fresh)]:
   result[label]=compare(rs)
   for r in rs:print('CP103B_ROW '+json.dumps({k:r[k] for k in ('id','family','split','document_id','source','references','t5','cp102','beam_checked','pool_checked','pool','syntax_proposals','syntax_corroborated','syntax_corroborated_reason','syntax_independent','syntax_independent_reason')},ensure_ascii=False,sort_keys=True),flush=True)
  neg=[dict(source=s,proposal=t,anchor_blocked=not cv.safe(s,t),syntax_proposals=proofs(s)) for s,t in cv.du.SAFETY+cv.EXTRA]
  assert all(x['anchor_blocked'] and not x['syntax_proposals'] for x in neg)
  # Explicit nonseparable / clause / attributive contexts must not be transformed.
  controls=['She looked at him.','He ran into her.','The teacher heard he was ill.','We bought enough big envelopes.','So a new plan began.','I know she is busy.','She is so patient.','If F11 is open, K11 must not close.']
  assert all(not proofs(s) for s in controls)
  result['safety']={'anchor_mutations':len(neg),'syntax_technical_abstentions':len(neg),'ambiguity_controls':len(controls)}
  for r in fresh:print('CP103B_FRESH_RAW '+json.dumps(r,ensure_ascii=False,sort_keys=True),flush=True)
  for r in neg:print('CP103B_SAFETY '+json.dumps(r,ensure_ascii=False,sort_keys=True),flush=True)
  print('CP103B_SUMMARY '+json.dumps(result,sort_keys=True),flush=True)
 finally:proc.terminate();proc.wait(timeout=20)
if __name__=='__main__':run()
