(()=>{'use strict';
// Exact CP116/CP117 gradual spacing and diagnostic BKT policy, adapted to
// the existing ProgressVault transaction. No CEFR promotion or free-text grading.
const SKILLS=['review','vocabulary','grammar','reading','listening','pronunciation','speaking','writing','translation','assessment'];
const FIELD='learnerPracticeV1',SCOPE='AUTHORED_OBJECTIVE_PRACTICE';
const intervals=[1,3,7,14,30], own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
const plain=o=>o&&typeof o==='object'&&!Array.isArray(o);
const safe=s=>typeof s==='string'&&/^[a-zA-Z0-9][a-zA-Z0-9:_-]{0,199}$/.test(s);
const int=n=>Number.isSafeInteger(n)&&n>=0;
const copy=o=>JSON.parse(JSON.stringify(o));
const canonical=o=>Array.isArray(o)?'['+o.map(canonical).join(',')+']':plain(o)?'{'+Object.keys(o).sort().map(k=>JSON.stringify(k)+':'+canonical(o[k])).join(',')+'}':JSON.stringify(o);
const blank=()=>({schema:1,items:{},attempts:{},level:'UNASSESSED',assessments:[]});
function record(st,skill,item,correct,day,assisted){
 if(!SKILLS.includes(skill)||!safe(item)||typeof correct!=='boolean'||!int(day)||typeof assisted!=='boolean')throw Error('Invalid learner practice input');
 const key=skill+':'+item,prev=st.items[key],old=prev?copy(prev):null;
 if(old&&day<old.last)throw Error('Learner clock regression');
 const x=prev||(st.items[key]={skill,item,stage:0,due:day,last:-1,independent_days:[],lapses:0,attempts:0});
 x.attempts++;x.last=day;
 if(!correct){x.stage=old?Math.max(0,old.stage-1):0;x.due=day;x.independent_days=old?old.independent_days.slice():[];x.lapses++;}
 else if(!assisted&&day>=x.due){if(!x.independent_days.includes(day))x.independent_days.push(day);x.stage=Math.min(5,x.stage+1);x.due=day+intervals[x.stage-1];}
 let p=old&&own(old,'p_mastery')?old.p_mastery:.2,last=old?old.last:day;
 p=.2+(p-.2)*Math.exp(-Math.max(0,day-last)/90);
 if(!assisted&&(!correct||!old||day>old.last)){const l1=correct?.9:.1,l0=correct?.25:.75;p=p*l1/(p*l1+(1-p)*l0);if(correct)p=p+(1-p)*.08;}
 x.p_mastery=p;x.needs_recheck=!correct||!!(old?.needs_recheck&&(assisted||day<=old.last));
 st.attempts[skill]=(st.attempts[skill]||0)+1;return x;
}
function mastery(x,day){return x.stage>=3&&x.independent_days.length>=3&&x.independent_days[x.independent_days.length-1]-x.independent_days[0]>=4&&!x.needs_recheck&&x.due>=day&&x.p_mastery>=.8;}
function plan(st,day){
 const minutes={review:6,vocabulary:7,grammar:8,reading:6,listening:7,pronunciation:4,speaking:8,writing:6,translation:4,assessment:4};
 const due=Object.values(st.items).filter(x=>x.due<=day),weak={};
 for(const x of due)if(!mastery(x,day))weak[x.skill]=(weak[x.skill]||0)+1;
 const keys=Object.keys(weak).filter(k=>!['review','assessment'].includes(k)).sort((a,b)=>weak[b]-weak[a]||(a<b?1:a>b?-1:0));
 const priority=keys[0]||null;
 if(priority&&weak[priority]>=2)for(const k of ['vocabulary','reading','writing','translation'].filter(k=>k!==priority&&minutes[k]>4).slice(0,2)){minutes[k]--;minutes[priority]++;}
 return {minutes,total:60,due:due.length,priority,scope:'proposed plan; actual learner time not measured'};
}
const dayNow=()=>Math.floor(Date.now()/86400000);
function eventOk(e){
 return Array.isArray(e)&&e.length===7&&safe(e[0])&&SKILLS.includes(e[1])&&safe(e[2])&&int(e[3])&&typeof e[4]==='boolean'&&typeof e[5]==='boolean'&&e[6]===SCOPE;
}
const init=()=>({schema:1,scope:SCOPE,events:[],state:blank()});
function validate(v){
 if(!plain(v)||Object.keys(v).sort().join(',')!=='events,schema,scope,state'||v.schema!==1||v.scope!==SCOPE||!Array.isArray(v.events)||v.events.length>20000)throw Error('Invalid learner practice journal');
 const st=blank(),ids=new Set();
 for(const e of v.events){if(!eventOk(e)||ids.has(e[0]))throw Error('Invalid or duplicate learner event');ids.add(e[0]);record(st,e[1],e[2],e[4],e[3],e[5]);}
 if(canonical(st)!==canonical(v.state))throw Error('Learner practice journal/state mismatch');
 return v;
}
// Event IDs are produced by actual lesson/teacher callbacks, not generated model text.
// The caller saves the same vault generation and rolls back both the answer and this
// journal if persistence fails. A duplicate with identical payload does not update state.
function apply(store,event){
 if(!eventOk(event))throw Error('Invalid learner event');
 const before=store[FIELD],v=before||init(),existing=v.events.find(e=>e[0]===event[0]);
 if(existing){if(canonical(existing)!==canonical(event))throw Error('Conflicting learner event');return ()=>{};}
 if(v.events.length>=20000)throw Error('Learner practice journal capacity reached; export progress');
 const next={schema:1,scope:SCOPE,events:[...v.events,event.slice()],state:copy(v.state)};
 record(next.state,event[1],event[2],event[4],event[3],event[5]);store[FIELD]=next;
 return ()=>{if(before===undefined)delete store[FIELD];else store[FIELD]=before;};
}
function fromLesson(store,lesson,key,skill,attempt,correct,assisted,now=Date.now()){
 if(!/^(?:foundation-v1|mission-v2)-\d{3}$/.test(lesson)||!safe(key)||!Number.isSafeInteger(attempt)||attempt<1)throw Error('Invalid authored exercise identity');
 return apply(store,[lesson+':'+key+':'+attempt,skill,lesson+':'+key,Math.floor(now/86400000),correct,assisted,SCOPE]);
}
function fromTeacher(store,turnId,item,correct,assisted=false,now=Date.now()){
 if(!/^v[0-9a-f]{24}$/.test(turnId)||!(item==='foundation-v1-024:g'||item==='mission-v2-237:g2'||/^((rule|quiz):)[a-zA-Z0-9][a-zA-Z0-9_-]{0,150}$/.test(item)))throw Error('Invalid teacher practice identity');
 return apply(store,[turnId+':practice','grammar',item,Math.floor(now/86400000),correct,assisted,SCOPE]);
}
function fromRule(store,turnId,ruleId,correct,assisted=false,now=Date.now()){
 return fromTeacher(store,turnId,'rule:'+ruleId,correct,assisted,now);
}
function summary(store,day=dayNow()){
 const st=store[FIELD]?.state||blank();return {...plan(st,day),attempts:Object.values(st.attempts).reduce((a,b)=>a+b,0),practiceMastered:Object.values(st.items).filter(x=>mastery(x,day)).length};
}
window.WOLFIE_LEARNER={FIELD,SCOPE,blank,record,mastery,plan,validate,apply,fromLesson,fromRule,fromTeacher,summary,dayNow};
})();
