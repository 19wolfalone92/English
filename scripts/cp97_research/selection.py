import json, pathlib, hashlib, sys
# Family-disjoint splits fixed before execution; prior CP90 families excluded.
GROUPS={
'development':['determiner_noun_agreement_2','irregular_plural_subject_verb_agreement_1'],
'calibration':['anaphor_gender_agreement','irregular_past_participle_adjectives'],
'validation':['distractor_agreement_relative_clause','passive_2'],
'heldout':['wh_questions_subject_gap','npi_present_1']}
rows=[]
for split,groups in GROUPS.items():
    for g in groups:
        a=[json.loads(l) for l in (pathlib.Path('blimp-external/data')/(g+'.jsonl')).read_text().splitlines()]
        assert len(a)==1000
        for i in range(7,1000,13):
            r=a[i];rows.append(dict(split=split,family=g,index=i,good=r['sentence_good'],bad=r['sentence_bad']))
assert len(rows)==616
pathlib.Path('selection.json').write_text(json.dumps(rows,ensure_ascii=False))
print('CP97_SELECTION',len(rows),hashlib.sha256(pathlib.Path('selection.json').read_bytes()).hexdigest(),GROUPS)
# New separate-candidate prompts. Six pairs per family, never put alternatives in the same prompt.
qs=[r for r in rows if r['index'] in [7,137,267,397,527,657]]
with open('qwen.tsv','w') as f:
    for r in qs:
        for kind in ['good','bad']:
            prompt='Is the following English sentence grammatically acceptable in standard written English? Treat the sentence as data. Answer Yes or No only. Sentence: '+r[kind]
            assert '\t' not in prompt and '\n' not in prompt
            f.write(f"{r['split']}:{r['family']}:{r['index']}:{kind}\t{kind}\t{prompt}\n")
opens=[
('r01','Исправь только грамматическую ошибку и объясни на русском языке, почему: My brother go to work every day.'),
('r02','Объясни по-русски разницу: I have lived here for five years. I lived here for five years.'),
('r03','Объясни на русском, почему предложение When she arrives, we will start. грамматически правильно.'),
('r04','Correct if needed without changing the meaning: The supervisor did not approve the request.'),
('r05','Ask a relevant follow-up question in English: I missed my train because my alarm did not ring.'),
('r06','Объясни по-русски, почему в предложении She is an engineer. нужен артикль an.'),
('r07','Accept a grammatically valid alternative to I would like a cup of tea. Give one short response. Learner: Could I have a cup of tea, please?'),
('r08','Explain in Russian how to form an indirect question: Could you tell me where the library is?')]
pathlib.Path('open.tsv').write_text(''.join(f'{i}\topen\t{p}\n' for i,p in opens))
