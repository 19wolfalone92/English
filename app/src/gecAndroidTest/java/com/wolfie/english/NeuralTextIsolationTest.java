package com.wolfie.english;
import android.content.Context;
import android.os.Bundle;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.util.UUID;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class NeuralTextIsolationTest {
 private static String id(){return UUID.randomUUID().toString().replace("-","");}
 private static Bundle call(Context c,String m,String id,Bundle args){return c.getContentResolver().call(NeuralTextProvider.uri(c),m,id,args);}
 @Test public void actualSeparatePidCancellationAndGec()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();
  Bundle identity=call(c,"identity",id(),null);
  assertNotNull(identity);assertTrue(identity.getBoolean("ok"));int pid=identity.getInt("pid");
  assertTrue(pid>0);assertNotEquals(android.os.Process.myPid(),pid);
  Bundle args=new Bundle();args.putString("input","We has three small dogs.");
  assertEquals("Missing operation owner",call(c,"gec",id(),args).getString("value"));
  args.putBinder("owner",new android.os.Binder());
  String cancelled=id();assertTrue(call(c,"cancel",cancelled,null).getBoolean("ok"));
  Bundle rejected=call(c,"gec",cancelled,args);assertFalse(rejected.getBoolean("ok"));assertEquals("Cancelled",rejected.getString("value"));
  assertFalse(call(c,"gec","invalid",args).getBoolean("ok"));
  Bundle result=call(c,"gec",id(),args);assertTrue(result.getString("value"),result.getBoolean("ok"));assertEquals("We have three small dogs.",result.getString("value"));
  assertEquals(pid,call(c,"identity",id(),null).getInt("pid"));
  android.util.Log.i("WolfieTextIsolation","ui_pid="+android.os.Process.myPid()+" text_pid="+pid+" actual GEC PASS pre-cancel PASS");
 }
}
