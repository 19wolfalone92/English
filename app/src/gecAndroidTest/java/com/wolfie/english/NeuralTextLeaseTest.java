package com.wolfie.english;
import android.content.Context;
import android.net.Uri;
import android.os.*;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.util.UUID;
import java.util.concurrent.*;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class NeuralTextLeaseTest {
 private static String id(){return UUID.randomUUID().toString().replace("-","");}
 private static Bundle call(Context c,String m,String id,Bundle args){return c.getContentResolver().call(NeuralTextProvider.uri(c),m,id,args);}
 private static final Uri PROBE=Uri.parse("content://com.wolfie.english.test.lease-probe");
 @Test public void actualRemoteOwnerDeathCancelsQwenAndAllowsRecovery()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();
  Bundle probe=c.getContentResolver().call(PROBE,"owner",null,null);assertNotNull(probe);
  IBinder owner=probe.getBinder("owner");assertNotNull(owner);assertNotEquals(android.os.Process.myPid(),probe.getInt("pid"));
  CountDownLatch dead=new CountDownLatch(1);owner.linkToDeath(dead::countDown,0);
  Bundle args=new Bundle();args.putString("digest","74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db");
  StringBuilder prompt=new StringBuilder("Explain the following English passage briefly: ");
  for(int n=0;n<40;n++)prompt.append("We learn new words and review our mistakes. ");
  args.putString("prompt",prompt.toString());args.putInt("limit",128);args.putBinder("sink",owner);
  ExecutorService ex=Executors.newSingleThreadExecutor();
  try{
   Future<Bundle> pending=ex.submit(()->call(c,"generate",id(),args));
   Thread.sleep(5000);assertFalse("Operation finished before owner death",pending.isDone());
   c.getContentResolver().call(PROBE,"terminate",null,null);
   assertTrue("Actual remote Binder death",dead.await(10,TimeUnit.SECONDS));
   Bundle result=pending.get(120,TimeUnit.SECONDS);
   assertNotNull(result);assertFalse(result.getBoolean("ok"));assertEquals("Client disconnected",result.getString("value"));
   Bundle gec=new Bundle();gec.putString("input","We has three small dogs.");gec.putBinder("owner",new Binder());
   Bundle next=call(c,"gec",id(),gec);assertTrue(next.getString("value"),next.getBoolean("ok"));assertEquals("We have three small dogs.",next.getString("value"));
   android.util.Log.i("WolfieTextLease","Actual separate owner process died; Qwen cancelled; subsequent real GEC passed");
  }finally{ex.shutdownNow();}
 }
}
