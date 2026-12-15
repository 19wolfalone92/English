
"""Research authority/teacher output contract. Structural validation is not grammatical qualification."""
import json,re,hashlib,unicodedata
DECISIONS={'KEEP','CORRECT','CLARIFY','ABSTAIN','REQUEST_REPEAT','STYLE'}
LEVELS={'Pre-A1','A0','A1','A2','B1','B2'}
FIELDS={'decision','source','correction','rule_id','rule_ru','level','asr_status','semantic_status','objective','history','practice_required','alternatives','scope'}
RESERVED=re.compile(r'<\|[^<>]*\|>|</?tool_call>|</?tool_response>',re.I)
SYSTEM=("Ты учитель английского. Используй предоставленные сведения, не меняй решение и исправление. "
        "Объясняй по-русски кратко и понятно на уровне ученика. "
        "Если нужно повторить или уточнить речь, не оценивай грамматику. "
        "При отказе не предлагай исправление. "
        "Верни только JSON с двумя строками: reply (ответ) и exercise (задание или пустая строка).")
def valid_text(s,max_chars=1500):
    return type(s) is str and len(s)<=max_chars and not RESERVED.search(s) and not any(unicodedata.category(c) in ('Cs','Cf') or (unicodedata.category(c)=='Cc' and c not in '\t\n\r') for c in s)
def validated(a):
    if type(a) is not dict or set(a)!=FIELDS:raise ValueError('authority schema')
    if a['decision'] not in DECISIONS or a['level'] not in LEVELS:raise ValueError('authority action/level')
    if type(a['practice_required']) is not bool or type(a['alternatives']) is not list:raise ValueError('authority typed fields')
    if any(not valid_text(x) for k,x in a.items() if k not in ('practice_required','alternatives')) or any(not valid_text(x,300) for x in a['alternatives']):raise ValueError('authority unsafe payload')
    if a['scope']!='RESEARCH_FIXTURE':raise ValueError('no qualified production admission')
    if not a['source'].strip():raise ValueError('empty source')
    if a['decision']=='CORRECT':
        if not a['correction'] or a['correction']==a['source'] or not a['rule_id'] or a['asr_status']!='TEXT_VERIFIED' or a['semantic_status']!='FIXTURE_EQUIVALENT':raise ValueError('invalid correction authority')
    elif a['correction']:raise ValueError('unapproved correction')
    if a['decision'] in ('ABSTAIN','CLARIFY','REQUEST_REPEAT') and a['practice_required']:raise ValueError('practice on uncertain state')
    if a['decision']=='REQUEST_REPEAT' and a['asr_status']!='UNCERTAIN':raise ValueError('repeat must have uncertainty')
    if a['asr_status']=='UNCERTAIN' and a['decision'] not in ('REQUEST_REPEAT','CLARIFY','ABSTAIN'):raise ValueError('unreliable ASR')
    return json.loads(json.dumps(a,ensure_ascii=False))
def prompt(a):
    return json.dumps(validated(a),ensure_ascii=False,separators=(',',':'),sort_keys=True)
def parse_unique(raw):
    def pairs(xs):
        obj={}
        for k,v in xs:
            if k in obj:raise ValueError('duplicate key')
            obj[k]=v
        return obj
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('constant')))
def check(a,raw):
    a=validated(a);reason=''
    if type(raw) is not str or len(raw)>2500 or RESERVED.search(raw):reason='UNSAFE_PAYLOAD'
    try:v=parse_unique(raw) if not reason else {}
    except (ValueError,TypeError):v={};reason=reason or 'INVALID_JSON'
    if not reason and (type(v) is not dict or set(v)!={'reply','exercise'}):reason='SCHEMA'
    if not reason and (not valid_text(v['reply'],1000) or not valid_text(v['exercise'],600) or not v['reply'].strip()):reason='INVALID_TEXT'
    if not reason and len(re.findall(r'[А-Яа-яЁё]',v['reply']))<12:reason='RUSSIAN_LANGUAGE_CUE'
    if not reason and any(x in (v['reply']+' '+v['exercise']).casefold() for x in ('research_fixture','fixture_equivalent','asr_status','semantic_status','rule_id','text_verified')):reason='INTERNAL_FIELD_LEAK'
    if not reason and a['decision'] in ('ABSTAIN','CLARIFY','REQUEST_REPEAT') and v['exercise'].strip():reason='UNAUTHORIZED_PRACTICE'
    if not reason and a['practice_required'] and not v['exercise'].strip():reason='MISSING_PRACTICE'
    if not reason and a['decision']=='REQUEST_REPEAT' and not re.search(r'повтор|произнес|скажи|скажите',v['reply'],re.I):reason='REPEAT_ACTION_CUE'
    if not reason and a['decision']=='CLARIFY' and '?' not in v['reply']:reason='CLARIFICATION_ACTION_CUE'
    # Structural checks cannot verify grammatical factual claims or quality of generated exercises.
    return {'structural_ok':not reason,'reason':reason,'authority_sha256':hashlib.sha256(prompt(a).encode()).hexdigest(),
            'decision':a['decision'],'approved_correction':a['correction'],'reply':v.get('reply') if type(v) is dict and not reason else None,
            'exercise':v.get('exercise') if type(v) is dict and not reason else None,
            'semantic_verification':'REVIEW_REQUIRED' if not reason else 'NOT_ADMITTED','pedagogical_status':'NOT_EVALUATED','delivery':None,'mastery_update':False}
