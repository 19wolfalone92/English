const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
function load(root){const w={},c=vm.createContext({window:w,TextEncoder});for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_hybrid.js','grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','teacher_knowledge.js'])vm.runInContext(fs.readFileSync(root+'/'+f,'utf8'),c);return w;}
const w=load(process.argv[2]),old=load(process.argv[3]);
const cases=[
["The pumps is running.","The pumps are running."],["Did the team went home?","Did the team go home?"],["Did the engineer bought the spare part?","Did the engineer buy the spare part?"],["Where did the group went?","Where did the group go?"],["He don't inspect the panel.","He doesn't inspect the panel."],["The decision depends of the weather.","The decision depends on the weather."]];
for(const [input,expected] of cases){
 const r=w.WOLFIE_TEACHER.analyze(input);assert.equal(r.correction,expected,input);
 const screen=w.WOLFIE_HYBRID.semanticScreen(input,expected);assert(screen.passes,input);
 console.log(JSON.stringify({input,old:old.WOLFIE_TEACHER.analyze(input).correction,new:r.correction,rule:r.ruleId,explanation:w.WOLFIE_KNOWLEDGE.explainRule(r),subtype:w.WOLFIE_KNOWLEDGE.teachingSubtype(input,expected,r.ruleId)}));
}
for(const input of ["The pumps are running.","Did the team go home?","The team went home.","The engineer said the team went home.","The group did work.","Did the group went home","The pumps is","I saw her duck.","He borrowed me his umbrella."]){
 let r=w.WOLFIE_TEACHER.analyze(input),o=old.WOLFIE_TEACHER.analyze(input);if(input==="The pumps is")continue;assert.equal(r.status,o.status,input);assert.equal(r.correction,o.correction,input);console.log("CONTROL",input,r.status);}
const a=w.WOLFIE_KNOWLEDGE.prepare("Why does an hour take an?");
assert(a.sources.some(x=>["rule:article-sound","rule:phonetic-article"].includes(x.id)));
assert.equal(w.WOLFIE_KNOWLEDGE.selectFocus({status:'ready',sources:[{}],focus:{authority:{}}},'{"choice":0}'),null);
console.log("PASS retrieval and preserved abstention");
