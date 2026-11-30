(()=>{'use strict';
// Monotonic, bounded foreground activity estimate; not a claim of attention.
// Historical wall-clock time is kept separately from this versioned metric.
const DEFAULT_IDLE_MS=60000, MAX_GAP_MS=2500;
function create({now=()=>performance.now(),idleMs=DEFAULT_IDLE_MS,maxGapMs=MAX_GAP_MS,initialMs=0,onChange=()=>{}}={}){
 if(!Number.isFinite(idleMs)||idleMs<=0||!Number.isFinite(maxGapMs)||maxGapMs<=0||!Number.isSafeInteger(initialMs)||initialMs<0)throw new TypeError('Invalid active timer configuration');
 let total=initialMs,last=now(),until=-Infinity,visible=false,disposed=false;
 const clock=()=>{const t=now();if(!Number.isFinite(t))throw new Error('Invalid monotonic clock');return t;};
 function sample({mediaMs=0}={}){
  if(disposed)return total;
  const t=clock(),delta=t-last;
  if(visible&&delta>0&&delta<=maxGapMs){
   const interaction=Math.max(0,Math.min(t,until)-last);
   const playing=Number.isFinite(mediaMs)&&mediaMs>0?Math.min(delta,mediaMs):0;
   // Union approximation: never add media and input time twice.
   const credit=Math.min(delta,Math.max(interaction,playing));
   if(credit>0){total+=Math.floor(credit);onChange(total);}
  }else if(delta<0||delta>maxGapMs){until=-Infinity;}
  last=t;return total;
 }
 function activate(){if(disposed||!visible)return;sample();until=clock()+idleMs;}
 function setVisible(v){if(disposed)return;sample();visible=!!v;until=-Infinity;last=clock();}
 function close({discardPending=false}={}){if(disposed)return total;if(!discardPending)sample();disposed=true;visible=false;until=-Infinity;return total;}
 return {sample,activate,setVisible,close,total:()=>total};
}
let currentAttachment=null;
function attach({root,marker,initialMs=0,onChange=()=>{},onSave=()=>{},idleMs=DEFAULT_IDLE_MS}){
 if(!root||!marker||!root.contains(marker))throw new TypeError('Active study panel is missing');
 currentAttachment?.close();
 let persisted=initialMs,mediaPositions=new WeakMap(),closed=false,timer=null,suspended=false;
 const tracker=create({idleMs,initialMs,onChange:ms=>{onChange(ms);if(ms-persisted>=10000){onSave();persisted=ms;}}});
 const active=()=>!suspended&&!document.hidden&&root.isConnected&&root.contains(marker)&&(!document.hasFocus||document.hasFocus());
 let isVisible=active();tracker.setVisible(isVisible);if(isVisible)tracker.activate();
 function mediaDelta(){let max=0;for(const a of root.querySelectorAll('audio,video')){
   const old=mediaPositions.get(a),t=a.currentTime;const running=!a.paused&&!a.ended&&!a.seeking&&a.readyState>=2;
   mediaPositions.set(a,{t,running});
   if(old?.running&&running&&Number.isFinite(t)&&t>=old.t&&t-old.t<=5)max=Math.max(max,(t-old.t)*1000/Math.max(0.25,Math.abs(a.playbackRate)||1));
  }return max;
 }
 function syncVisibility(){const next=active();if(next!==isVisible){tracker.setVisible(next);isVisible=next;mediaPositions=new WeakMap();if(!next){onSave();persisted=tracker.total();}}}
 function tick(){if(!root.isConnected||!root.contains(marker)){close();return;}syncVisibility();tracker.sample({mediaMs:isVisible?mediaDelta():0});}
 function input(e){if(!e.isTrusted)return;syncVisibility();if(root.contains(e.target))tracker.activate();}
 function mediaTransition(e){if(e.target instanceof HTMLMediaElement)mediaPositions.delete(e.target);}
 const mediaEvents=['seeking','seeked','pause','play','ended','ratechange','emptied'];
 for(const name of mediaEvents)root.addEventListener(name,mediaTransition,true);
 const events=['pointerdown','keydown','input','touchstart','wheel'];
 for(const name of events)root.addEventListener(name,input,{passive:true,capture:true});
 // A cached page is frozen rather than destroyed. Resume without credit until new activity.
 function pageHide(e){if(!e.persisted){close();return;}suspended=true;syncVisibility();}
 function pageShow(e){if(e.persisted&&!closed){suspended=false;syncVisibility();}}
 document.addEventListener('visibilitychange',syncVisibility);window.addEventListener('blur',syncVisibility);window.addEventListener('focus',syncVisibility);window.addEventListener('pagehide',pageHide);window.addEventListener('pageshow',pageShow);
 function close(){if(closed)return;closed=true;clearInterval(timer);tracker.close({discardPending:!root.contains(marker)||!root.isConnected});onSave();if(currentAttachment?.close===close)currentAttachment=null;for(const name of events)root.removeEventListener(name,input,true);for(const name of mediaEvents)root.removeEventListener(name,mediaTransition,true);document.removeEventListener('visibilitychange',syncVisibility);window.removeEventListener('blur',syncVisibility);window.removeEventListener('focus',syncVisibility);window.removeEventListener('pagehide',pageHide);window.removeEventListener('pageshow',pageShow);}
 timer=setInterval(tick,1000);currentAttachment={close};return currentAttachment;
}
window.WOLFIE_ACTIVE_TIME={create,attach};
})();
