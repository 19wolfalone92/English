package com.wolfie.english;
import android.content.Context;
import android.os.Bundle;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
import java.io.*;
import java.util.UUID;
@RunWith(AndroidJUnit4.class)
public class VoiceTutorQualificationTest {
 private static String js(ActivityScenario<MainActivity>s,String code)throws Exception{return DeviceQualificationTest.js(s,code);}
 private static void waitFor(ActivityScenario<MainActivity>s,String expr)throws Exception{long end=android.os.SystemClock.elapsedRealtime()+240000;do{if("true".equals(js(s,"Boolean("+expr+")")))return;String state=js(s,"document.querySelector('#voice-tutor')?.dataset.voiceState");if(java.util.Arrays.asList("\"failed\"","\"abstain\"","\"save-failed\"").contains(state))fail("Voice terminal failure: "+state+" "+js(s,"document.querySelector('#voice-status')?.textContent"));Thread.sleep(1000);}while(android.os.SystemClock.elapsedRealtime()<end);fail("Condition: "+expr+" state="+js(s,"document.querySelector('#voice-tutor')?.dataset.voiceState"));}
 @Test public void actualFixtureAsrThenMainWebViewGecRetrievalQwenPiperPlaybackSave()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();
  String id=UUID.randomUUID().toString().replace("-","");File pcm=NeuralSpeechProvider.io(c,id,"pcm");
  try(InputStream in=new FileInputStream(new File(c.getFilesDir(),"cp84-human.pcm"));FileOutputStream out=new FileOutputStream(pcm)){byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)out.write(b,0,n);}
  Bundle asr=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"asr",id,null);pcm.delete();assertNotNull(asr);assertTrue(asr.getString("value"),asr.getBoolean("ok"));String transcript=asr.getString("value");assertTrue(transcript.contains("gospel"));
  try(ActivityScenario<MainActivity>s=ActivityScenario.launch(MainActivity.class)){
   waitFor(s,"document.readyState==='complete' && document.querySelector('#local-tools-button') && window.WOLFIE_VOICE && window.WOLFIE_LOCAL");
   js(s,"document.querySelector('#local-tools-button').click();true");
   waitFor(s,"document.querySelector('#voice-process') && document.querySelector('#local-model-select').options.length>0");
   js(s,"document.querySelector('#voice-transcript').value="+org.json.JSONObject.quote(transcript)+";document.querySelector('#voice-topic').value='Why do we choose a and an by sound?';document.querySelector('#voice-process').click();true");
   waitFor(s,"document.querySelector('#voice-tutor').dataset.voiceState==='complete'");
   assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast.transcript==="+org.json.JSONObject.quote(transcript)));
   assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast.status==='ungraded'"));
   // This human PCM fixture contains no independently supported grammatical error.
   assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast.proposal==="+org.json.JSONObject.quote(transcript)));
   assertEquals("true",js(s,"['rule:article-sound','rule:phonetic-article'].includes(JSON.parse(WolfieAndroid.loadProgress()).voiceLast.source)"));
   android.util.Log.i("WolfieVoiceCycle","Actual human PCM via provider (NOT MIC); WebView GEC/Qwen/Piper playback/save: "+js(s,"JSON.parse(WolfieAndroid.loadProgress()).voiceLast"));
  }
  try(ActivityScenario<MainActivity>s=ActivityScenario.launch(MainActivity.class)){
   waitFor(s,"document.readyState==='complete' && document.querySelector('#local-tools-button') && window.WOLFIE_VOICE && window.WOLFIE_LOCAL");js(s,"document.querySelector('#local-tools-button').click();true");
   waitFor(s,"document.querySelector('#voice-history')?.textContent.includes('gospel')");
  }
 }
}
