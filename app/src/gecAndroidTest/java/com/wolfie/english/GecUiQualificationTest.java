package com.wolfie.english;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import org.junit.Test;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class GecUiQualificationTest {
 private static String js(ActivityScenario<MainActivity> s,String code)throws Exception{return DeviceQualificationTest.js(s,code);}
 private static void waitFor(ActivityScenario<MainActivity> s,String e)throws Exception{
  long deadline=android.os.SystemClock.elapsedRealtime()+120000;
  do{if("true".equals(js(s,"Boolean("+e+")")))return;Thread.sleep(500);}while(android.os.SystemClock.elapsedRealtime()<deadline);
  fail("UI condition: "+e);
 }
 @Test public void actualOfflineWebViewT5Bridge()throws Exception{
  try(ActivityScenario<MainActivity> s=ActivityScenario.launch(MainActivity.class)){
   waitFor(s,"document.readyState==='complete' && document.querySelector('#local-tools-button') && window.WOLFIE_HYBRID_UI && window.WOLFIE_LOCAL");
   js(s,"document.querySelector('#local-tools-button').click();true");
   waitFor(s,"document.querySelector('#hybrid-gec') && WolfieLocal.gecAvailable()");
   js(s,"window.cp84ProgressBefore=WolfieAndroid.loadProgress();document.querySelector('#hybrid-input').value='We has three small dogs.';document.querySelector('#hybrid-gec').click();true");
   waitFor(s,"!document.querySelector('#hybrid-gec').disabled && document.querySelector('#hybrid-gec-result').textContent.includes('We have three small dogs.')");
   assertEquals("true",js(s,"WolfieAndroid.loadProgress()===window.cp84ProgressBefore"));
   js(s,"document.querySelector('#hybrid-input').value='I bought two books yesterday.';document.querySelector('#hybrid-gec').click();true");
   waitFor(s,"!document.querySelector('#hybrid-gec').disabled && document.querySelector('#hybrid-gec-result').textContent.includes('не предложила изменения')");
   js(s,"document.querySelector('#hybrid-input').value='We has three small dogs.';document.querySelector('#hybrid-gec').click();document.querySelector('#hybrid-cancel').click();true");
   waitFor(s,"document.querySelector('#hybrid-gec-result').textContent.includes('отменён')");
   waitFor(s,"!WolfieLocal.operationBusy()");
   js(s,"document.querySelector('#hybrid-gec').click();true");
   waitFor(s,"!document.querySelector('#hybrid-gec').disabled && document.querySelector('#hybrid-gec-result').textContent.includes('We have three small dogs.')");
   assertEquals("true",js(s,"WolfieAndroid.loadProgress()===window.cp84ProgressBefore"));
   js(s,"document.querySelector(\'#hybrid-gec-save\').click();true");
   waitFor(s,"JSON.parse(WolfieAndroid.loadProgress()).gecLast.proposal===\'We have three small dogs.\'");
   assertEquals("true",js(s,"JSON.parse(WolfieAndroid.loadProgress()).gecLast.status===\'unverified\'"));
  }
  try(ActivityScenario<MainActivity> s=ActivityScenario.launch(MainActivity.class)){
   waitFor(s,"document.querySelector(\'#local-tools-button\') && window.WOLFIE_HYBRID_UI");
   js(s,"document.querySelector(\'#local-tools-button\').click();true");
   waitFor(s,"document.querySelector(\'#hybrid-gec-history\').textContent.includes(\'We have three small dogs.\')");
  }
 }
}
