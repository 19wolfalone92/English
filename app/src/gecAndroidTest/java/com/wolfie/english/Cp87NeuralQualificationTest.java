package com.wolfie.english;
import android.content.Context;
import android.os.*;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import static org.junit.Assert.*;

/** Test APK only. All prompts are synthetic/frozen, all neural outputs are real.
 * Semantic mismatches are preserved for review rather than silently retried. */
@RunWith(AndroidJUnit4.class)
public class Cp87NeuralQualificationTest {
 private static final String DIGEST="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db";
 private static String id(){return UUID.randomUUID().toString().replace("-","");}
 private static Context ctx(){return InstrumentationRegistry.getInstrumentation().getTargetContext();}
 private static String read(InputStream in)throws Exception{try(InputStream x=in){ByteArrayOutputStream o=new ByteArrayOutputStream();byte[] b=new byte[8192];int n;while((n=x.read(b))!=-1){if(o.size()+n>1000000)throw new IOException("Fixture limit");o.write(b,0,n);}return o.toString("UTF-8");}}
 private static JSONArray asset(String name)throws Exception{return new JSONArray(read(InstrumentationRegistry.getInstrumentation().getContext().getAssets().open(name)));}
 private static void write(File f,JSONObject row)throws Exception{try(FileOutputStream o=new FileOutputStream(f,true)){o.write((row.toString()+"\n").getBytes(StandardCharsets.UTF_8));o.getFD().sync();}}
 private static Bundle text(Context c,String m,Bundle args){return c.getContentResolver().call(NeuralTextProvider.uri(c),m,id(),args);}
 private static final class Sink extends Binder{
  final StringBuilder data=new StringBuilder();
  @Override protected boolean onTransact(int code,Parcel input,Parcel reply,int flags)throws RemoteException{
   if(code!=NeuralTextProvider.TOKEN)return super.onTransact(code,input,reply,flags);
   input.enforceInterface(NeuralTextProvider.DESCRIPTOR);
   if(Binder.getCallingUid()!=android.os.Process.myUid())throw new SecurityException("Unexpected token owner");
   String s=input.readString();synchronized(data){if(s==null||data.length()+s.length()>8192)throw new IllegalArgumentException("Output limit");data.append(s);}
   reply.writeNoException();return true;
  }
  String value(){synchronized(data){return data.toString();}}
 }
 private static JSONObject runGec(Context c,String group,String id,String source,String key)throws Exception{
  long start=SystemClock.elapsedRealtime();Bundle args=new Bundle();args.putString("input",source);args.putBinder("owner",new Binder());Bundle result=text(c,"gec",args);
  boolean ok=result!=null&&result.getBoolean("ok");return new JSONObject().put("group",group).put("id",id).put("input",source).put("reference",key).put("ok",ok).put("output",result==null?"null":result.getString("value","")).put("ms",SystemClock.elapsedRealtime()-start);
 }
 private static JSONObject runQwen(Context c,String group,JSONObject row)throws Exception{
  String task=row.getString("task");Sink sink=new Sink();Bundle args=new Bundle();args.putString("digest",DIGEST);args.putString("prompt",task);args.putInt("limit",128);args.putBinder("sink",sink);
  long start=SystemClock.elapsedRealtime();Bundle result=text(c,"generate",args);int tokens=result==null?0:result.getInt("tokens",0);boolean ok=result!=null&&result.getBoolean("ok")&&tokens>0&&!sink.value().trim().isEmpty();
  return new JSONObject().put("group",group).put("id",row.getString("id")).put("level",row.optString("level")).put("input",task).put("reference",row.opt("key")==null?JSONObject.NULL:row.opt("key")).put("ok",ok).put("output",sink.value()).put("tokens",tokens).put("ms",SystemClock.elapsedRealtime()-start);
 }
 private static String asr(Context c,File source)throws Exception{
  String id=id();File dest=NeuralSpeechProvider.io(c,id,"pcm");try{try(InputStream in=new FileInputStream(source);FileOutputStream out=new FileOutputStream(dest)){byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)out.write(b,0,n);}
   Bundle result=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"asr",id,null);if(result==null||!result.getBoolean("ok"))throw new IOException("ASR failure: "+(result==null?"null":result.getString("value")));return result.getString("value");
  }finally{dest.delete();}
 }
 @Test public void actualFrozenAndNewNeuralExam()throws Exception{
  Context c=ctx();File report=new File(c.getFilesDir(),"cp87-exam.jsonl");if(report.exists()&&!report.delete())throw new IOException("Report exists");int failures=0;
  JSONArray gec=asset("cp87-hybrid-holdout.json");for(int i=0;i<gec.length();i++){JSONObject x=gec.getJSONObject(i),row=runGec(c,"frozen_gec",x.getString("id"),x.getString("sentence"),x.getJSONObject("expected").getString("correction"));write(report,row);if(!row.getBoolean("ok"))failures++;}
  JSONArray newGec=asset("cp87-gec-challenge.json");for(int i=0;i<newGec.length();i++){JSONObject x=newGec.getJSONObject(i),row=runGec(c,"new_gec_"+x.getString("kind"),x.getString("id"),x.getString("input"),x.getString("key"));write(report,row);if(!row.getBoolean("ok"))failures++;}
  for(String group:new String[]{"frozen_qwen","new_qwen"}){
   JSONArray q=asset(group.equals("frozen_qwen")?"cp87-teacher-exam.json":"cp87-qwen-challenge.json");
   for(int i=0;i<q.length();i++){JSONObject row=runQwen(c,group,q.getJSONObject(i));write(report,row);if(!row.getBoolean("ok"))failures++;}
  }
  JSONArray speech=new JSONArray(read(new FileInputStream(new File(c.getFilesDir(),"cp87-fixture-manifest.json"))));
  for(int i=0;i<speech.length();i++){
   JSONObject x=speech.getJSONObject(i);String fixture=x.getString("id");long start=SystemClock.elapsedRealtime();JSONObject row=new JSONObject().put("group","asr").put("id",fixture).put("reference",x.getString("reference")).put("kind",x.getString("kind")).put("speaker",x.opt("speaker"));
   try{row.put("output",asr(c,new File(c.getFilesDir(),"cp87-"+fixture+".pcm"))).put("ok",true);}catch(Exception e){row.put("ok",false).put("error",e.getClass().getSimpleName());failures++;}row.put("ms",SystemClock.elapsedRealtime()-start);write(report,row);
  }
  String[] voices={"en_US-ljspeech-medium","en_GB-alba-medium"};String phrase="The library opens at nine. Could you tell me where the station is?";
  for(String voice:voices){String op=id();Bundle args=new Bundle();args.putString("voice",voice);args.putString("text",phrase);long start=SystemClock.elapsedRealtime();Bundle v=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"tts",op,args);File wav=NeuralSpeechProvider.io(c,op,"wav");boolean ok=v!=null&&v.getBoolean("ok")&&wav.isFile()&&wav.length()>44;JSONObject row=new JSONObject().put("group","tts").put("id",voice).put("input",phrase).put("ok",ok).put("bytes",wav.length()).put("ms",SystemClock.elapsedRealtime()-start);if(ok){File dest=new File(c.getFilesDir(),"cp87-"+voice+".wav");if(!wav.renameTo(dest))throw new IOException("TTS output rename");}else{failures++;wav.delete();}write(report,row);}
  assertEquals("All cases must execute actual inference; semantic scores separate",0,failures);
 }
 @Test public void actualNewBlindGecAndPromptAB()throws Exception{
  Context c=ctx();File report=new File(c.getFilesDir(),"cp88-exam.jsonl");if(report.exists()&&!report.delete())throw new IOException("Report exists");int failures=0;
  JSONArray g=asset("cp88-gec-blind.json");for(int i=0;i<g.length();i++){JSONObject x=g.getJSONObject(i),row=runGec(c,"cp88_blind_"+x.getString("kind"),x.getString("id"),x.getString("input"),x.getString("key"));write(report,row);if(!row.getBoolean("ok"))failures++;}
  JSONArray q=asset("cp88-qwen-ab.json");for(int i=0;i<q.length();i++){JSONObject x=q.getJSONObject(i);String[] variants=i%2==0?new String[]{"full","compact"}:new String[]{"compact","full"};for(String v:variants){JSONObject row=runQwen(c,"cp88_ab_"+v,new JSONObject().put("id",x.getString("id")).put("task",x.getString(v)).put("key",x.getString("key")));write(report,row);if(!row.getBoolean("ok"))failures++;}}
  assertEquals("Actual execution only; exact-answer scoring separate",0,failures);
 }
 private static String js(ActivityScenario<MainActivity>s,String code)throws Exception{return DeviceQualificationTest.js(s,code);}
 private static void waitFor(ActivityScenario<MainActivity>s,String expr)throws Exception{long end=SystemClock.elapsedRealtime()+240000;do{if("true".equals(js(s,"Boolean("+expr+")")))return;String state=js(s,"document.querySelector('#voice-tutor')?.dataset.voiceState");if(java.util.Arrays.asList("\"failed\"","\"abstain\"","\"save-failed\"").contains(state))fail("Voice terminal failure: "+state);Thread.sleep(250);}while(SystemClock.elapsedRealtime()<end);fail("Voice condition timeout");}
 @Test public void actualContinuousHundredVoiceCycles()throws Exception{
  Context c=ctx();File report=new File(c.getFilesDir(),"cp87-soak.jsonl");if(report.exists()&&!report.delete())throw new IOException("Report exists");
  long session=SystemClock.elapsedRealtime();
  try(ActivityScenario<MainActivity>s=ActivityScenario.launch(MainActivity.class)){
   waitFor(s,"document.readyState==='complete' && document.querySelector('#local-tools-button') && window.WOLFIE_VOICE && window.WOLFIE_LOCAL");
   js(s,"document.querySelector('#local-tools-button').click();true");waitFor(s,"document.querySelector('#voice-process') && document.querySelector('#local-model-select').options.length>0");
   // Both gates must pass: 100 cycles AND 60 minutes of active work.
   for(int i=1;i<=100||SystemClock.elapsedRealtime()-session<3600000;i++){
    assertTrue("Bounded session cycle limit",i<=240);
    long start=SystemClock.elapsedRealtime();JSONObject row=new JSONObject().put("cycle",i);
    try{
     String transcript=asr(c,new File(c.getFilesDir(),"cp84-human.pcm"));assertTrue(transcript.contains("gospel"));
     row.put("asr_ms",SystemClock.elapsedRealtime()-start);
     js(s,"document.querySelector('#voice-transcript').value="+JSONObject.quote(transcript)+";document.querySelector('#voice-topic').value='Why do we choose a and an by sound?';document.querySelector('#voice-process').click();true");
     waitFor(s,"document.querySelector('#voice-tutor').dataset.voiceState==='complete'");
     assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast.transcript==="+JSONObject.quote(transcript)));
     assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast.status==='ungraded'"));
     assertEquals("true",js(s,"['rule:article-sound','rule:phonetic-article'].includes(JSON.parse(WolfieAndroid.loadProgress()).voiceLast.source)"));
     row.put("ok",true);
    }catch(Exception|AssertionError e){row.put("ok",false).put("error",e.getClass().getSimpleName());throw e;}
    finally{row.put("total_ms",SystemClock.elapsedRealtime()-start).put("session_ms",SystemClock.elapsedRealtime()-session).put("ui_pss_kib",Debug.getPss());write(report,row);android.util.Log.i("WolfieSoak","cycle="+i+" ok="+row.optBoolean("ok")+" total_ms="+row.getLong("total_ms"));}
   }
  }
  assertTrue("Active session minimum 60 minutes; no artificial idle wait",SystemClock.elapsedRealtime()-session>=3600000);
 }
}
