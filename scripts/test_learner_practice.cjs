const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
global.window=global;vm.runInThisContext(fs.readFileSync(process.argv[2],'utf8'));
const L=global.WOLFIE_LEARNER;
function equal(a,b){if(typeof a==='number'&&typeof b==='number'){assert(Math.abs(a-b)<1e-12);return;}if(a&&b&&typeof a==='object'&&typeof b==='object'){assert.deepStrictEqual(Object.keys(a).sort(),Object.keys(b).sort());for(const k of Object.keys(a))equal(a[k],b[k]);return;}assert.strictEqual(a,b);}
let n=0;for(const s of JSON.parse(fs.readFileSync(process.argv[3],'utf8'))){const store={};for(let i=0;i<s.events.length;i++){L.apply(store,s.events[i]);const v=store[L.FIELD],expected=s.expected[i];equal(v.state,expected.state);equal(L.plan(v.state,s.events[i][3]),expected.plan);for(const [k,x] of Object.entries(v.state.items))equal(L.mastery(x,s.events[i][3]),expected.mastery[k]);L.validate(JSON.parse(JSON.stringify(v)));n++;}}
const store={},e=['e1','grammar','test',1,true,false,L.SCOPE];const rollback=L.apply(store,e);const before=JSON.stringify(store);L.apply(store,e);assert.strictEqual(JSON.stringify(store),before);assert.throws(()=>L.apply(store,['e1','grammar','test',1,false,false,L.SCOPE]));assert.strictEqual(JSON.stringify(store),before);
assert.throws(()=>L.apply(store,['e2','grammar','test',0,true,false,L.SCOPE]));assert.strictEqual(JSON.stringify(store),before);
const corrupted=JSON.parse(JSON.stringify(store[L.FIELD]));corrupted.state.level='B2';assert.throws(()=>L.validate(corrupted));rollback();assert(!store[L.FIELD]);
assert.throws(()=>L.fromRule(store,'not-a-voice-id','x',true));assert.throws(()=>L.fromLesson(store,'unknown','x','grammar',1,true,false));
const r=L.fromLesson(store,'foundation-v1-001','g','grammar',1,true,false,86400000);assert.strictEqual(L.summary(store,1).attempts,1);r();assert(!store[L.FIELD]);
console.log(JSON.stringify({referenceTransitions:n,assertions:'duplicate/conflict, rollback, corruption, clock regression, invalid identity',status:'PASS'}));
