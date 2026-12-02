package com.wolfie.english;

import android.content.Context;
import android.os.*;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.json.*;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import static org.junit.Assert.*;

/** Actual installed application provider, JNI and model. All test prompts are synthetic. */
@RunWith(AndroidJUnit4.class)
public class Cp90KvQualificationTest {
 private static final String DIGEST="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db";
 private static String id(){return UUID.randomUUID().toString().replace("-","");}
 private static Context ctx(){return InstrumentationRegistry.getInstrumentation().getTargetContext();}
 private static final class Scope {final String id=id();final Binder owner=new Binder();}
 private static class Sink extends Binder {
  final StringBuilder data=new StringBuilder();
  @Override protected boolean onTransact(int code,Parcel input,Parcel reply,int flags)throws RemoteException{
   if(code!=NeuralTextProvider.TOKEN)return super.onTransact(code,input,reply,flags);
   input.enforceInterface(NeuralTextProvider.DESCRIPTOR);if(Binder.getCallingUid()!=android.os.Process.myUid())throw new SecurityException("Unexpected caller");
   String s=input.readString();synchronized(data){if(s==null||data.length()+s.length()>8192)throw new IllegalArgumentException("Output limit");data.append(s);}
   reply.writeNoException();return true;
  }
  String value(){synchronized(data){return data.toString();}}
 }
 private static void write(File f,JSONObject row)throws Exception{try(FileOutputStream o=new FileOutputStream(f,true)){o.write((row.toString()+"\n").getBytes(StandardCharsets.UTF_8));o.getFD().sync();}}
 private static JSONArray cases()throws Exception{try(InputStream in=InstrumentationRegistry.getInstrumentation().getContext().getAssets().open("cp90-neural-challenge.json")){return new JSONArray(new String(ProgressCodec.readBounded(in,1000000),StandardCharsets.UTF_8));}}
 private static Bundle call(Context c,String m,String op,Bundle a){return NeuralTextClient.call(c,m,op,a);}
 private static JSONObject run(Context c,File report,JSONObject row,String mode,Scope scope,int choices)throws Exception{
  Sink sink=new Sink();Bundle a=new Bundle();a.putString("digest",DIGEST);a.putString("prompt",row.getString(choices>0?"ordinal":"full"));a.putInt("limit",128);a.putBinder("sink",sink);a.putBoolean("cp90_trace",true);a.putInt("cp90_ordinal_choices",choices);
  if(scope!=null){a.putBoolean("cp90_cache_qualify",true);a.putString("cache_scope",scope.id);a.putBinder("cache_owner",scope.owner);}
  long start=SystemClock.elapsedRealtime();Bundle result=call(c,"generate",id(),a);boolean ok=result!=null&&result.getBoolean("ok");
  JSONObject out=new JSONObject().put("case",row.getString("id")).put("level",row.getString("level")).put("mode",mode).put("reference",choices>0?row.get("choice"):row.get("key")).put("ms",SystemClock.elapsedRealtime()-start).put("ok",ok).put("output",sink.value()).put("token_sha256",ok?result.getString("token_sha256"):JSONObject.NULL).put("tokens",ok?result.getInt("tokens"):0).put("reused",ok?result.getInt("cache_reused"):0).put("snapshot_bytes",ok?result.getInt("cache_bytes"):0);
  boolean valid=false,strict=false;try{JSONObject answer=new JSONObject(sink.value());String key=choices>0?"choice":"id";Object value=answer.get(key);valid=answer.length()==1&&(choices>0?(value instanceof Number&&((Number)value).intValue()>=0&&((Number)value).intValue()<=choices&&((Number)value).doubleValue()==((Number)value).intValue()):value==JSONObject.NULL||value instanceof String&&row.getJSONArray("source_ids").toString().contains(JSONObject.quote((String)value)));strict=valid&&out.get("reference").equals(value);}catch(JSONException ignored){}
  out.put("valid",valid).put("strict",strict);write(report,out);return out;
 }
 private static boolean parity(JSONObject a,JSONObject b)throws Exception{return a.getBoolean("ok")&&b.getBoolean("ok")&&a.getString("token_sha256").equals(b.getString("token_sha256"))&&a.getString("output").equals(b.getString("output"))&&a.getInt("tokens")==b.getInt("tokens");}
 private static void clear(Context c,Scope s){Bundle a=new Bundle();a.putString("cache_scope",s.id);a.putBinder("cache_owner",s.owner);call(c,"clear-cache",id(),a);}
 @Test public void actualModelCacheParityAndConstrainedChoice()throws Exception{
  Context c=ctx();assertFalse("Do not distribute an unqualified default cache",LocalModel.KV_CACHE_QUALIFIED);File report=new File(c.getFilesDir(),"cp90-neural.jsonl");if(report.exists()&&!report.delete())throw new IOException("Report exists");
  String progress=new ProgressVault(c).load();JSONArray cases=cases();assertEquals(12,cases.length());int mismatch=0,failures=0,hits=0;Scope scope=new Scope();
  // Baseline first, then cold and warm request of identical tokens within one live scope.
  for(int i=0;i<cases.length();i++){
   JSONObject row=cases.getJSONObject(i);JSONObject baseline=run(c,report,row,"baseline",null,0);JSONObject cold=run(c,report,row,"cache-cold",scope,0);JSONObject warm=run(c,report,row,"cache-warm",scope,0);
   if(!parity(baseline,cold)||!parity(baseline,warm))mismatch++;
   if(warm.getInt("reused")>0)hits++;
   if(baseline.getInt("reused")!=0||baseline.getInt("snapshot_bytes")!=0)failures++;
   for(JSONObject z:new JSONObject[]{baseline,cold,warm})if(!z.getBoolean("ok")||z.getInt("snapshot_bytes")>16*1024*1024||z.getInt("reused")%64!=0)failures++;
   JSONObject ordinal=run(c,report,row,"ordinal-constrained",null,3);if(!ordinal.getBoolean("ok"))failures++;
  }
  JSONObject row=cases.getJSONObject(0);JSONObject first=run(c,report,row,"scope-first",scope,0);Scope other=new Scope();JSONObject changed=run(c,report,row,"scope-changed",other,0);assertEquals("New scope may not reuse old KV",0,changed.getInt("reused"));assertTrue(parity(first,changed));
  // Same UUID with a different Binder owner must also invalidate.
  Bundle wrongOwner=new Bundle();wrongOwner.putString("cache_scope",other.id);wrongOwner.putBinder("cache_owner",new Binder());call(c,"clear-cache",id(),wrongOwner);
  JSONObject afterWrong=run(c,report,row,"wrong-owner-clear-ignored",other,0);assertTrue(afterWrong.getInt("reused")>0);
  clear(c,other);JSONObject afterClear=run(c,report,row,"explicit-clear",other,0);assertEquals(0,afterClear.getInt("reused"));assertTrue(parity(first,afterClear));
  // A real GEC call between generations must leave only the bounded snapshot, not a loaded context.
  Bundle g=new Bundle();g.putString("input","We has three small dogs.");g.putBinder("owner",new Binder());Bundle corrected=call(c,"gec",id(),g);assertNotNull(corrected);assertTrue(corrected.getBoolean("ok"));
  JSONObject afterGec=run(c,report,row,"after-gec",other,0);assertTrue(parity(first,afterGec));assertTrue(afterGec.getInt("reused")>0);
  // Different suffix within the same session: reuse only matching complete token blocks.
  JSONObject changedPrompt=new JSONObject(row.toString()).put("id","c01-tail").put("full",row.getString("full")+"\nReturn the JSON object only.");
  JSONObject changedTail=run(c,report,changedPrompt,"changed-tail",other,0);assertTrue(changedTail.getInt("reused")>0);
  JSONObject changedTailCold=run(c,report,changedPrompt,"changed-tail-baseline",null,0);assertTrue(parity(changedTail,changedTailCold));
  JSONObject prime=run(c,report,row,"before-cancel",other,0);assertTrue(prime.getInt("snapshot_bytes")>0);
  String op=id();AtomicBoolean cancelled=new AtomicBoolean();Sink stopping=new Sink(){@Override protected boolean onTransact(int code,Parcel input,Parcel reply,int flags)throws RemoteException{
   if(code==NeuralTextProvider.TOKEN&&cancelled.compareAndSet(false,true)){Bundle r=call(c,"cancel",op,null);if(r==null||!r.getBoolean("ok"))throw new IllegalStateException("Cancellation not acknowledged");}
   return super.onTransact(code,input,reply,flags);
  }};
  Bundle args=new Bundle();args.putString("digest",DIGEST);args.putString("prompt",row.getString("full"));args.putInt("limit",128);args.putBinder("sink",stopping);args.putString("cache_scope",other.id);args.putBinder("cache_owner",other.owner);args.putBoolean("cp90_cache_qualify",true);
  Bundle cancelledResult=call(c,"generate",op,args);assertTrue(cancelled.get());assertTrue(cancelledResult==null||!cancelledResult.getBoolean("ok"));
  JSONObject afterCancel=run(c,report,row,"after-cancel",other,0);assertEquals(0,afterCancel.getInt("reused"));assertTrue(parity(prime,afterCancel));
  Bundle wrong=new Bundle(args);wrong.putString("digest","0000000000000000000000000000000000000000000000000000000000000000");wrong.putBinder("sink",new Sink());Bundle wrongResult=call(c,"generate",id(),wrong);assertTrue(wrongResult==null||!wrongResult.getBoolean("ok"));
  JSONObject afterWrongModel=run(c,report,row,"after-wrong-digest",other,0);assertEquals(0,afterWrongModel.getInt("reused"));assertTrue(parity(prime,afterWrongModel));
  int beforePid=call(c,"identity",id(),null).getInt("pid"),main=android.os.Process.myPid();
  Bundle expire=new Bundle();expire.putString("input","We has three small dogs.");expire.putBinder("owner",new Binder());expire.putBoolean("cp89_test_deadline",true);
  Bundle killed=call(c,"gec",id(),expire);assertTrue(killed==null||!killed.getBoolean("ok"));int nextPid=0;long until=SystemClock.elapsedRealtime()+15000;
  do{try{Bundle result=call(c,"identity",id(),null);if(result!=null)nextPid=result.getInt("pid");}catch(RuntimeException ignored){}if(nextPid>0&&nextPid!=beforePid)break;Thread.sleep(250);}while(SystemClock.elapsedRealtime()<until);
  assertTrue(nextPid>0);assertNotEquals(beforePid,nextPid);assertEquals(main,android.os.Process.myPid());
  JSONObject afterDeath=run(c,report,row,"after-worker-death",other,0);assertEquals(0,afterDeath.getInt("reused"));assertTrue(parity(prime,afterDeath));
  clear(c,other);assertEquals(progress,new ProgressVault(c).load());write(report,new JSONObject().put("summary",true).put("cases",cases.length()).put("cache_hits",hits).put("parity_failures",mismatch).put("execution_failures",failures).put("scope_clear_switch_cancel_digest_worker_death",true));
  assertEquals("Actual execution failures",0,failures);assertEquals("Any exact token/text mismatch disables optimization",0,mismatch);assertEquals("All long identical prompts should hit",cases.length(),hits);
 }
}
