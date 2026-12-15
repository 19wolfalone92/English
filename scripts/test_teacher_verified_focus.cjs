
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const root=process.argv[2];const w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_hybrid.js','grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','teacher_knowledge.js'])vm.runInContext(fs.readFileSync(root+'/'+f,'utf8'),c);
const examples=["She don't drive to work.","He don't check the meter.","Did they bought the tickets?","We need a umbrella.","I has a dog."];
const rows=[],k=w.WOLFIE_KNOWLEDGE;
for(const [i,s] of examples.entries()){
 const r=w.WOLFIE_TEACHER.analyze(s);
 assert.equal(r.status,'supported-pattern');
 const context={topic:r.title,level:r.level,verifiedRule:r.ruleId,verifiedSentence:s};
 const q=s+'\n'+r.title;
 const x=k.prepare(q,context);
 assert.ok(x.focus,s);
 const source=x.sources[0];
 rows.push({id:'c'+i+'-correction',original:s,expected:r.correction,rule:r,session:x});
 const retry={prior:{transcript:s,proposal:r.correction,source:source.id,example:source.examples[0]},current:r.correction,topic:source.title};
 const y=k.prepare(source.title,{retry,conversation:{previous:s,previousSource:source.id,current:r.correction}});
 assert.ok(y.focus,s);
 rows.push({id:'c'+i+'-retry',original:s,expected:r.correction,rule:r,session:y});
 for(const raw of ['{"choice":0}','{"choice":3}','{"choice":1,"choice":2}','{"id":"rule:third-negative"}','not JSON'])assert.equal(k.selectFocus(x,raw),null);
 assert.equal(k.selectFocus(x,'{"choice":1}').authority.correction,r.correction);
 assert.equal(k.selectFocus(x,'{"choice":2}').source.id,source.id);
 assert.equal(k.prepare('Why use did with a base verb?',context).focus,null);
 assert.equal(k.prepare(source.title,{retry:{...retry,current:'I never said that.'}}).focus,null);
}
console.log(JSON.stringify(rows));
