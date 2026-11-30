(()=>{'use strict';
// Read-only tutoring layer, not a general grammar checker or independent exam scorer.
const words=s=>new Set(String(s).toLowerCase().match(/[a-zа-яё]+/giu)||[]);
function retrieve(question,profile={},limit=3){
 if(typeof question!=='string'||question.length>1000)return [];
 const q=words(question);const engine=window.WOLFIE_TEACHER;
 return engine.rules.map(r=>{const t=words(r.title+' '+r.example+' '+r.explanation);let score=0;for(const term of q)if(term.length>2&&t.has(term))score++;const practice=Object.prototype.hasOwnProperty.call(profile,r.id)?profile[r.id]?.practice:null;return {r,score,priority:practice==='incorrect'?2:practice==='pending'?1:0};}).filter(x=>x.score>0||x.priority>0).sort((a,b)=>b.score-a.score||b.priority-a.priority||a.r.id.localeCompare(b.r.id)).slice(0,Math.min(3,Math.max(0,limit))).map(({r})=>({id:r.id,title:r.title,explanation:r.explanation,example:r.example,source:r.source}));
}
function analyzeParagraph(text){
 if(typeof text!=='string'||!text.trim()||text.length>4000)return {status:'unsupported',reason:'Введи текст до 4000 символов.',sentences:[]};
 // Preserve ambiguous quotations/abbreviations and decimal points rather than splitting them incorrectly.
 if(/["“”]/u.test(text)||/\b(?:Mr|Mrs|Ms|Dr|Prof|St|vs|etc|e\.g|i\.e)\./i.test(text)||/\d\.\d/.test(text)||/\b[A-Z]\./.test(text))return {status:'unsupported',reason:'Текст с цитатами, сокращениями или числами лучше разбирать отдельными предложениями.',sentences:[]};
 const sentences=text.trim().split(/(?<=[.!?])\s+(?=[A-Z])/u);if(sentences.length>20)return {status:'unsupported',reason:'Раздели текст на части до 20 предложений.',sentences:[]};
 const results=sentences.map(original=>({original,result:window.WOLFIE_TEACHER.analyze(original)}));return {status:'review',reason:'Проверь смысл предложенных исправлений. Отсутствие найденного шаблона не подтверждает правильность.',sentences:results};
}
window.WOLFIE_GUIDANCE={retrieve,analyzeParagraph};
})();
