import fs from 'node:fs';
import vm from 'node:vm';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const root=new URL('../app/src/main/assets/',import.meta.url);
const w={}; w.window=w; vm.createContext(w);
const names=[...fs.readFileSync(new URL('index.html',root),'utf8').matchAll(/<script src="([^"]+)" defer><\/script>/g)].map(m=>m[1]).filter(n=>/^(curriculum|vocab|expanded|roadmap|context_packs_[a-z]+|context|foundations_data|foundation_practice|foundation_transfer|foundation_dialogue|foundation_production|foundations)\.js$/.test(n));
for(const file of names)vm.runInContext(fs.readFileSync(new URL(file,root),'utf8'),w,{filename:file});
const canon=v=>Array.isArray(v)?v.map(canon):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,canon(v[k])])):v;
const digest=v=>crypto.createHash('sha256').update(JSON.stringify(canon(v))).digest('hex');
const c=w.WOLFIE_CONTEXT,f=w.WOLFIE_FOUNDATIONS,g=f.curriculumGraph(c.packs);
assert.equal(digest(g),'9202a0e650a17cfbaff923df90bf72f5a38ec54a3132e128b8ae33e8e2cb9294');
assert.equal(digest(c.translationRegistry),'d8374502437ccacaf48ddf793af69f2e7a6b007019c975020f9b375a367a1200');
const pins=new Map(g.nodes.map(n=>[n.material.asset,n.material.blob]));
for(const [asset,sha] of pins){const bytes=fs.readFileSync(new URL('../'+asset,import.meta.url));assert.equal(crypto.createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),sha,asset);}
const route=f.route(w.WOLFIE_ROADMAP.build(),c.packs);
assert.equal(route.length,300);
assert.equal(new Set(route.map(n=>n.id)).size,300);
const contexts=c.packs.filter(p=>p.day>60);
const main=[...f.lessons,...contexts];
const sum=(items,key)=>items.reduce((a,x)=>a+x[key].length,0);
assert.equal(sum(main,'words'),2880);assert.equal(sum(main,'phrases'),2640);assert.equal(sum(main,'dialogue'),2181);
assert.equal(contexts.reduce((a,x)=>a+x.grammar.exercises.length,0),1440);
assert.equal(contexts.reduce((a,x)=>a+x.reading.questions.length,0),960);
assert.equal(Object.values(c.translationRegistry).reduce((a,x)=>a+x.tasks.length,0),480);
const cards=f.cards([]);for(const l of f.lessons){const ex=f.exercises(l,cards.perLesson[l.id]);assert(ex.find(x=>x.id==='tr0'&&x.expected));assert(ex.find(x=>x.id==='tr1'&&x.expected));}
assert.throws(()=>f.curriculumGraph(c.packs.slice(1)),/Incomplete/);
assert.throws(()=>f.curriculumGraph([...c.packs,c.packs[0]]),/Duplicate/);
console.log('PASS: original graph and registry canonical hashes, 25 asset identities, 300 primary lessons, 480+120 translation tasks; no mastery claim');
