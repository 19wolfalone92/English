package com.wolfie.english;

import android.app.ActivityManager;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import java.io.*;
import java.util.LinkedHashSet;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.ScheduledThreadPoolExecutor;

/** Private text worker. WebView never loads the Qwen/ONNX execution runtimes.
 * One admitted heavy operation; synchronous bounded token callback; no network or progress writes.
 * Cancellation before admission and during generation is fail-closed. */
public final class NeuralTextProvider extends ContentProvider {
 private static final Object LOCK=new Object();
 private static final LinkedHashSet<String> CANCELLED=new LinkedHashSet<>();
 private static Operation active;
 private static boolean quarantined;
 private static final ScheduledThreadPoolExecutor GEC_TIMER=new ScheduledThreadPoolExecutor(1,r->{Thread t=new Thread(r,"wolfie-gec-deadline");t.setDaemon(true);return t;});
 static {GEC_TIMER.setRemoveOnCancelPolicy(true);}
 private static final ScheduledThreadPoolExecutor CACHE_TIMER=new ScheduledThreadPoolExecutor(1,r->{Thread t=new Thread(r,"wolfie-kv-expiry");t.setDaemon(true);return t;});
 static {CACHE_TIMER.setRemoveOnCancelPolicy(true);}
 private static CacheLease cacheLease;
 private static ModelLease modelLease;
 private static final class ModelLease implements IBinder.DeathRecipient{
  final String scope;final IBinder owner;final int mode;java.util.concurrent.ScheduledFuture<?> expiry;
  ModelLease(String s,IBinder o,int m){scope=s;owner=o;mode=m;}
  public void binderDied(){synchronized(LOCK){if(modelLease==this)clearModelLeaseLocked();}}
 }
 private static void clearModelLeaseLocked(){
  ModelLease old=modelLease;modelLease=null;
  if(old!=null){if(old.expiry!=null)old.expiry.cancel(false);try{old.owner.unlinkToDeath(old,0);}catch(java.util.NoSuchElementException ignored){}}
  LocalModel.evictModel();
 }
 private static String managerScope(Bundle a,int mode){
  synchronized(LOCK){
   if(mode==0){clearModelLeaseLocked();return null;}
   String s=a.getString("cache_scope");IBinder o=a.getBinder("cache_owner");
   if(s==null||!s.matches("[0-9a-f]{32}")||o==null||!o.isBinderAlive()){clearModelLeaseLocked();throw new IllegalArgumentException("Invalid manager lease");}
   if(modelLease==null||!modelLease.scope.equals(s)||!modelLease.owner.equals(o)||modelLease.mode!=mode){
    clearModelLeaseLocked();ModelLease l=new ModelLease(s,o,mode);
    try{o.linkToDeath(l,0);}catch(RemoteException ex){throw new IllegalArgumentException("Dead manager owner");}
    modelLease=l;
    if(!o.isBinderAlive()){clearModelLeaseLocked();throw new IllegalArgumentException("Dead manager owner");}
   }
   if(modelLease.expiry!=null)modelLease.expiry.cancel(false);ModelLease current=modelLease;
   current.expiry=CACHE_TIMER.schedule(()->{synchronized(LOCK){if(modelLease==current)clearModelLeaseLocked();}},120,java.util.concurrent.TimeUnit.SECONDS);
   return s;
  }
 }
 private static void managerStats(Bundle b){
  b.putBoolean("model_resident",LocalModel.modelResident());b.putInt("worker_pid",android.os.Process.myPid());
  b.putLong("worker_pss_kib",Debug.getPss());b.putLong("worker_native_heap_bytes",Debug.getNativeHeapAllocatedSize());
  try(BufferedReader r=new BufferedReader(new FileReader("/proc/self/status"))){String l;while((l=r.readLine())!=null)if(l.startsWith("VmRSS:")){b.putLong("worker_rss_kib",Long.parseLong(l.replaceAll("[^0-9]","")));break;}}catch(Exception ignored){}
 }
 private static final class CacheLease implements IBinder.DeathRecipient {
  final String scope;final IBinder owner;java.util.concurrent.ScheduledFuture<?> expiry;
  CacheLease(String scope,IBinder owner){this.scope=scope;this.owner=owner;}
  public void binderDied(){synchronized(LOCK){if(cacheLease==this)clearLeaseLocked();}}
 }
 private static void clearLeaseLocked(){
  CacheLease old=cacheLease;cacheLease=null;
  if(old!=null){if(old.expiry!=null)old.expiry.cancel(false);try{old.owner.unlinkToDeath(old,0);}catch(java.util.NoSuchElementException ignored){}}
  LocalModel.clearCache();
 }
 private static String cacheScope(Bundle args,boolean debug){
  synchronized(LOCK){
   String scope=args.getString("cache_scope");IBinder owner=args.getBinder("cache_owner");
   boolean enabled=LocalModel.KV_CACHE_QUALIFIED||(debug&&args.getBoolean("cp90_cache_qualify",false));
   if(!enabled||scope==null||!scope.matches("[0-9a-f]{32}")||owner==null||!owner.isBinderAlive()){clearLeaseLocked();return null;}
   if(cacheLease==null||!cacheLease.scope.equals(scope)||!cacheLease.owner.equals(owner)){
    clearLeaseLocked();CacheLease next=new CacheLease(scope,owner);
    try{owner.linkToDeath(next,0);}catch(RemoteException dead){return null;}cacheLease=next;
    if(!owner.isBinderAlive()){clearLeaseLocked();return null;}
   }
   if(cacheLease.expiry!=null)cacheLease.expiry.cancel(false);
   CacheLease current=cacheLease;current.expiry=CACHE_TIMER.schedule(()->{synchronized(LOCK){if(cacheLease==current)clearLeaseLocked();}},120,java.util.concurrent.TimeUnit.SECONDS);
   return scope;
  }
 }
 private static boolean textWorker(Context c){
  String expected=c.getPackageName()+":neural_text";
  if(Build.VERSION.SDK_INT>=28)return expected.equals(android.app.Application.getProcessName());
  try(InputStream in=new FileInputStream("/proc/self/cmdline")){
   ByteArrayOutputStream name=new ByteArrayOutputStream();int n;
   while(name.size()<256&&(n=in.read())>0)name.write(n);
   return expected.equals(name.toString("UTF-8"));
  }catch(IOException ex){return false;}
 }
 private static void expireGec(Operation op){
  synchronized(LOCK){
   if(active!=op)return;
   // Fail closed; do not admit work into a process with unresolved native execution.
   quarantined=true;op.stopped.set(true);clearLeaseLocked();clearModelLeaseLocked();
   android.util.Log.e("WolfieGecDeadline","Native GEC deadline exceeded; terminating only text worker pid="+android.os.Process.myPid());
   android.os.Process.killProcess(android.os.Process.myPid());
  }
 }
 static final String DESCRIPTOR="com.wolfie.english.NeuralTextSink";
 static final int TOKEN=IBinder.FIRST_CALL_TRANSACTION;
 private static final class Operation {
  final String id; final AtomicBoolean stopped=new AtomicBoolean(), ownerDead=new AtomicBoolean();
  LocalModel model;
  Operation(String id){this.id=id;}
 }
 static Uri uri(Context c){return Uri.parse("content://"+c.getPackageName()+".neural-text");}
 static Bundle reply(boolean ok,String value){Bundle b=new Bundle();b.putBoolean("ok",ok);b.putString("value",value);return b;}
 @Override public boolean onCreate(){return true;}
 private static void disconnect(Operation op){
  synchronized(LOCK){if(active!=op)return;op.ownerDead.set(true);op.stopped.set(true);if(op.model!=null)op.model.cancel();clearLeaseLocked();clearModelLeaseLocked();}
  android.util.Log.w("WolfieTextProcess","owner-death; cancellation requested pid="+android.os.Process.myPid());
 }
 private static void cancel(String id){
  synchronized(LOCK){
   if(active!=null&&id.equals(active.id)){active.stopped.set(true);if(active.model!=null)active.model.cancel();clearLeaseLocked();clearModelLeaseLocked();}
   else {CANCELLED.add(id);while(CANCELLED.size()>32)CANCELLED.remove(CANCELLED.iterator().next());}
  }
 }
 @Override public void onTrimMemory(int level){
  super.onTrimMemory(level);
  if(level==ComponentCallbacks2.TRIM_MEMORY_RUNNING_CRITICAL||level>=ComponentCallbacks2.TRIM_MEMORY_COMPLETE){
   synchronized(LOCK){if(active!=null){active.stopped.set(true);if(active.model!=null)active.model.cancel();}clearLeaseLocked();clearModelLeaseLocked();}
  }
 }
 private static void token(IBinder sink,String value){
  if(value==null||value.length()>4096)throw new IllegalArgumentException("Token limit");
  Parcel data=Parcel.obtain(),response=Parcel.obtain();
  try{data.writeInterfaceToken(DESCRIPTOR);data.writeString(value);
   if(!sink.transact(TOKEN,data,response,0))throw new IllegalStateException("Sink unavailable");
   response.readException();
  }catch(RemoteException ex){throw new IllegalStateException("Sink disconnected");}
  finally{data.recycle();response.recycle();}
 }
 private static void requireHeadroom(Context c,File model)throws IOException{
  if(!model.isFile())throw new IOException("Model unavailable");
  ActivityManager am=(ActivityManager)c.getSystemService(Context.ACTIVITY_SERVICE);
  ActivityManager.MemoryInfo info=new ActivityManager.MemoryInfo();am.getMemoryInfo(info);
  long required=model.length()+768L*1024*1024+Math.max(0L,info.threshold);
  android.util.Log.i("WolfieMemoryGate","available="+info.availMem+" threshold="+info.threshold+" model="+model.length()+" required="+required+" low="+info.lowMemory);
  if(info.lowMemory||info.availMem<required)throw new IOException("Insufficient available RAM");
 }
 @Override public Bundle call(String method,String id,Bundle args){
  Context c=getContext();
  if(c==null||Binder.getCallingUid()!=android.os.Process.myUid()||id==null||!id.matches("[0-9a-f]{32}"))return reply(false,"Rejected");
  if("identity".equals(method)){Bundle b=reply(true,"");b.putInt("pid",android.os.Process.myPid());if((c.getApplicationInfo().flags&android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)!=0&&args!=null&&args.getBoolean("cp97_model_inspect"))managerStats(b);return b;}
  if("cancel".equals(method)){cancel(id);return reply(true,"");}
  if("clear-cache".equals(method)){synchronized(LOCK){if(cacheLease!=null&&args!=null&&cacheLease.scope.equals(args.getString("cache_scope"))&&cacheLease.owner.equals(args.getBinder("cache_owner")))clearLeaseLocked();if(modelLease!=null&&args!=null&&modelLease.scope.equals(args.getString("cache_scope"))&&modelLease.owner.equals(args.getBinder("cache_owner")))clearModelLeaseLocked();}return reply(true,"");}
  if(!"gec".equals(method)&&!"generate".equals(method))return reply(false,"Unknown operation");
  Operation op=new Operation(id);
  synchronized(LOCK){
   if(quarantined)return reply(false,"Text worker quarantined");
   if(CANCELLED.remove(id))return reply(false,"Cancelled");
   if(active!=null)return reply(false,"Text engine busy");
   active=op;
  }
  android.util.Log.i("WolfieTextProcess","operation="+method+" pid="+android.os.Process.myPid());
  IBinder owner=null;boolean linked=false,successfulGeneration=false;GecDeadline deadline=null;
  IBinder.DeathRecipient death=()->disconnect(op);
  try{
   if(args==null||op.stopped.get())return reply(false,"Cancelled or missing input");
   // A real Binder from the calling UI process covers hashing, model load and prefill,
   // not merely the first token callback. No new task survives a dead owner.
   owner=args.getBinder("gec".equals(method)?"owner":"sink");
   if(owner==null)return reply(false,"Missing operation owner");
   try{owner.linkToDeath(death,0);linked=true;}catch(RemoteException dead){disconnect(op);return reply(false,"Client disconnected");}
   if(!owner.isBinderAlive()){disconnect(op);return reply(false,"Client disconnected");}
   if("gec".equals(method)){
    synchronized(LOCK){clearModelLeaseLocked();}
    String input=args.getString("input");
    if(input==null||input.length()>1024)return reply(false,"Invalid input");
    long operation=PerfTrace.now();long store=PerfTrace.now();File dir=GecModelStore.ensure(c,op.stopped::get);PerfTrace.end("gec_store",store);
    if(!textWorker(c))return reply(false,"Unexpected text process");
    // Only the private debuggable instrumentation caller can shorten the timer.
    // QA/release always use the reviewed production bound; model-store publication is outside the kill window.
    boolean test=(c.getApplicationInfo().flags&android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)!=0&&args.getBoolean("cp89_test_deadline",false);
    deadline=new GecDeadline(GEC_TIMER,test?1L:GecDeadline.LIMIT_MS,()->expireGec(op));
    long load=PerfTrace.now();try(GecEngine gec=new GecEngine(dir)){
     PerfTrace.end("gec_load",load);long inference=PerfTrace.now();String value=gec.propose(input,op.stopped::get);PerfTrace.end("gec_inference",inference);PerfTrace.end("gec_complete",operation);
     return op.ownerDead.get()?reply(false,"Client disconnected"):op.stopped.get()?reply(false,"Cancelled"):reply(true,value);
    }
   }
   String digest=args.getString("digest"),prompt=args.getString("prompt");
   int limit=args.getInt("limit",0);IBinder sink=args.getBinder("sink");
   if(!AudioCatalog.hash(digest)||prompt==null||limit<1||limit>256||sink==null)return reply(false,"Invalid generation arguments");
   File f=new File(new File(c.getFilesDir(),"local-models"),digest+".gguf");
   requireHeadroom(c,f);
   LocalModel model=new LocalModel();GenerationControl.Ticket ticket;
   synchronized(LOCK){if(op.stopped.get())return reply(false,op.ownerDead.get()?"Client disconnected":"Cancelled");op.model=model;ticket=model.prepare();}
   boolean debug=(c.getApplicationInfo().flags&android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)!=0;
   int managerMode=debug&&args.getBoolean("cp97_model_qualify",false)?args.getInt("cp97_model_mode",0):0;
   if(managerMode<0||managerMode>4||(managerMode>0&&(!digest.equals("74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db")||f.length()!=491400032L)))return reply(false,"Invalid experimental model identity");
   String managerScope=managerScope(args,managerMode);
   String scope=cacheScope(args,debug);boolean trace=debug&&args.getBoolean("cp90_trace",false);int focusChoices=args.getInt("teacher_focus_choices",0);
   if(focusChoices!=0&&focusChoices!=2)return reply(false,"Invalid teacher focus bound");
   int choices=focusChoices==2?2:debug?args.getInt("cp90_ordinal_choices",0):0;
   if((managerMode==3||managerMode==4)&&!java.util.Objects.equals(scope,managerScope))return reply(false,"Manager KV lease mismatch");
   if(choices<0||choices>3)return reply(false,"Invalid choices");
   long operation=PerfTrace.now();AtomicBoolean first=new AtomicBoolean(true);int count=model.generatePrepared(ticket,f,digest,prompt,limit,t->{if(op.stopped.get())return;if(first.getAndSet(false))PerfTrace.end("qwen_first_text",operation);token(sink,t);},scope,trace,choices,managerScope,managerMode);
   synchronized(LOCK){if(scope!=null&&(cacheLease==null||!scope.equals(cacheLease.scope)||op.stopped.get()))LocalModel.clearCache();}
   if(op.ownerDead.get())return reply(false,"Client disconnected");
   if(op.stopped.get()||model.wasCancelled(ticket)||count<=0)return reply(false,"Cancelled or empty");
   synchronized(LOCK){if(managerMode>0&&(modelLease==null||!managerScope.equals(modelLease.scope)||op.stopped.get()))LocalModel.evictModel();}
   PerfTrace.end("qwen_complete",operation);PerfTrace.count("qwen_tokens",count);Bundle result=reply(true,"");result.putInt("tokens",count);if(trace){result.putString("token_sha256",model.traceHash());result.putInt("cache_reused",model.reusedTokens());result.putInt("cache_bytes",model.snapshotBytes());result.putInt("model_hit",model.modelHit());result.putInt("context_hit",model.contextHit());if(managerMode>0||args.getBoolean("cp97_model_qualify"))managerStats(result);}successfulGeneration=true;return result;
  }catch(Exception|LinkageError ex){synchronized(LOCK){clearLeaseLocked();clearModelLeaseLocked();}return reply(false,op.ownerDead.get()?"Client disconnected":ex.getClass().getSimpleName());}
  finally{
   // Invalidate the operation under LOCK before cancelling the timer: a stale expiry cannot kill its successor.
   synchronized(LOCK){if("generate".equals(method)&&!successfulGeneration){clearLeaseLocked();clearModelLeaseLocked();}if(active==op)active=null;}
   if(deadline!=null)deadline.close();
   if(linked&&owner!=null){try{owner.unlinkToDeath(death,0);}catch(java.util.NoSuchElementException ignored){}}
  }
 }
 @Override public Cursor query(Uri u,String[] p,String s,String[] a,String o){throw new UnsupportedOperationException();}
 @Override public String getType(Uri u){return null;}
 @Override public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
 @Override public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
 @Override public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
}
