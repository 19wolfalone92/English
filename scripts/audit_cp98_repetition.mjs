import fs from 'node:fs';
import vm from 'node:vm';

const root = new URL('../app/src/main/assets/', import.meta.url);
const windowObject = {};
const context = vm.createContext({
  window: windowObject, Date, Math, TextEncoder, console,
  document: { hidden: false }, setInterval: () => 1, clearInterval: () => {},
  setTimeout: () => 1, clearTimeout: () => {},
});
const files = [
  'progress.js', 'curriculum.js', 'vocab.js', 'expanded.js', 'roadmap.js',
  'readings_a.js', 'readings_b.js', 'readings_c.js', 'readings_d.js',
  'readings_e.js', 'readings_f.js', 'readings_g.js', 'readings_h.js',
  'grammar_a.js', 'grammar_b.js', 'grammar_c.js', 'grammar_d.js',
  'grammar_quiz.js', 'missions_a.js', 'missions_b.js', 'missions_c.js',
  'missions.js', 'study_tasks_a.js', 'study_tasks_b.js', 'study.js',
  ...fs.readdirSync(root).filter(x=>/^context_(?:packs_[a-z]+|checks(?:_[a-z]+)?)\.js$/.test(x)), 'context.js', 
];
for (const file of files) {
  vm.runInContext(fs.readFileSync(new URL(file, root), 'utf8'), context, { filename: file });
}

const w = windowObject;
const units = w.WOLFIE_ROADMAP.build();
const packs = w.WOLFIE_CONTEXT.packs;
const missionRows = units.map(unit => w.WOLFIE_MISSIONS.get(unit));
const flatten = (rows, key) => rows.flatMap(row => row[key] || []);
const unique = values => new Set(values).size;
const testPairs = flatten(units, 'pairs');
const practicePairs = flatten(units, 'practicePairs');
const pairRows = [...testPairs, ...practicePairs];
const basePairs = w.WOLFIE_LESSONS.flatMap(lesson => lesson.pairs);
const cards = w.WOLFIE_CONTEXT.newCards;
const contextChecks = Object.values(w.WOLFIE_CONTEXT_CHECKS).flat();
const grammarQuizItems = Object.values(w.WOLFIE_GRAMMAR_QUIZ).flat();
const scenarioTexts = missionRows.map(row => row.scenario);
const focusAngles = missionRows.map(row => row.angle);
const missionOpenings = missionRows.map(row => row.opening);
const questionPrompts = missionRows.flatMap(row => row.questions);
const writingPrompts = missionRows.flatMap(row => row.writing);
const challengeTexts = units.map(unit => unit.challenge);
const levelDistribution = units.reduce((counts, unit) => {
  counts[unit.level] = (counts[unit.level] || 0) + 1;
  return counts;
}, {});
const uniqueVocabularyIds = unique([
  ...w.WOLFIE_WORDS.map(item => item.id),
  ...w.WOLFIE_EXTRA_WORDS.map(item => item.id),
  ...cards.filter(item => item.kind === 'w').map(item => item.id),
]);
const uniquePhraseIds = unique([
  ...basePairs.map(item => item.id),
  ...w.WOLFIE_EXTRA_PHRASES.map(item => item.id),
  ...cards.filter(item => item.kind === 'p').map(item => item.id),
]);
const contextGrammarChecks = packs.reduce((sum, pack) => sum + pack.grammar.exercises.length, 0);
const readingQuestions = w.WOLFIE_READINGS.reduce((sum, reading) => sum + reading.questions.length, 0)
  + packs.reduce((sum, pack) => sum + pack.reading.questions.length, 0);
const grammarUnits = Object.keys(w.WOLFIE_GRAMMAR_BANK).length + packs.length;
const interactiveMechanics = [...new Set([
  ...packs.flatMap(pack => pack.grammar.exercises.map(item => item[0])),
  ...contextChecks.map(item => item[0]),
])].sort();
const stageHandlers = Object.keys(w.WOLFIE_STUDY_TASKS.handlers);

const assert=(await import('node:assert/strict')).default;
assert.equal(units.length,300);assert.equal(packs.length,300);
const hist=new Map(),weekly=[];
for(const u of units){for(const x of [...u.pairs,...u.practicePairs]){if(!hist.has(x.id))hist.set(x.id,[]);hist.get(x.id).push(u.day)}}
const gaps={same_day:0,one_day:0,two_to_six:0,seven_to_29:0,at_least_30:0};let repeats=0;
for(const a of hist.values()){a.sort((x,y)=>x-y);for(let i=1;i<a.length;i++){let g=a[i]-a[i-1];gaps[g===0?'same_day':g===1?'one_day':g<7?'two_to_six':g<30?'seven_to_29':'at_least_30']++;repeats++}}
const level=Object.entries(levelDistribution).map(([level,days])=>{const u=units.filter(x=>x.level===level),ids=u.flatMap(x=>[...x.pairs,...x.practicePairs].map(y=>y.id));return {level,days,slots:ids.length,unique:new Set(ids).size}});
const seen=new Set(),firsts=[];for(const u of units){let n=0;for(const x of [...u.pairs,...u.practicePairs])if(!seen.has(x.id)){seen.add(x.id);n++}firsts.push(n)}
const covered=packs.map(p=>({day:p.day,level:p.level,goal:!!p.goal,grammar:!!p.grammar?.rule,words:p.words.length,phrases:p.phrases.length,reading_words:p.reading.paragraphs.join(' ').trim().split(/\s+/).length,reading_checks:p.reading.questions.length,dialogue_turns:p.dialogue.length,grammar_checks:p.grammar.exercises.length,speaking:p.speaking.length,writing:p.writing.length,profile:p.profile}));
assert.equal(new Set(covered.map(x=>x.day)).size,300);
const loads=['foundation_practice.js','foundation_transfer.js','foundation_dialogue.js','foundation_production.js','foundations_data.js','foundations.js'];for(const f of loads)vm.runInContext(fs.readFileSync(new URL(f,root),'utf8'),context,{filename:f});
const route=w.WOLFIE_FOUNDATIONS.route(units,packs);assert.equal(route.length,300);assert.equal(route.slice(0,60).filter(r=>r.structuralProfile==='foundation-structured-v1').length,60);
const q=arr=>{const s=arr.slice().sort((a,b)=>a-b);return {min:s[0],median:s[Math.floor(s.length/2)],max:s.at(-1)}};
console.log('CP98_COURSE_REUSE '+JSON.stringify({legacy_pairs:pairRows.length,legacy_unique:hist.size,repeated_slots:repeats,gaps,level,days_no_new_legacy_pair:firsts.filter(n=>!n).length,first_encounters:q(firsts),mission_scenarios:unique(scenarioTexts),mission_openings:unique(missionOpenings),scope:'scheduled legacy pair slots; not actual adaptive SRS exposure; first 60 supplementary, not primary route'}));
console.log('CP98_COURSE_ROUTE '+JSON.stringify({days:route.length,levels:route.reduce((a,r)=>(a[r.level]=(a[r.level]||0)+1,a),{}),foundation_structured:60,extended_primary:route.slice(60).filter(r=>r.depth==='extended').length,contextual_packs:covered.length,reading_words:q(covered.map(x=>x.reading_words)),grammar_checks:q(covered.map(x=>x.grammar_checks)),missing_core:covered.filter(x=>!x.goal||!x.grammar||!x.reading_checks||!x.dialogue_turns||!x.speaking||!x.writing).map(x=>x.day),legacy_planned_minutes:w.WOLFIE_STUDY.stages.reduce((s,x)=>s+x.minutes,0),actual_human_session_minutes:'NOT_MEASURED',scope:'structural audit only'}));
for(const r of covered)console.log('CP98_COURSE_DAY '+JSON.stringify(r));
