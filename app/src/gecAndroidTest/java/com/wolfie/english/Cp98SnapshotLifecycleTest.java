package com.wolfie.english;
import android.content.Context;
import android.os.*;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.json.JSONObject;
import java.util.UUID;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class Cp98SnapshotLifecycleTest {
 private static final String DIGEST="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db";
 private static String id(){return UUID.randomUUID().toString().replace("-","");}
 private static final class Scope {final String id;final Binder owner=new Binder();Scope(){this(Cp98SnapshotLifecycleTest.id());}Scope(String id){this.id=id;}}
 private static class Sink extends Binder{
  final StringBuilder output=new StringBuilder();
  @Override protected boolean onTransact(int code,Parcel in,Parcel reply,int flags)throws RemoteException{
   if(code!=NeuralTextProvider.TOKEN)return super.onTransact(code,in,reply,flags);
   in.enforceInterface(NeuralTextProvider.DESCRIPTOR);if(Binder.getCallingUid()!=android.os.Process.myUid())throw new SecurityException();
   String t=in.readString();synchronized(output){if(t==null||output.length()+t.length()>8192)throw new IllegalArgumentException();output.append(t);}
   reply.writeNoException();return true;
  }
  String value(){synchronized(output){return output.toString();}}
 }
 private static Bundle call(Context c,String m,String op,Bundle a){return NeuralTextClient.call(c,m,op,a);}
 private static Bundle inspect(Context c){Bundle a=new Bundle();a.putBoolean("cp97_model_inspect",true);return call(c,"identity",id(),a);}
 private static Bundle args(String prompt,int mode,Scope s,Sink sink){
  Bundle a=new Bundle();a.putString("digest",DIGEST);a.putString("prompt",prompt);a.putInt("limit",32);a.putBinder("sink",sink);a.putBoolean("cp90_trace",true);a.putBoolean("cp97_model_qualify",true);a.putInt("cp97_model_mode",mode);
  if(s!=null){a.putString("cache_scope",s.id);a.putBinder("cache_owner",s.owner);}
  if(mode>=3)a.putBoolean("cp90_cache_qualify",true);
  return a;
 }
 private static JSONObject run(Context c,String label,String prompt,int mode,Scope s,int modelHit,int ctxHit,boolean kvHit)throws Exception{
  Sink sink=new Sink();long t=SystemClock.elapsedRealtime();Bundle r=call(c,"generate",id(),args(prompt,mode,s,sink));long ms=SystemClock.elapsedRealtime()-t;
  assertNotNull(r);assertTrue(r.getString("value"),r.getBoolean("ok"));
  JSONObject out=new JSONObject().put("case",label).put("mode",mode).put("ms",ms).put("token_sha256",r.getString("token_sha256")).put("output",sink.value()).put("tokens",r.getInt("tokens")).put("model_hit",r.getInt("model_hit",-1)).put("context_hit",r.getInt("context_hit",-1)).put("cache_reused",r.getInt("cache_reused")).put("cache_bytes",r.getInt("cache_bytes")).put("resident",r.getBoolean("model_resident")).put("pss_kib",r.getLong("worker_pss_kib")).put("rss_kib",r.getLong("worker_rss_kib",-1)).put("native_heap_bytes",r.getLong("worker_native_heap_bytes")).put("pid",r.getInt("worker_pid"));
  android.util.Log.i("WolfieCp98Lifecycle","CP98_LIFECYCLE "+out);
  assertEquals(label,modelHit,out.getInt("model_hit"));assertEquals(label,ctxHit,out.getInt("context_hit"));assertFalse(label+" E/OFF must not retain model",out.getBoolean("resident"));assertEquals(label,kvHit,out.getInt("cache_reused")>0);assertTrue(out.getInt("cache_bytes")<=16*1024*1024);if(mode==4)assertTrue(label+" snapshot exists",out.getInt("cache_bytes")>0);
  return out;
 }
 private static void parity(JSONObject a,JSONObject b)throws Exception{assertEquals(a.getString("token_sha256"),b.getString("token_sha256"));assertEquals(a.getString("output"),b.getString("output"));assertEquals(a.getInt("tokens"),b.getInt("tokens"));}
 private static void clear(Context c,Scope s){Bundle a=new Bundle();a.putString("cache_scope",s.id);a.putBinder("cache_owner",s.owner);call(c,"clear-cache",id(),a);}
 @Test public void actualBoundedModelAndContextReuse()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();assertFalse(LocalModel.KV_CACHE_QUALIFIED);
  String prefix="For this English practice, do not reproduce the instructions. Respond with one short grammatical sentence. Use an ordinary word, not a quotation. Here is context for the lesson: We study at a school near a river. The classroom has a window and a table. The teacher explains how people use simple sentences in daily life. Think about articles, word order, singular and plural nouns, and the present tense. The learner asks for a very short response. ";
  String p=prefix+"Say: The book is on the table.",q=prefix+"Say: A pen is on the desk.";
  Scope s=new Scope();
  JSONObject ap=run(c,"OFF_P",p,0,null,0,0,false),aq=run(c,"OFF_Q",q,0,null,0,0,false);
  parity(ap,run(c,"E_P_COLD",p,4,s,0,0,false));
  parity(ap,run(c,"E_P_WARM",p,4,s,0,0,true));
  parity(aq,run(c,"E_Q_CHANGED_SAME_SCOPE",q,4,s,0,0,false));
  parity(aq,run(c,"E_Q_WARM",q,4,s,0,0,true));
  parity(ap,run(c,"E_P_REVERTED",p,4,s,0,0,false));
  Scope otherOwner=new Scope(s.id);
  parity(ap,run(c,"E_SAME_ID_OTHER_OWNER",p,4,otherOwner,0,0,false));
  clear(c,s); // old owner is not allowed to clear the new owner's lease
  parity(ap,run(c,"E_OLD_OWNER_CLEAR_REJECTED",p,4,otherOwner,0,0,true));
  clear(c,otherOwner);
  parity(ap,run(c,"E_OWNER_CLEAR",p,4,otherOwner,0,0,false));
  Bundle wrong=args(p,4,otherOwner,new Sink());wrong.putString("digest","0000000000000000000000000000000000000000000000000000000000000000");
  Bundle bad=call(c,"generate",id(),wrong);assertTrue(bad==null||!bad.getBoolean("ok"));
  parity(ap,run(c,"E_AFTER_WRONG_IDENTITY",p,4,otherOwner,0,0,false));
  // Real elapsed lease expiry, not a shortened test timeout or a fake clock.
  Thread.sleep(125000);
  parity(ap,run(c,"E_AFTER_EXPIRY",p,4,otherOwner,0,0,false));
  clear(c,otherOwner);
  assertFalse(inspect(c).getBoolean("model_resident"));
  android.util.Log.i("WolfieCp98Lifecycle","CP98_LIFECYCLE_SUMMARY 12 real generations; exact prompt change and reversion, owner isolation, rejected stale clear, explicit clear, invalid model, 120s expiry; all token parity");

 }
}
