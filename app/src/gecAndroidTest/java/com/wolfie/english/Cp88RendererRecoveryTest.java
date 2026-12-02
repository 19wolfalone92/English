package com.wolfie.english;
import android.os.Build;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebView;
import android.widget.Button;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import org.junit.Test;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
import static org.junit.Assume.assumeTrue;
import java.util.concurrent.atomic.AtomicBoolean;
@RunWith(AndroidJUnit4.class)
public class Cp88RendererRecoveryTest {
 private static View find(View v,Class<?> type){if(type.isInstance(v))return v;if(v instanceof ViewGroup){ViewGroup g=(ViewGroup)v;for(int i=0;i<g.getChildCount();i++){View x=find(g.getChildAt(i),type);if(x!=null)return x;}}return null;}
 private static String js(ActivityScenario<MainActivity>s,String code)throws Exception{return DeviceQualificationTest.js(s,code);}
 @Test public void actualRendererDeathRetainsConfirmedDraftAndLesson()throws Exception{
  assumeTrue(Build.VERSION.SDK_INT>=29);
  try(ActivityScenario<MainActivity>s=ActivityScenario.launch(MainActivity.class)){
   DeviceQualificationTest.waitTrue(s,"window.WOLFIE_RECOVERY && document.querySelector('#open-foundations')");
   assertEquals("true",js(s,"document.querySelector('#open-foundations').click();document.querySelector('.course-day').click();Array.from(document.querySelectorAll('.context-tabs button')).find(b=>b.textContent==='Письмо').click();true"));
   assertEquals("true",js(s,"WOLFIE_RECOVERY.beginVoice({id:'v0123456789abcdef01234567',transcript:'He has a red coat.',topic:'Articles',digest:'a'.repeat(64),locale:'en-GB'})"));
   String saved=js(s,"WolfieAndroid.loadProgress()");
   AtomicBoolean terminated=new AtomicBoolean();s.onActivity(a->{WebView w=(WebView)find(a.findViewById(android.R.id.content),WebView.class);assertNotNull(w);assertNotNull(w.getWebViewRenderProcess());terminated.set(w.getWebViewRenderProcess().terminate());});assertTrue(terminated.get());
   AtomicBoolean clicked=new AtomicBoolean();for(int i=0;i<80&&!clicked.get();i++){s.onActivity(a->{View v=find(a.findViewById(android.R.id.content),Button.class);if(v instanceof Button&&((Button)v).getText().toString().startsWith("Интерфейс остановлен")){v.performClick();clicked.set(true);}});if(!clicked.get())Thread.sleep(250);}assertTrue("Explicit recovery control after renderer death",clicked.get());
   Thread.sleep(1000);DeviceQualificationTest.waitTrue(s,"document.querySelector('.foundation-shell') && window.WOLFIE_RECOVERY && document.querySelector('.context-tabs [aria-current=page]')?.textContent==='Письмо'");
   assertEquals(saved,js(s,"WolfieAndroid.loadProgress()"));
   assertEquals("true",js(s,"document.querySelector('#local-tools-button').click();document.querySelector('#voice-transcript').value==='He has a red coat.' && document.querySelector('#voice-topic').value==='Articles' && document.querySelector('#local-speech-lang').value==='en-GB' && document.querySelector('#voice-tutor').dataset.voiceState==='recovered'"));
   assertEquals(saved,js(s,"WolfieAndroid.loadProgress()"));android.util.Log.i("WolfieRenderer","Controlled renderer terminate; persisted lesson, draft and score bytes unchanged; no automatic replay");
  }
 }
}
