package com.wolfie.english;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class GroundedTeacherUiTest {
 private static String js(ActivityScenario<MainActivity> s,String code)throws Exception{return DeviceQualificationTest.js(s,code);}
 private static void waitFor(ActivityScenario<MainActivity> s,String e)throws Exception{
  long until=android.os.SystemClock.elapsedRealtime()+180000;
  do{if("true".equals(js(s,"Boolean("+e+")")))return;Thread.sleep(500);}while(android.os.SystemClock.elapsedRealtime()<until);
  fail("Condition: "+e);
 }
 @Test public void actualModelSourceSelectionFromUserInterface()throws Exception{
  try(ActivityScenario<MainActivity> s=ActivityScenario.launch(MainActivity.class)){
   waitFor(s,"document.readyState==='complete' && document.querySelector('#local-tools-button') && window.WOLFIE_KNOWLEDGE && window.WOLFIE_LOCAL");
   js(s,"document.querySelector('#local-tools-button').click();true");
   waitFor(s,"document.querySelector('#local-model-select')?.options.length>0");
   js(s,"document.querySelector('#local-prompt').value='Почему a и an выбираются по звуку?';document.querySelector('#local-generate').click();true");
   waitFor(s,"document.querySelector('#local-output')?.dataset.knowledgeState==='selected' || document.querySelector('#local-output')?.dataset.knowledgeState==='generating'");
   waitFor(s,"document.querySelector('#local-generate') && !document.querySelector('#local-generate').disabled");
   String state=js(s,"document.querySelector('#local-output')?.dataset.knowledgeState");
   android.util.Log.i("WolfieGroundedEvidence","state="+state+" output="+js(s,"document.querySelector('#local-output').textContent"));
   assertEquals("\"selected\"",state);
   assertEquals("true",js(s,"document.querySelector('#local-output').textContent.includes('Источник:') && /звук/i.test(document.querySelector('#local-output').textContent)"));
   js(s,"document.querySelector('#local-prompt').value='zxqvpl qzxnt';document.querySelector('#local-generate').click();true");
   waitFor(s,"document.querySelector('#local-output').textContent.includes('Не найден')");
  }
 }
}
