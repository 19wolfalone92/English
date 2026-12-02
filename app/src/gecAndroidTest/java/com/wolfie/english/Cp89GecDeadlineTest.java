package com.wolfie.english;
import android.content.Context;
import android.os.*;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.util.UUID;
import java.util.concurrent.*;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class Cp89GecDeadlineTest {
 private static String id(){return UUID.randomUUID().toString().replace("-","");}
 private static Bundle call(Context c,String m,Bundle a){return c.getContentResolver().call(NeuralTextProvider.uri(c),m,id(),a);}
 private static Bundle args(boolean test){Bundle b=new Bundle();b.putString("input","We has three small dogs.");b.putBinder("owner",new Binder());b.putBoolean("cp89_test_deadline",test);return b;}
 @Test public void actualDeadlineKillsOnlyWorkerAndExplicitRetryWorks()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();
  assertTrue((c.getApplicationInfo().flags&android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)!=0);
  String before=new ProgressVault(c).load();assertNotNull(before);
  int main=android.os.Process.myPid();Bundle identity=call(c,"identity",null);assertNotNull(identity);int oldPid=identity.getInt("pid");assertTrue(oldPid>0);assertNotEquals(main,oldPid);
  Bundle first=call(c,"gec",args(false));assertNotNull(first);assertTrue(first.getString("value"),first.getBoolean("ok"));assertEquals("We have three small dogs.",first.getString("value"));
  ExecutorService ex=Executors.newSingleThreadExecutor();try{
   Future<Bundle> killed=ex.submit(()->{try{return call(c,"gec",args(true));}catch(RuntimeException expected){return null;}});
   Bundle timeout=killed.get(30,TimeUnit.SECONDS);assertTrue("Expired request must not succeed",timeout==null||!timeout.getBoolean("ok"));
   int newPid=0;long limit=SystemClock.elapsedRealtime()+15000;do{try{Bundle b=call(c,"identity",null);if(b!=null)newPid=b.getInt("pid");}catch(RuntimeException ignored){}if(newPid>0&&newPid!=oldPid)break;Thread.sleep(250);}while(SystemClock.elapsedRealtime()<limit);
   assertTrue(newPid>0);assertNotEquals(oldPid,newPid);assertNotEquals(main,newPid);
   Bundle next=call(c,"gec",args(false));assertNotNull(next);assertTrue(next.getString("value"),next.getBoolean("ok"));assertEquals("We have three small dogs.",next.getString("value"));
   assertEquals(main,android.os.Process.myPid());assertEquals(before,new ProgressVault(c).load());
   android.util.Log.i("WolfieGecDeadline","Controlled short deadline: worker PID changed; main PID and progress unchanged; explicit actual GEC retry PASS");
  }finally{ex.shutdownNow();}
 }
}
