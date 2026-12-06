// CP109: exact whole-reference oracle on disclosed CP104 outputs. Not ERRANT.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';

export const cols = ['n','source_ref','t5_ref','dual_ref','syntax_ref','t5_changed_ref','dual_changed_ref','syntax_changed_ref','neural_pool_changed_ref','raw_pool_changed_ref','eligible_checked_changed_ref','raw_oracle_dual_missed','raw_oracle_syntax_missed','no_changed_ref_in_pool','source_error','beam_error','raw_pool_distinct_total'];
const norm = s => { if(typeof s !== 'string') throw Error('nonstring'); return s.normalize('NFC').trim().replace(/\s+/gu,' '); };
export function summarize(rows) {
  const groups = Object.fromEntries(['all','all-different','all-unchanged','mixed'].map(k=>[k,Array(cols.length).fill(0)]));
  const seen = new Set(); let mismatch = 0;
  for(const r of rows) {
    if(typeof r.id !== 'string' || seen.has(r.id) || !Array.isArray(r.references) || !r.references.length) throw Error('bad id/reference');
    seen.add(r.id);
    const s=norm(r.source),refs=new Set(r.references.map(norm)),t=norm(r.t5),d=norm(r.cp102),y=norm(r.syntax_independent);
    const proxy=refs.size===1&&refs.has(s)?'all-unchanged':!refs.has(s)?'all-different':'mixed';
    mismatch+=+(proxy!==r.clean_proxy);
    const prop=a=>a.map(x=>norm(typeof x==='string'?x:x.text));
    const nn=new Set([t,...prop(r.beam_raw)]),raw=new Set([...nn,d,y,...prop(r.lt_proposals),...prop(r.syntax_proposals),...prop(r.candidate_checks)]);
    const elig=new Set(prop(r.candidate_checks.filter(x=>x.eligible===true&&x.anchor_pass===true)));
    const cm=x=>x!==s&&refs.has(x),any=a=>[...a].some(cm);
    const v=[1,+refs.has(s),+refs.has(t),+refs.has(d),+refs.has(y),+cm(t),+cm(d),+cm(y),+any(nn),+any(raw),+any(elig),+(any(raw)&&!cm(d)),+(any(raw)&&!cm(y)),+!any(raw),+Boolean(r.error),+Boolean(r.beam_error),raw.size];
    for(const g of [groups.all,groups[proxy]])v.forEach((x,i)=>g[i]+=x);
  }
  if(mismatch)throw Error('clean proxy mismatch');
  return {n:rows.length,unique_ids:seen.size,proxy_mismatches:mismatch,cols,groups};
}
function read(root,corpus,expectedParts,expectedRows) {
  const dir=path.join(root,corpus),names=fs.readdirSync(dir).filter(x=>/^rows_\d{3}\.jsonl$/.test(x)).sort();
  assert.deepEqual(names,Array.from({length:expectedParts},(_,i)=>`rows_${String(i).padStart(3,'0')}.jsonl`));
  const rows=names.flatMap(n=>fs.readFileSync(path.join(dir,n),'utf8').trim().split('\n').filter(Boolean).map(JSON.parse));
  assert.equal(rows.length,expectedRows);
  return summarize(rows);
}
function selftest() {
  const r={id:'a',source:'She go.',references:['She goes.'],t5:'She gone.',cp102:'She go.',syntax_independent:'She go.',clean_proxy:'all-different',beam_raw:[{text:'She goes.'}],lt_proposals:[],syntax_proposals:[],candidate_checks:[{text:'She goes.',eligible:false,anchor_pass:true}],error:null,beam_error:null};
  const clean={...r,id:'b',source:'She goes.',references:['She goes.'],t5:'She goes.',cp102:'She goes.',syntax_independent:'She goes.',clean_proxy:'all-unchanged',beam_raw:[],candidate_checks:[]};
  let q=summarize([r,clean]);
  assert.equal(q.n,2);assert.equal(q.groups.all[9],1);assert.equal(q.groups.all[10],0);assert.equal(q.groups.all[11],1);assert.equal(q.groups.all[12],1);
  assert.throws(()=>summarize([r,r]));assert.throws(()=>summarize([{...r,clean_proxy:'mixed'}]));
  console.log('oracle selftest: 7 assertions PASS (synthetic only)');
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  if(process.argv[2]==='--selftest')selftest();
  else {const root=process.argv[2];if(!root)throw Error('Usage: node oracle.mjs research/cp104/evidence');console.log(JSON.stringify({cweb:read(root,'cweb',6,192),jfleg:read(root,'jfleg',25,730)},null,2));}
}
