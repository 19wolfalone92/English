package com.wolfie.english;
import android.content.Context;
import android.os.Bundle;
import android.os.Binder;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.json.*;
import java.io.*;
import java.util.UUID;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class Cp98IntegratedTeacherTest {
 private static String js(ActivityScenario<MainActivity>s,String code)throws Exception{return DeviceQualificationTest.js(s,code);}
 private static void waitFor(ActivityScenario<MainActivity>s,String expr)throws Exception{
  long end=android.os.SystemClock.elapsedRealtime()+180000;
  do{if("true".equals(js(s,"Boolean("+expr+")")))return;Thread.sleep(150);}while(android.os.SystemClock.elapsedRealtime()<end);
  fail("Condition "+expr+"; result="+js(s,"document.querySelector('#hybrid-result')?.textContent"));
 }
 @Test public void actualVocabularyBoundaryAndGroundedUi()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();
  byte[] raw;try(InputStream in=InstrumentationRegistry.getInstrumentation().getContext().getAssets().open("cp98-unknown.json")){ByteArrayOutputStream o=new ByteArrayOutputStream();byte[] b=new byte[4096];int n;while((n=in.read(b))!=-1)o.write(b,0,n);raw=o.toByteArray();}
  JSONArray rows=new JSONArray(new String(raw,java.nio.charset.StandardCharsets.UTF_8));assertEquals(15,rows.length());
  for(int i=0;i<rows.length();i++){
   JSONObject row=rows.getJSONObject(i);
   Bundle a=new Bundle();a.putString("input",row.getString("source"));a.putBinder("owner",new Binder());
   Bundle r=c.getContentResolver().call(NeuralTextProvider.uri(c),"gec",UUID.randomUUID().toString().replace("-",""),a);
   assertNotNull(r);assertFalse("index "+row.getInt("index"),r.getBoolean("ok"));assertEquals("UnrepresentableInput",r.getString("value"));
   android.util.Log.i("WolfieCp98Integrated","CP98_UNK_REJECT index="+row.getInt("index"));
  }
  try(ActivityScenario<MainActivity>s=ActivityScenario.launch(MainActivity.class)){
   waitFor(s,"document.readyState==='complete' && document.querySelector('#local-tools-button') && window.WOLFIE_HYBRID_UI");
   js(s,"document.querySelector('#local-tools-button').click();true");
   waitFor(s,"document.querySelector('#hybrid-gec') && WolfieLocal.gecAvailable() && document.querySelector('#local-model-select').options.length>0 && !WolfieLocal.operationBusy()");
   js(s,"window.cp98ProgressBefore=WolfieAndroid.loadProgress();document.querySelector('#hybrid-input').value="+JSONObject.quote(rows.getJSONObject(0).getString("source"))+";document.querySelector('#hybrid-gec').click();true");
   waitFor(s,"!document.querySelector('#hybrid-gec').disabled && !WolfieLocal.operationBusy() && document.querySelector('#hybrid-gec-result').textContent.includes('Словарь T5')");
   assertEquals("true",js(s,"WolfieAndroid.loadProgress()===window.cp98ProgressBefore"));
   js(s,"document.querySelector('#hybrid-input').value='We has three small dogs.';document.querySelector('#hybrid-gec').click();true");
   waitFor(s,"!document.querySelector('#hybrid-gec').disabled && !WolfieLocal.operationBusy() && document.querySelector('#hybrid-gec-result').textContent.includes('We have three small dogs.')");
   js(s,"document.querySelector('#hybrid-input').value='She needs a instrument.';document.querySelector('#hybrid-review').click();true");
   waitFor(s,"!document.querySelector('#hybrid-review').disabled && !WolfieLocal.operationBusy() && document.querySelector('#hybrid-result').textContent.includes('Локальный проверяемый шаблон: She needs an instrument.')");
   assertEquals("true",js(s,"document.querySelector('#hybrid-result').textContent.includes('Источник:') && document.querySelector('#hybrid-result').textContent.includes('Оценки и прогресс не меняются.')"));
   assertEquals("true",js(s,"WolfieAndroid.loadProgress()===window.cp98ProgressBefore"));
   android.util.Log.i("WolfieCp98Integrated","CP98_INTEGRATED_PASS 15 unsupported inputs explicitly rejected; actual T5 supported control; actual Qwen source-grounded UI; progress unchanged");
  }
 }
}
