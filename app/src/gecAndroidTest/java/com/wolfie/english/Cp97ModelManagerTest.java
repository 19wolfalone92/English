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
public class Cp97ModelManagerTest {
 private static final String DIGEST="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db";
 private static String id(){return UUID.randomUUID().toString().replace("-","");}
 private static final class Scope {final String id=id();final Binder owner=new Binder();}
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
  if(mode==3)a.putBoolean("cp90_cache_qualify",true);
  return a;
 }
 private static JSONObject run(Context c,String label,String prompt,int mode,Scope s,int modelHit,int ctxHit,boolean kvHit)throws Exception{
  Sink sink=new Sink();long t=SystemClock.elapsedRealtime();Bundle r=call(c,"generate",id(),args(prompt,mode,s,sink));long ms=SystemClock.elapsedRealtime()-t;
  assertNotNull(r);assertTrue(r.getString("value"),r.getBoolean("ok"));
  JSONObject out=new JSONObject().put("case",label).put("mode",mode).put("ms",ms).put("token_sha256",r.getString("token_sha256")).put("output",sink.value()).put("tokens",r.getInt("tokens")).put("model_hit",r.getInt("model_hit",-1)).put("context_hit",r.getInt("context_hit",-1)).put("cache_reused",r.getInt("cache_reused")).put("cache_bytes",r.getInt("cache_bytes")).put("resident",r.getBoolean("model_resident")).put("pss_kib",r.getLong("worker_pss_kib")).put("rss_kib",r.getLong("worker_rss_kib",-1)).put("native_heap_bytes",r.getLong("worker_native_heap_bytes")).put("pid",r.getInt("worker_pid"));
  android.util.Log.i("WolfieCp97Manager","CP97_MANAGER "+out);
  assertEquals(label,modelHit,out.getInt("model_hit"));assertEquals(label,ctxHit,out.getInt("context_hit"));assertEquals(mode>0,out.getBoolean("resident"));assertEquals(label,kvHit,out.getInt("cache_reused")>0);assertTrue(out.getInt("cache_bytes")<=16*1024*1024);
  return out;
 }
 private static void parity(JSONObject a,JSONObject b)throws Exception{assertEquals(a.getString("token_sha256"),b.getString("token_sha256"));assertEquals(a.getString("output"),b.getString("output"));assertEquals(a.getInt("tokens"),b.getInt("tokens"));}
 private static void clear(Context c,Scope s){Bundle a=new Bundle();a.putString("cache_scope",s.id);a.putBinder("cache_owner",s.owner);call(c,"clear-cache",id(),a);}
 @Test public void actualBoundedModelAndContextReuse()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();assertFalse(LocalModel.KV_CACHE_QUALIFIED);
  String prefix="For this English practice, do not reproduce the instructions. Respond with one short grammatical sentence. Use an ordinary word, not a quotation. Here is context for the lesson: We study at a school near a river. The classroom has a window and a table. The teacher explains how people use simple sentences in daily life. Think about articles, word order, singular and plural nouns, and the present tense. The learner asks for a very short response. ";
  String p=prefix+"Say: The book is on the table.",q=prefix+"Say: A pen is on the desk.";
  Scope s=new Scope();
  JSONObject a=run(c,"A-p",p,0,null,0,0,false),aq=run(c,"A-q",q,0,null,0,0,false);
  parity(a,run(c,"B-cold",p,1,s,0,0,false));parity(aq,run(c,"B-warm-other-prompt",q,1,s,1,0,false));
  parity(a,run(c,"C-cold",p,2,s,0,0,false));parity(aq,run(c,"C-cleared-context-other-prompt",q,2,s,1,1,false));
  parity(a,run(c,"D-cold",p,3,s,0,0,false));parity(a,run(c,"D-warm",p,3,s,1,1,true));
  Scope other=new Scope();parity(aq,run(c,"D-new-scope",q,3,other,0,0,false));
  clear(c,other);assertFalse(inspect(c).getBoolean("model_resident"));
  parity(a,run(c,"B-after-explicit-clear",p,1,s,0,0,false));
  Bundle wrong=args(p,1,s,new Sink());wrong.putString("digest","0000000000000000000000000000000000000000000000000000000000000000");
  Bundle bad=call(c,"generate",id(),wrong);assertTrue(bad==null||!bad.getBoolean("ok"));assertFalse(inspect(c).getBoolean("model_resident"));
  parity(a,run(c,"B-after-wrong-identity",p,1,s,0,0,false));
  Bundle g=new Bundle();g.putString("input","We has three small dogs.");g.putBinder("owner",new Binder());Bundle corrected=call(c,"gec",id(),g);assertNotNull(corrected);assertTrue(corrected.getBoolean("ok"));assertFalse(inspect(c).getBoolean("model_resident"));
  android.util.Log.i("WolfieCp97Manager","CP97_MANAGER_SUMMARY exact token and output parity; fresh scopes; explicit eviction; invalid model; real GEC eviction. No simulated memory-pressure claim.");
 }
}
