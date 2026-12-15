package com.wolfie.english;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import org.junit.Test;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class TeacherLearnerVoiceAcceptanceTest {
 private static String js(ActivityScenario<MainActivity>s,String code)throws Exception{return DeviceQualificationTest.js(s,code);}
 private static void waitFor(ActivityScenario<MainActivity>s,String expr)throws Exception{
  long end=android.os.SystemClock.elapsedRealtime()+240000;
  do{if("true".equals(js(s,"Boolean("+expr+")")))return;String state=js(s,"document.querySelector('#voice-tutor')?.dataset.voiceState");
   if(java.util.Arrays.asList("\"failed\"","\"abstain\"","\"save-failed\"").contains(state))fail("Voice terminal failure: "+state+" "+js(s,"document.querySelector('#voice-status')?.textContent"));Thread.sleep(500);
  }while(android.os.SystemClock.elapsedRealtime()<end);
  fail("Condition: "+expr+" state="+js(s,"document.querySelector('#voice-tutor')?.dataset.voiceState"));
 }
 private static void open(ActivityScenario<MainActivity>s)throws Exception{
  waitFor(s,"document.readyState==='complete' && document.querySelector('#local-tools-button') && window.WOLFIE_VOICE");
  js(s,"document.querySelector('#local-tools-button').click();true");
  waitFor(s,"document.querySelector('#voice-process') && document.querySelector('#local-model-select').options.length>0 && !WolfieLocal.operationBusy()");
 }
 @Test public void actualTeacherCorrectionPracticeRetryAndSave()throws Exception{
  int before;
  String saved;
  try(ActivityScenario<MainActivity>s=ActivityScenario.launch(MainActivity.class)){
   // Reproduce the renderer-recovery defect in this test itself, regardless of order.
   waitFor(s,"window.WOLFIE_RECOVERY && document.querySelector('#local-tools-button')");
   assertEquals("true",js(s,"WOLFIE_RECOVERY.beginVoice({id:'v0123456789abcdef01234567',transcript:'He has a red coat.',topic:'Articles',digest:'a'.repeat(64),locale:'en-GB'})"));
   String draftBefore=js(s,"WolfieAndroid.loadProgress()");
   open(s);
   assertEquals(draftBefore,js(s,"WolfieAndroid.loadProgress()"));
   assertEquals("true",js(s,"document.querySelector('#voice-transcript').value==='He has a red coat.' && document.querySelector('#voice-tutor').dataset.voiceState==='recovered' && document.querySelector('#local-model-select').value==='74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db' && JSON.parse(WolfieLocal.inventory()).native && WolfieLocal.gecAvailable() && WolfieLocal.speechPackReady() && !WolfieLocal.operationBusy()"));
   before=Integer.parseInt(js(s,"(JSON.parse(WolfieAndroid.loadProgress()).learnerPracticeV1?.events||[]).length"));
   js(s,"document.querySelector('#voice-topic').value='';document.querySelector('#voice-transcript').value=\"She don't drive to work.\";document.querySelector('#voice-process').click();true");
   waitFor(s,"document.querySelector('#voice-tutor').dataset.voiceState==='complete' && !WolfieLocal.operationBusy()");
   assertEquals("true",js(s,"['1','2'].includes(document.querySelector('#voice-answer').dataset.teacherFocus) && !!document.querySelector('#voice-verified-explanation')"));
   android.util.Log.i("WolfieTeacherLearner","Verified-rule focus obtained from actual Qwen; authored correction authority unchanged");
   assertEquals("true",js(s,"(()=>{const v=JSON.parse(WolfieAndroid.loadProgress()).voiceLast;return v.proposal===\"She doesn't drive to work.\"&&v.source==='rule:third-negative'&&v.status==='ungraded';})()"));
   waitFor(s,"document.querySelector('#voice-objective-practice') && document.querySelector('#voice-answer').textContent.includes('Новая самостоятельная попытка')");
   js(s,"(()=>{const v=JSON.parse(WolfieAndroid.loadProgress()).voiceLast,p=window.WOLFIE_LEARNER_BRIDGE.practiceForVoice(v.turnId),rule=window.WOLFIE_TEACHER.rules.find(r=>r.id==='third-negative');document.querySelectorAll('#voice-objective-practice button')[(rule.practice.correct+1)%p.options.length].click();return true;})()");
   waitFor(s,"(()=>{const l=JSON.parse(WolfieAndroid.loadProgress()).learnerPracticeV1,e=l.events;return e.length==="+(before+1)+"&&e[e.length-1][2]==='rule:third-negative'&&!e[e.length-1][4]&&e[e.length-1][5]&&l.state.level==='UNASSESSED';})()");
   js(s,"document.querySelector('#voice-followup').click();document.querySelector('#voice-transcript').value=\"She doesn't drive to work.\";document.querySelector('#voice-process').click();true");
   waitFor(s,"document.querySelector('#voice-tutor').dataset.voiceState==='complete' && !WolfieLocal.operationBusy()");
   assertEquals("true",js(s,"['1','2'].includes(document.querySelector('#voice-answer').dataset.teacherFocus) && !!document.querySelector('#voice-verified-explanation')"));
   android.util.Log.i("WolfieTeacherLearner","Verified-rule focus obtained from actual Qwen; authored correction authority unchanged");
   assertEquals("true",js(s,"(()=>{const v=JSON.parse(WolfieAndroid.loadProgress()).voiceLast;return v.transcript===\"She doesn't drive to work.\"&&v.proposal===v.transcript&&v.status==='ungraded';})()"));
   waitFor(s,"document.querySelector('#voice-objective-practice')");
   js(s,"(()=>{const v=JSON.parse(WolfieAndroid.loadProgress()).voiceLast,p=window.WOLFIE_LEARNER_BRIDGE.practiceForVoice(v.turnId),id=p.item;let q;if(id.startsWith('rule:'))q=window.WOLFIE_TEACHER.rules.find(r=>'rule:'+r.id===id).practice;else q=Object.values(window.WOLFIE_GRAMMAR_QUIZ).flat().find(r=>'quiz:'+r.id===id);document.querySelectorAll('#voice-objective-practice button')[q.correct].click();return true;})()");
   waitFor(s,"(()=>{const e=JSON.parse(WolfieAndroid.loadProgress()).learnerPracticeV1.events;return e.length==="+(before+2)+"&&e[e.length-1][4]&&e[e.length-1][5];})()");
   saved=js(s,"JSON.parse(WolfieAndroid.loadProgress()).learnerPracticeV1");
  }
  try(ActivityScenario<MainActivity>s=ActivityScenario.launch(MainActivity.class)){
   open(s);waitFor(s,"document.querySelector('#voice-history').textContent.includes(\"She doesn't drive to work.\")");
   assertEquals(saved,js(s,"JSON.parse(WolfieAndroid.loadProgress()).learnerPracticeV1"));
   assertEquals("true",js(s,"!document.querySelector('#voice-objective-practice')"));
  }
  android.util.Log.i("WolfieTeacherLearner","Actual T5, Qwen, Piper, checked authored practice, correction retry, persisted Learner State; typed text, no physical microphone.");
 }
}
