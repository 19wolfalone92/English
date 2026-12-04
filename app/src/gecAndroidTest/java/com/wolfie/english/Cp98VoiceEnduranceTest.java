package com.wolfie.english;
import android.content.Context;
import android.os.Bundle;
import android.os.SystemClock;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.json.JSONObject;
import java.io.*;
import java.util.UUID;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class Cp98VoiceEnduranceTest {
 private static String js(ActivityScenario<MainActivity>s,String code)throws Exception{return DeviceQualificationTest.js(s,code);}
 private static void waitFor(ActivityScenario<MainActivity>s,String expr)throws Exception{
  long end=SystemClock.elapsedRealtime()+180000;
  do{if("true".equals(js(s,"Boolean("+expr+")")))return;
   String state=js(s,"document.querySelector('#voice-tutor')?.dataset.voiceState");
   if(java.util.Arrays.asList("\"failed\"","\"abstain\"","\"save-failed\"").contains(state))fail("Voice failure "+state+" "+js(s,"document.querySelector('#voice-status')?.textContent"));
   Thread.sleep(150);
  }while(SystemClock.elapsedRealtime()<end);
  fail("Condition "+expr+" state="+js(s,"document.querySelector('#voice-tutor')?.dataset.voiceState"));
 }
 private static void open(ActivityScenario<MainActivity>s)throws Exception{
  waitFor(s,"document.readyState==='complete' && document.querySelector('#local-tools-button') && window.WOLFIE_VOICE && window.WOLFIE_LOCAL");
  js(s,"document.querySelector('#local-tools-button').click();true");
  waitFor(s,"document.querySelector('#voice-process') && document.querySelector('#local-model-select').options.length>0 && !WolfieLocal.operationBusy()");
 }
 private static JSONObject run(Context c,ActivityScenario<MainActivity>s,String label,int mode,boolean warm)throws Exception{
  waitFor(s,"!WolfieLocal.operationBusy()");
  LocalTools.cp97SetVoiceMode(c,mode);
  String id=UUID.randomUUID().toString().replace("-","");File pcm=NeuralSpeechProvider.io(c,id,"pcm");
  try(InputStream in=new FileInputStream(new File(c.getFilesDir(),"cp84-human.pcm"));FileOutputStream out=new FileOutputStream(pcm)){byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)out.write(b,0,n);}
  long start=SystemClock.elapsedRealtime();
  Bundle asr;
  try{asr=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"asr",id,null);}finally{pcm.delete();}
  long recognized=SystemClock.elapsedRealtime();
  assertNotNull(asr);assertTrue(asr.getString("value"),asr.getBoolean("ok"));String transcript=asr.getString("value");assertTrue(transcript.contains("gospel"));
  android.util.Log.i("WolfieCp98Endurance","CP98_ENDURANCE_BEGIN "+label);
  js(s,"document.querySelector('#voice-transcript').value="+JSONObject.quote(transcript)+";document.querySelector('#voice-topic').value='Why do we choose a and an by sound?';document.querySelector('#voice-process').click();true");
  waitFor(s,"document.querySelector('#voice-tutor').dataset.voiceState==='complete' && !WolfieLocal.operationBusy()");
  long end=SystemClock.elapsedRealtime();
  assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast.transcript==="+JSONObject.quote(transcript)));
  assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast.proposal==="+JSONObject.quote(transcript)));
  assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast.status==='ungraded'"));
  assertEquals("true",js(s,"['rule:article-sound','rule:phonetic-article'].includes(JSON.parse(WolfieAndroid.loadProgress()).voiceLast.source)"));
  String saved=js(s,"(()=>{const v=JSON.parse(WolfieAndroid.loadProgress()).voiceLast;return [v.transcript,v.proposal,v.source,v.status];})()");
  Bundle r=LocalTools.cp97LastVoiceResult();assertNotNull("actual text bridge result",r);assertTrue(r.getBoolean("ok"));
  JSONObject out=new JSONObject().put("case",label).put("mode",mode).put("asr_wall_ms",recognized-start).put("webview_wall_ms",end-recognized).put("full_fixture_wall_ms",end-start).put("token_sha256",r.getString("token_sha256")).put("tokens",r.getInt("tokens")).put("cache_reused",r.getInt("cache_reused")).put("cache_bytes",r.getInt("cache_bytes")).put("model_hit",r.getInt("model_hit",-1)).put("context_hit",r.getInt("context_hit",-1)).put("pss_kib",r.getLong("worker_pss_kib")).put("rss_kib",r.getLong("worker_rss_kib",-1)).put("native_heap_bytes",r.getLong("worker_native_heap_bytes")).put("pid",r.getInt("worker_pid")).put("resident",r.getBoolean("model_resident"));
  android.util.Log.i("WolfieCp98Endurance","CP98_ENDURANCE_ROW "+out);
  assertNotNull(r.getString("token_sha256"));assertTrue(r.getInt("tokens")>0);
  assertEquals(label,warm,r.getInt("cache_reused")>0);assertTrue(r.getInt("cache_bytes")<=16*1024*1024);
  // GEC deliberately evicts the resident Qwen model. Warm full voice means snapshot reuse,
  // not uninterrupted model residency across ONNX.
  assertEquals(label,0,r.getInt("model_hit",-1));assertEquals(label,0,r.getInt("context_hit",-1));
  if(mode==4)assertFalse(label+" snapshot-only must release weights",r.getBoolean("model_resident"));
  if(mode==4)assertTrue(label+" snapshot exists",r.getInt("cache_bytes")>0);
  out.put("saved",saved);return out;
 }
 private static void same(JSONObject a,JSONObject b)throws Exception{
  assertEquals(a.getString("token_sha256"),b.getString("token_sha256"));
  assertEquals(a.getInt("tokens"),b.getInt("tokens"));assertEquals(a.getString("saved"),b.getString("saved"));
 }
 @Test public void actualVoiceCacheCrossover()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();assertFalse(LocalModel.KV_CACHE_QUALIFIED);
  JSONObject baseline;
  try{
   try(ActivityScenario<MainActivity>s=ActivityScenario.launch(MainActivity.class)){
    open(s);baseline=run(c,s,"OFF",0,false);
    same(baseline,run(c,s,"E_COLD",4,false));
    for(int i=1;i<=20;i++)same(baseline,run(c,s,"E_WARM_"+i,4,true));
    s.moveToState(androidx.lifecycle.Lifecycle.State.CREATED);
    Thread.sleep(1500);
    s.moveToState(androidx.lifecycle.Lifecycle.State.RESUMED);
    waitFor(s,"!WolfieLocal.operationBusy()");
    same(baseline,run(c,s,"E_AFTER_BACKGROUND",4,false));
    s.recreate();open(s);same(baseline,run(c,s,"E_AFTER_RECREATE",4,false));
   }
   android.util.Log.i("WolfieCp98Endurance","CP98_ENDURANCE_SUMMARY 24 fixture voice cycles; 20 warm; exact token and saved response parity; background and Activity recreation; not physical mic or real memory pressure");

  }finally{LocalTools.cp97SetVoiceMode(c,-1);}
 }
}
