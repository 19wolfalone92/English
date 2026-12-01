package com.wolfie.english;

import android.app.Activity;
import android.app.ActivityManager;
import android.content.Intent;
import android.net.Uri;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Android integration candidate. All files remain in private storage. No external URL fetching. */
public final class LocalTools {
    private static final int AUDIO_REQUEST=1050, MODEL_REQUEST=1051;
    private static final String HOST="wolfie.local.invalid";
    private static final ExecutorService WORK=new ThreadPoolExecutor(1,1,0L,TimeUnit.MILLISECONDS,new ArrayBlockingQueue<Runnable>(1));
    private final Activity activity;private final WebView web;
    private final File audioRoot,modelRoot;
    private final LocalModel engine=new LocalModel();
    private final OfflineSpeech speech;
    // Process-wide admission: an Activity recreation cannot enqueue a second heavy model.
    private static final AtomicBoolean busy=new AtomicBoolean();
    private volatile boolean closed=false;private volatile AtomicBoolean gecStop=new AtomicBoolean(true);private String pendingDigest;
    LocalTools(Activity activity,WebView web){this.activity=activity;this.web=web;audioRoot=new File(activity.getFilesDir(),"audio-packages");modelRoot=new File(activity.getFilesDir(),"local-models");speech=new OfflineSpeech(activity,this::event);}
    private void event(String type,String value){activity.runOnUiThread(()->{if(!closed&&!activity.isDestroyed())web.evaluateJavascript("if(window.WOLFIE_LOCAL_EVENT)window.WOLFIE_LOCAL_EVENT("+JSONObject.quote(type)+","+JSONObject.quote(value)+")",null);});}
    private interface Job{void run()throws Exception;}
    private void run(Job job){enqueue(job,()->{});}
    private void enqueue(Job job,Runnable cleanup){if(closed||!busy.compareAndSet(false,true)){cleanup.run();event("status","Операция уже выполняется.");return;}try{WORK.execute(()->{try{if(!closed)job.run();}catch(Exception|LinkageError e){event("status","Ошибка: "+e.getClass().getSimpleName()+". Проверь файл и свободное место.");}finally{try{cleanup.run();}finally{busy.set(false);event("idle","");}}});}catch(RejectedExecutionException e){try{cleanup.run();}finally{busy.set(false);event("status","Очередь недоступна.");}}}
    private void choose(int request,String mime){activity.runOnUiThread(()->{if(closed||busy.get())return;try{activity.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(mime),request);}catch(Exception e){event("status","Выбор файла недоступен.");}});}
    @JavascriptInterface public void chooseAudio(){choose(AUDIO_REQUEST,"application/zip");}
    @JavascriptInterface public void chooseModel(String digest){if(!AudioCatalog.hash(digest)){event("status","Нужен проверенный SHA-256 из 64 строчных hex-символов.");return;}activity.runOnUiThread(()->{if(closed||busy.get())return;pendingDigest=digest;choose(MODEL_REQUEST,"*/*");});}
    boolean result(int code,int result,Intent data){if(code!=AUDIO_REQUEST&&code!=MODEL_REQUEST)return false;String digest=pendingDigest;pendingDigest=null;if(result!=Activity.RESULT_OK||data==null||data.getData()==null){event("status","Выбор отменён.");return true;}Uri uri=data.getData();run(()->{try(InputStream in=activity.getContentResolver().openInputStream(uri)){if(in==null)throw new IOException("No input");if(code==AUDIO_REQUEST){AudioPackageStore store=new AudioPackageStore(audioRoot);store.recoverStaging();File zip=store.copyArchive(in);try{AudioPackageStore.Installed installed=store.install(zip,new AndroidAudioManifest());event("status","Пакет проверен. Выбери активную версию в списке.");}finally{zip.delete();}}else{if(!AudioCatalog.hash(digest))throw new IOException("Digest lost; select again");File model=LocalModel.importModel(in,modelRoot,digest);event("status","Модель сохранена: "+model.length()+" байт. Формат inference ещё не подтверждён.");}}event("refresh",inventory());});return true;}
    private JSONObject readManifest(File dir)throws Exception{File m=new File(dir,"manifest.json");if(!m.getCanonicalFile().equals(m.getAbsoluteFile())||m.length()<1||m.length()>1024*1024)throw new IOException("Manifest limit");byte[] raw;try(InputStream in=new FileInputStream(m)){raw=ProgressCodec.readBounded(in,1024*1024);}return new JSONObject(new String(raw,StandardCharsets.UTF_8));}
    private void verifyVersion(AudioCatalog catalog,String module,String digest)throws Exception{File dir=catalog.directory(module,digest),m=new File(dir,"manifest.json");if(!AudioCatalog.sha(m,1024*1024).equals(digest))throw new IOException("Manifest identity");JSONObject doc=readManifest(dir);if(!module.equals(doc.getString("module")))throw new IOException("Module mismatch");JSONArray rows=doc.getJSONArray("tracks");if(rows.length()<1||rows.length()>300)throw new IOException("Track count");HashSet<String> seen=new HashSet<>();for(int i=0;i<rows.length();i++){JSONObject t=rows.getJSONObject(i);String id=t.getString("id"),file=t.getString("file");if(!id.matches("mission-v2-[0-9]{3}")||!seen.add(id)||!file.equals(id+".mp3")||!AudioCatalog.hash(t.getString("text_sha256")))throw new IOException("Track identity");File f=new File(dir,file);if(!f.getCanonicalFile().equals(f.getAbsoluteFile())||f.length()!=t.getLong("bytes")||!AudioCatalog.sha(f,16*1024*1024).equals(t.getString("sha256")))throw new IOException("Track integrity");}}
    @JavascriptInterface public void activateAudio(String module,String digest){run(()->{AudioCatalog c=new AudioCatalog(audioRoot);verifyVersion(c,module,digest);c.activate(module,digest);event("refresh",inventory());event("status","Версия активирована.");});}
    @JavascriptInterface public void removeAudio(String module,String digest){run(()->{AudioCatalog c=new AudioCatalog(audioRoot);if(digest.equals(c.active(module)))c.deactivate(module);new AudioPackageStore(audioRoot).remove(module,digest);event("refresh",inventory());event("status","Версия удалена. Прогресс не изменён.");});}
    @JavascriptInterface public String inventory(){try{JSONObject out=new JSONObject();JSONArray a=new JSONArray();for(String[] row:new AudioCatalog(audioRoot).versions())a.put(new JSONObject().put("module",row[0]).put("digest",row[1]).put("state",row[2]));JSONArray models=new JSONArray();File[] fs=modelRoot.listFiles();if(fs!=null)for(File f:fs)if(f.isFile()&&f.getName().matches("[0-9a-f]{64}\\.gguf"))models.put(new JSONObject().put("digest",f.getName().substring(0,64)).put("bytes",f.length()));return out.put("audio",a).put("models",models).put("native",LocalModel.available()).toString();}catch(Exception e){return "{}";}}
    private static final class Track{File file;String digest;Track(File f,String d){file=f;digest=d;}}
    private Track resolve(String id,String expected)throws Exception{if(!id.matches("mission-v2-[0-9]{3}")||!AudioCatalog.hash(expected))return null;AudioCatalog c=new AudioCatalog(audioRoot);Track match=null;for(String[] v:c.versions()){if(!"active".equals(v[2]))continue;File dir=c.directory(v[0],v[1]);if(!AudioCatalog.sha(new File(dir,"manifest.json"),1024*1024).equals(v[1]))continue;JSONArray tracks=readManifest(dir).getJSONArray("tracks");for(int i=0;i<tracks.length();i++){JSONObject t=tracks.getJSONObject(i);if(!id.equals(t.getString("id"))||!expected.equals(t.getString("text_sha256"))||!(id+".mp3").equals(t.getString("file")))continue;File f=new File(dir,id+".mp3");if(!f.getCanonicalFile().equals(f.getAbsoluteFile())||f.length()!=t.getLong("bytes")||!AudioCatalog.sha(f,16*1024*1024).equals(t.getString("sha256")))continue;if(match!=null)return null;match=new Track(f,t.getString("sha256"));}}return match;}
    @JavascriptInterface public String audioUrl(String id,String textDigest){try{return resolve(id,textDigest)!=null?"https://"+HOST+"/audio/"+id+"/"+textDigest:"";}catch(Exception e){return "";}}
    private WebResourceResponse error(int status,String reason){return new WebResourceResponse("text/plain","UTF-8",status,reason,Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
    WebResourceResponse intercept(WebResourceRequest r){Uri u=r.getUrl();if(!HOST.equals(u.getHost()))return null;try{if(!"https".equals(u.getScheme())||u.getPort()!=-1||u.getQuery()!=null||!"GET".equals(r.getMethod()))return error(403,"Forbidden");List<String> p=u.getPathSegments();if(p.size()!=3||!"audio".equals(p.get(0)))return error(404,"Not Found");Track t=resolve(p.get(1),p.get(2));if(t==null)return error(404,"Not Found");String range=null;for(Map.Entry<String,String> h:r.getRequestHeaders().entrySet())if(h.getKey().equalsIgnoreCase("Range"))range=h.getValue();AudioRange slice;try{slice=AudioRange.parse(range,t.file.length());}catch(IOException e){return error(416,"Range Not Satisfiable");}Map<String,String> headers=new HashMap<>();headers.put("Accept-Ranges","bytes");headers.put("Cache-Control","no-store");headers.put("Content-Length",Long.toString(slice.length()));if(slice.partial)headers.put("Content-Range","bytes "+slice.start+"-"+slice.end+"/"+slice.total);return new WebResourceResponse("audio/mpeg",null,slice.partial?206:200,slice.partial?"Partial Content":"OK",headers,slice.open(t.file));}catch(Exception e){return error(404,"Not Found");}}
    @JavascriptInterface public void generate(String digest,String prompt){if(!AudioCatalog.hash(digest)){event("status","Выбери модель.");return;}if(closed||busy.get()){event("status","Операция уже выполняется.");return;}final GenerationControl.Ticket ticket;try{ticket=engine.prepare();}catch(IllegalStateException e){event("status","Генерация уже выполняется.");return;}enqueue(()->{File f=new File(modelRoot,digest+".gguf");ActivityManager am=(ActivityManager)activity.getSystemService(Activity.ACTIVITY_SERVICE);ActivityManager.MemoryInfo info=new ActivityManager.MemoryInfo();am.getMemoryInfo(info);if(info.lowMemory||info.availMem<f.length()+512L*1024*1024)throw new IOException("Insufficient available RAM");event("start","");int tokens=engine.generatePrepared(ticket,f,digest,prompt,128,text->event("token",text));event("status","Токенов: "+tokens+". Это непроверенный ответ модели, не оценка экзамена.");},()->engine.abandon(ticket));}
    /** Tagged stream for experimental review; never writes progress or grades. */
    @JavascriptInterface public void generateTutor(String digest,String prompt,String id){
        if(id==null||!id.matches("[tk][0-9a-f]{24}"))return;
        final String prefix=id.startsWith("k")?"knowledge-":"tutor-";
        if(!AudioCatalog.hash(digest)||!LocalModel.available()||closed||busy.get()){event(prefix+"fail:"+id,"");return;}
        final GenerationControl.Ticket ticket;
        try{ticket=engine.prepare();}catch(IllegalStateException e){event(prefix+"fail:"+id,"");return;}
        final AtomicBoolean terminal=new AtomicBoolean();
        enqueue(()->{
            File f=new File(modelRoot,digest+".gguf");ActivityManager am=(ActivityManager)activity.getSystemService(Activity.ACTIVITY_SERVICE);
            ActivityManager.MemoryInfo info=new ActivityManager.MemoryInfo();am.getMemoryInfo(info);
            if(info.lowMemory||info.availMem<f.length()+512L*1024*1024)throw new IOException("Insufficient available RAM");
            event(prefix+"start:"+id,"");
            int tokens=engine.generatePrepared(ticket,f,digest,prompt,256,t->event(prefix+"token:"+id,t));
            terminal.set(true);event(prefix+((engine.wasCancelled(ticket)||tokens<=0)?"fail:":"done:")+id,"");
        },()->{engine.abandon(ticket);if(!terminal.getAndSet(true))event(prefix+"fail:"+id,"");});
    }
    @JavascriptInterface public boolean gecAvailable(){return GecModelStore.bundled(activity);}
    @JavascriptInterface public synchronized void reviewGec(String input,String id){
        if(id==null||!id.matches("g[0-9a-f]{24}"))return;
        if(closed||busy.get()||!gecAvailable()||input==null||input.length()>1024){event("gec-fail:"+id,"");return;}
        final AtomicBoolean stop=new AtomicBoolean(false);gecStop=stop;
        final AtomicBoolean terminal=new AtomicBoolean(false);
        enqueue(()->{
            File dir=GecModelStore.ensure(activity,stop::get);
            try(GecEngine gec=new GecEngine(dir)){
                String answer=gec.propose(input,stop::get);
                if(!stop.get()){terminal.set(true);event("gec-done:"+id,answer);}
            }
        },()->{if(!terminal.getAndSet(true))event("gec-fail:"+id,"");});
    }
    @JavascriptInterface public synchronized void cancel(){engine.cancel();gecStop.set(true);}
    @JavascriptInterface public void recognizeLocal(String language){if(!closed)speech.start(language);}
    @JavascriptInterface public void stopLocalSpeech(){speech.stop();}
    void pause(){speech.stop();cancel();}
    void close(){closed=true;cancel();speech.close();}
}
