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
    private static final int AUDIO_REQUEST=1050, MODEL_REQUEST=1051, SPEECH_REQUEST=1052;
    private static final String HOST="wolfie.local.invalid";
    private static final ExecutorService WORK=new ThreadPoolExecutor(1,1,0L,TimeUnit.MILLISECONDS,new ArrayBlockingQueue<Runnable>(1));
    private final Activity activity;private final WebView web;
    // Private instrumentation only, not a WebView bridge or a persisted preference.
    private static volatile int cp97VoiceMode=-1;
    private static volatile android.os.Bundle cp97VoiceResult;
    static void cp97SetVoiceMode(android.content.Context c,int mode){
        if((c.getApplicationInfo().flags&android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)==0||!(mode>=-1&&mode<=4))throw new SecurityException("Diagnostic only");
        if(busy.get())throw new IllegalStateException("Active operation");
        cp97VoiceResult=null;beginCp97Focus();cp97VoiceMode=mode;
    }
    private static long cp97FocusGeneration;
    private static String cp97FocusFailure;
    static synchronized long beginCp97Focus() {
        cp97FocusFailure=null;
        return ++cp97FocusGeneration;
    }
    static synchronized void rememberCp97FocusFailure(long generation, boolean stopped, boolean received, String value) {
        if(generation!=cp97FocusGeneration)return;
        cp97FocusFailure=cp97FocusFailureClass(stopped,received,value);
    }
    static synchronized String cp97LastFocusFailure(){return cp97FocusFailure;}
    static String cp97FocusFailureClass(boolean stopped, boolean received, String value) {
        if(stopped)return "CANCELLED";
        if(!received)return "NO_REPLY";
        if("Manager KV lease mismatch".equals(value))return "MANAGER_KV_LEASE_MISMATCH";
        if("Cancelled or empty".equals(value))return "CANCELLED_OR_EMPTY";
        if("Client disconnected".equals(value))return "CLIENT_DISCONNECTED";
        return "UNCLASSIFIED_PROVIDER_REJECT";
    }
    static android.os.Bundle cp97LastVoiceResult(){android.os.Bundle b=cp97VoiceResult;return b==null?null:new android.os.Bundle(b);}
    private final String cacheScope=UUID.randomUUID().toString().replace("-","");private final android.os.Binder cacheOwner=new android.os.Binder();private volatile boolean cacheUsedByUi;
    private final File audioRoot,modelRoot;
    private final OfflineSpeech speech;
    // Process-wide admission: an Activity recreation cannot enqueue a second heavy model.
    private static final AtomicBoolean busy=new AtomicBoolean();
    private volatile boolean closed=false;private volatile AtomicBoolean importStop=new AtomicBoolean(true);private volatile String speechId;private volatile AtomicBoolean neuralStop=new AtomicBoolean(true),recordStop=new AtomicBoolean(true);private android.media.MediaPlayer player;private File playerFile;private static final java.util.concurrent.ThreadPoolExecutor SPEECH_CANCEL=new java.util.concurrent.ThreadPoolExecutor(1,1,0L,java.util.concurrent.TimeUnit.MILLISECONDS,new java.util.concurrent.ArrayBlockingQueue<>(1),new java.util.concurrent.ThreadPoolExecutor.DiscardOldestPolicy());private volatile AtomicBoolean textStop=new AtomicBoolean(true);private volatile String textId;private static final ThreadPoolExecutor TEXT_CANCEL=new ThreadPoolExecutor(1,1,0L,TimeUnit.MILLISECONDS,new ArrayBlockingQueue<>(1),new ThreadPoolExecutor.DiscardOldestPolicy());private String pendingDigest;
    LocalTools(Activity activity,WebView web){this.activity=activity;this.web=web;audioRoot=new File(activity.getFilesDir(),"audio-packages");modelRoot=new File(activity.getFilesDir(),"local-models");speech=new OfflineSpeech(activity,this::event);}
    private void event(String type,String value){activity.runOnUiThread(()->{if(!closed&&!activity.isDestroyed())web.evaluateJavascript("if(window.WOLFIE_LOCAL_EVENT)window.WOLFIE_LOCAL_EVENT("+JSONObject.quote(type)+","+JSONObject.quote(value)+")",null);});}
    private interface Job{void run()throws Exception;}
    private void run(Job job){enqueue(job,()->{});}
    private void enqueue(Job job,Runnable cleanup){if(closed||!busy.compareAndSet(false,true)){cleanup.run();event("status","Операция уже выполняется.");return;}try{WORK.execute(()->{try{if(!closed)job.run();}catch(Exception|LinkageError e){event("status","Ошибка: "+e.getClass().getSimpleName()+". Проверь файл и свободное место.");}finally{try{cleanup.run();}finally{busy.set(false);event("idle","");}}});}catch(RejectedExecutionException e){try{cleanup.run();}finally{busy.set(false);event("status","Очередь недоступна.");}}}
    private void choose(int request,String mime){activity.runOnUiThread(()->{if(closed||busy.get())return;try{activity.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(mime),request);}catch(Exception e){event("status","Выбор файла недоступен.");}});}
    @JavascriptInterface public void chooseSpeechPack(){choose(SPEECH_REQUEST,"application/zip");}
    @JavascriptInterface public boolean speechPackReady(){return SpeechModelStore.ready(activity);}
    @JavascriptInterface public void chooseAudio(){choose(AUDIO_REQUEST,"application/zip");}
    @JavascriptInterface public void chooseModel(String digest){if(!AudioCatalog.hash(digest)){event("status","Нужен проверенный SHA-256 из 64 строчных hex-символов.");return;}activity.runOnUiThread(()->{if(closed||busy.get())return;pendingDigest=digest;choose(MODEL_REQUEST,"*/*");});}
    boolean result(int code,int result,Intent data){if(code!=AUDIO_REQUEST&&code!=MODEL_REQUEST&&code!=SPEECH_REQUEST)return false;String digest=pendingDigest;pendingDigest=null;if(result!=Activity.RESULT_OK||data==null||data.getData()==null){event("status","Выбор отменён.");return true;}Uri uri=data.getData();final AtomicBoolean importCancelled=new AtomicBoolean(false);importStop=importCancelled;run(()->{try(InputStream in=activity.getContentResolver().openInputStream(uri)){if(in==null)throw new IOException("No input");if(code==SPEECH_REQUEST){SpeechModelStore.install(activity,in,()->closed||importCancelled.get());event("neural-speech-status","Пакет Whisper/Piper проверен и установлен.");}else if(code==AUDIO_REQUEST){AudioPackageStore store=new AudioPackageStore(audioRoot);store.recoverStaging();File zip=store.copyArchive(in);try{AudioPackageStore.Installed installed=store.install(zip,new AndroidAudioManifest());event("status","Пакет проверен. Выбери активную версию в списке.");}finally{zip.delete();}}else{if(!AudioCatalog.hash(digest))throw new IOException("Digest lost; select again");File model=LocalModel.importModel(in,modelRoot,digest);event("status","Модель сохранена: "+model.length()+" байт. Формат inference ещё не подтверждён.");}}event("refresh",inventory());});return true;}
    private JSONObject readManifest(File dir)throws Exception{File m=new File(dir,"manifest.json");if(!m.getCanonicalFile().equals(m.getAbsoluteFile())||m.length()<1||m.length()>1024*1024)throw new IOException("Manifest limit");byte[] raw;try(InputStream in=new FileInputStream(m)){raw=ProgressCodec.readBounded(in,1024*1024);}return new JSONObject(new String(raw,StandardCharsets.UTF_8));}
    private void verifyVersion(AudioCatalog catalog,String module,String digest)throws Exception{File dir=catalog.directory(module,digest),m=new File(dir,"manifest.json");if(!AudioCatalog.sha(m,1024*1024).equals(digest))throw new IOException("Manifest identity");JSONObject doc=readManifest(dir);if(!module.equals(doc.getString("module")))throw new IOException("Module mismatch");JSONArray rows=doc.getJSONArray("tracks");if(rows.length()<1||rows.length()>300)throw new IOException("Track count");HashSet<String> seen=new HashSet<>();for(int i=0;i<rows.length();i++){JSONObject t=rows.getJSONObject(i);String id=t.getString("id"),file=t.getString("file");if(!id.matches("mission-v2-[0-9]{3}")||!seen.add(id)||!file.equals(id+".mp3")||!AudioCatalog.hash(t.getString("text_sha256")))throw new IOException("Track identity");File f=new File(dir,file);if(!f.getCanonicalFile().equals(f.getAbsoluteFile())||f.length()!=t.getLong("bytes")||!AudioCatalog.sha(f,16*1024*1024).equals(t.getString("sha256")))throw new IOException("Track integrity");}}
    @JavascriptInterface public void activateAudio(String module,String digest){run(()->{AudioCatalog c=new AudioCatalog(audioRoot);verifyVersion(c,module,digest);c.activate(module,digest);event("refresh",inventory());event("status","Версия активирована.");});}
    @JavascriptInterface public void removeAudio(String module,String digest){run(()->{AudioCatalog c=new AudioCatalog(audioRoot);if(digest.equals(c.active(module)))c.deactivate(module);new AudioPackageStore(audioRoot).remove(module,digest);event("refresh",inventory());event("status","Версия удалена. Прогресс не изменён.");});}
    @JavascriptInterface public String inventory(){try{JSONObject out=new JSONObject();JSONArray a=new JSONArray();for(String[] row:new AudioCatalog(audioRoot).versions())a.put(new JSONObject().put("module",row[0]).put("digest",row[1]).put("state",row[2]));JSONArray models=new JSONArray();File[] fs=modelRoot.listFiles();if(fs!=null)for(File f:fs)if(f.isFile()&&f.getName().matches("[0-9a-f]{64}\\.gguf"))models.put(new JSONObject().put("digest",f.getName().substring(0,64)).put("bytes",f.length()));return out.put("audio",a).put("models",models).put("native",packagedLlm()).toString();}catch(Exception e){return "{}";}}
    private static final class Track{File file;String digest;Track(File f,String d){file=f;digest=d;}}
    private Track resolve(String id,String expected)throws Exception{if(!id.matches("mission-v2-[0-9]{3}")||!AudioCatalog.hash(expected))return null;AudioCatalog c=new AudioCatalog(audioRoot);Track match=null;for(String[] v:c.versions()){if(!"active".equals(v[2]))continue;File dir=c.directory(v[0],v[1]);if(!AudioCatalog.sha(new File(dir,"manifest.json"),1024*1024).equals(v[1]))continue;JSONArray tracks=readManifest(dir).getJSONArray("tracks");for(int i=0;i<tracks.length();i++){JSONObject t=tracks.getJSONObject(i);if(!id.equals(t.getString("id"))||!expected.equals(t.getString("text_sha256"))||!(id+".mp3").equals(t.getString("file")))continue;File f=new File(dir,id+".mp3");if(!f.getCanonicalFile().equals(f.getAbsoluteFile())||f.length()!=t.getLong("bytes")||!AudioCatalog.sha(f,16*1024*1024).equals(t.getString("sha256")))continue;if(match!=null)return null;match=new Track(f,t.getString("sha256"));}}return match;}
    @JavascriptInterface public String audioUrl(String id,String textDigest){try{return resolve(id,textDigest)!=null?"https://"+HOST+"/audio/"+id+"/"+textDigest:"";}catch(Exception e){return "";}}
    private WebResourceResponse error(int status,String reason){return new WebResourceResponse("text/plain","UTF-8",status,reason,Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
    WebResourceResponse intercept(WebResourceRequest r){Uri u=r.getUrl();if(!HOST.equals(u.getHost()))return null;try{if(!"https".equals(u.getScheme())||u.getPort()!=-1||u.getQuery()!=null||!"GET".equals(r.getMethod()))return error(403,"Forbidden");List<String> p=u.getPathSegments();if(p.size()!=3||!"audio".equals(p.get(0)))return error(404,"Not Found");Track t=resolve(p.get(1),p.get(2));if(t==null)return error(404,"Not Found");String range=null;for(Map.Entry<String,String> h:r.getRequestHeaders().entrySet())if(h.getKey().equalsIgnoreCase("Range"))range=h.getValue();AudioRange slice;try{slice=AudioRange.parse(range,t.file.length());}catch(IOException e){return error(416,"Range Not Satisfiable");}Map<String,String> headers=new HashMap<>();headers.put("Accept-Ranges","bytes");headers.put("Cache-Control","no-store");headers.put("Content-Length",Long.toString(slice.length()));if(slice.partial)headers.put("Content-Range","bytes "+slice.start+"-"+slice.end+"/"+slice.total);return new WebResourceResponse("audio/mpeg",null,slice.partial?206:200,slice.partial?"Partial Content":"OK",headers,slice.open(t.file));}catch(Exception e){return error(404,"Not Found");}}
    // Availability here is packaging only. JNI loading and inference stay in the private worker.
    private boolean packagedLlm(){
        try(java.util.zip.ZipFile apk=new java.util.zip.ZipFile(activity.getApplicationInfo().sourceDir)){
            for(String abi:android.os.Build.SUPPORTED_ABIS)if(apk.getEntry("lib/"+abi+"/libwolfie_llm.so")!=null)return true;
        }catch(IOException ignored){}
        return false;
    }
    void memoryPressure(){
        if(busy.get()){cancel();event("voice-abort","");event("status","Операция отменена: недостаточно свободной памяти. Повтори после освобождения памяти.");}
    }
    private android.os.Bundle textCall(String method,String id,android.os.Bundle data){
        return NeuralTextClient.call(activity,method,id,data);
    }
    private android.os.Binder textSink(AtomicBoolean stop,java.util.function.Consumer<String> sink){
        return new android.os.Binder(){
            @Override protected boolean onTransact(int code,android.os.Parcel data,android.os.Parcel reply,int flags)throws android.os.RemoteException{
                if(code!=NeuralTextProvider.TOKEN)return super.onTransact(code,data,reply,flags);
                data.enforceInterface(NeuralTextProvider.DESCRIPTOR);
                if(android.os.Binder.getCallingUid()!=android.os.Process.myUid())throw new SecurityException("Unexpected token caller");
                String value=data.readString();
                if(value==null||value.length()>4096)throw new IllegalArgumentException("Token limit");
                if(!stop.get()&&!closed)sink.accept(value);
                reply.writeNoException();return true;
            }
        };
    }
    private android.os.Bundle generateText(String op,String digest,String prompt,int limit,AtomicBoolean stop,java.util.function.Consumer<String> sink)throws IOException{
        return generateText(op,digest,prompt,limit,stop,sink,0);
    }
    private android.os.Bundle generateText(String op,String digest,String prompt,int limit,AtomicBoolean stop,java.util.function.Consumer<String> sink,int focusChoices)throws IOException{
        int diagnostic=(activity.getApplicationInfo().flags&android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)!=0?cp97VoiceMode:-1;
        final boolean focusDiagnostic=diagnostic>=0 && focusChoices==2;
        final long focusGeneration=focusDiagnostic?beginCp97Focus():0;
        if(stop.get()){
            if(focusDiagnostic)rememberCp97FocusFailure(focusGeneration,true,false,null);
            throw new InterruptedIOException("Cancelled");
        }
        android.os.Bundle args=new android.os.Bundle();args.putString("digest",digest);args.putString("prompt",prompt);args.putInt("limit",limit);args.putBinder("sink",textSink(stop,sink));if(focusChoices==2)args.putInt("teacher_focus_choices",2);if(LocalModel.KV_CACHE_QUALIFIED){cacheUsedByUi=true;args.putString("cache_scope",cacheScope);args.putBinder("cache_owner",cacheOwner);}
        if(diagnostic>=0){
            args.putBoolean("cp97_model_qualify",true);args.putInt("cp97_model_mode",diagnostic);args.putBoolean("cp90_trace",true);
            if(diagnostic>0){cacheUsedByUi=true;args.putString("cache_scope",cacheScope);args.putBinder("cache_owner",cacheOwner);if(diagnostic>=3)args.putBoolean("cp90_cache_qualify",true);}
        }
        android.os.Bundle result=textCall("generate",op,args);
        if(stop.get()||result==null||!result.getBoolean("ok")){
            if(focusDiagnostic){
                rememberCp97FocusFailure(focusGeneration,stop.get(),result!=null,result==null?null:result.getString("value"));
            }
            throw new IOException("Text generation failed");
        }
        if(diagnostic>=0)cp97VoiceResult=new android.os.Bundle(result);
        return result;
    }
    @JavascriptInterface public synchronized void generate(String digest,String prompt){
        if(!AudioCatalog.hash(digest)||!packagedLlm()||closed||busy.get()){event("status","Выбери модель; дождись завершения предыдущей операции.");return;}
        final String op=newSpeechId();final AtomicBoolean stop=new AtomicBoolean();textId=op;textStop=stop;
        enqueue(()->{event("start","");android.os.Bundle result=generateText(op,digest,prompt,128,stop,t->event("token",t));event("status","Токенов: "+result.getInt("tokens")+". Это непроверенный ответ модели, не оценка экзамена.");},()->{if(op.equals(textId))textId=null;});
    }
    /** Tagged stream for experimental review; never writes progress or grades. */
    @JavascriptInterface public synchronized void generateTutor(String digest,String prompt,String id){
        generateTutorInternal(digest,prompt,id,0);
    }
    /** The verified-rule focus has two valid educational actions and an explicit abstention.
     * Its bounded grammar controls syntax only; it confers no correction or grading authority. */
    @JavascriptInterface public synchronized void generateTeacherFocus(String digest,String prompt,String id){
        if(id==null||!id.matches("k[0-9a-f]{24}"))return;
        generateTutorInternal(digest,prompt,id,2);
    }
    private void generateTutorInternal(String digest,String prompt,String id,int focusChoices){
        if(id==null||!id.matches("[tk][0-9a-f]{24}"))return;
        final String prefix=id.startsWith("k")?"knowledge-":"tutor-";
        if(!AudioCatalog.hash(digest)||!packagedLlm()||closed||busy.get()){event(prefix+"fail:"+id,"");return;}
        final String op=newSpeechId();final AtomicBoolean stop=new AtomicBoolean();textId=op;textStop=stop;
        final AtomicBoolean terminal=new AtomicBoolean();
        enqueue(()->{
            event(prefix+"start:"+id,"");
            // The knowledge UI parses a complete bounded JSON object; streaming each
            // piece through WebView adds JNI/DOM scheduling with no visible benefit.
            if(id.startsWith("k")){
                StringBuilder answer=new StringBuilder();
                generateText(op,digest,prompt,focusChoices==2?32:256,stop,t->{synchronized(answer){if(answer.length()+t.length()>500)throw new IllegalArgumentException("Knowledge answer limit");answer.append(t);}},focusChoices);
                if(!stop.get()){synchronized(answer){event(prefix+"token:"+id,answer.toString());}}
            }else generateText(op,digest,prompt,256,stop,t->event(prefix+"token:"+id,t));
            if(!stop.get()){terminal.set(true);event(prefix+"done:"+id,"");}
        },()->{if(op.equals(textId))textId=null;if(!terminal.getAndSet(true))event(prefix+"fail:"+id,"");});
    }
    @JavascriptInterface public boolean gecAvailable(){return GecModelStore.packaged(activity);}
    @JavascriptInterface public synchronized void reviewGec(String input,String id){
        if(id==null||!id.matches("g[0-9a-f]{24}"))return;
        if(closed||busy.get()||!gecAvailable()||input==null||input.length()>1024){event("gec-fail:"+id,"");return;}
        final String op=newSpeechId();final AtomicBoolean stop=new AtomicBoolean();textId=op;textStop=stop;
        final AtomicBoolean terminal=new AtomicBoolean(false);
        enqueue(()->{
            if(stop.get())return;
            android.os.Bundle args=new android.os.Bundle();args.putString("input",input);args.putBinder("owner",new android.os.Binder());
            android.os.Bundle result;
            try{result=textCall("gec",op,args);}catch(RuntimeException ex){result=null;}
            if(!stop.get()&&result!=null&&result.getBoolean("ok")){terminal.set(true);event("gec-done:"+id,result.getString("value",""));}
            else if(!stop.get()&&result!=null&&("UnrepresentableInput".equals(result.getString("value"))||"UnrepresentableOutput".equals(result.getString("value")))){terminal.set(true);event("gec-fail:"+id,result.getString("value"));}
            else if(!stop.get()&&result==null)event("status","Грамматический модуль остановлен. Исходная фраза не изменена; повтори проверку вручную.");
        },()->{if(op.equals(textId))textId=null;if(!terminal.getAndSet(true))event("gec-fail:"+id,"");});
    }
    private void releasePlayer(){if(player!=null){try{player.release();}catch(RuntimeException ignored){}player=null;}if(playerFile!=null){playerFile.delete();playerFile=null;}}
    private String newSpeechId(){return UUID.randomUUID().toString().replace("-","");}
    private android.os.Bundle speechCall(String method,String id,android.os.Bundle data){return activity.getContentResolver().call(NeuralSpeechProvider.uri(activity),method,id,data);}
    @JavascriptInterface public void whisperStart(){whisperStartTagged("");}
    @JavascriptInterface public void whisperStartFor(String turn){if(turn!=null&&turn.matches("v[0-9a-f]{24}"))whisperStartTagged(turn);}
    @JavascriptInterface public boolean operationBusy(){return busy.get();}
    private synchronized void whisperStartTagged(String turn){
        if(closed||busy.get()||!speechPackReady()){event("neural-speech-status","Установите проверенный речевой пакет; дождитесь завершения операции.");if(!turn.isEmpty())event("voice-asr-fail:"+turn,"Prerequisites");return;}
        if(activity.checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)!=android.content.pm.PackageManager.PERMISSION_GRANTED){
            activity.runOnUiThread(()->activity.requestPermissions(new String[]{android.Manifest.permission.RECORD_AUDIO},1053));
            event("neural-speech-status","Разрешите микрофон и нажмите запись ещё раз.");if(!turn.isEmpty())event("voice-asr-fail:"+turn,"Permission required");return;
        }
        final String id=newSpeechId();final AtomicBoolean stop=new AtomicBoolean(),end=new AtomicBoolean();speechId=id;neuralStop=stop;recordStop=end;
        final AtomicBoolean success=new AtomicBoolean(),noSpeech=new AtomicBoolean();
        enqueue(()->{
            File f=NeuralSpeechProvider.io(activity,id,"pcm");android.media.AudioRecord rec=null;
            try{
                int min=android.media.AudioRecord.getMinBufferSize(16000,android.media.AudioFormat.CHANNEL_IN_MONO,android.media.AudioFormat.ENCODING_PCM_16BIT);
                if(min<=0)throw new IOException("Microphone configuration");
                rec=new android.media.AudioRecord(android.media.MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,android.media.AudioFormat.CHANNEL_IN_MONO,android.media.AudioFormat.ENCODING_PCM_16BIT,Math.max(min,8192));
                if(rec.getState()!=android.media.AudioRecord.STATE_INITIALIZED)throw new IOException("Microphone unavailable");
                rec.startRecording();event("neural-speech-status","Запись Whisper: не более 30 секунд.");if(!turn.isEmpty())event("voice-asr-recording:"+turn,"");
                try(FileOutputStream out=new FileOutputStream(f)){byte[] b=new byte[4096];int total=0;long until=android.os.SystemClock.elapsedRealtime()+30000;
                  while(!stop.get()&&!end.get()&&total<960000&&android.os.SystemClock.elapsedRealtime()<until){int n=rec.read(b,0,Math.min(b.length,960000-total));if(n<0)throw new IOException("Microphone read");if(n>0){out.write(b,0,n);total+=n;}}
                  out.getFD().sync();}
                rec.stop();rec.release();rec=null;if(stop.get())return;
                event("neural-speech-status","Локальный Whisper распознаёт речь…");
                android.os.Bundle result=speechCall("asr",id,null);
                if(stop.get())return;
                if(result!=null&&!result.getBoolean("ok")&&"NoSpeechException".equals(result.getString("value",""))){noSpeech.set(true);return;}
                if(result==null||!result.getBoolean("ok"))throw new IOException("Whisper failed");
                success.set(true);event("neural-speech-transcript",result.getString("value",""));if(!turn.isEmpty())event("voice-asr-done:"+turn,result.getString("value",""));event("neural-speech-status","Распознавание завершено; проверьте текст.");
            }finally{if(rec!=null){try{rec.stop();}catch(RuntimeException ignored){}rec.release();}f.delete();}
        },()->{if(id.equals(speechId))speechId=null;if(!success.get()){event("neural-speech-status",noSpeech.get()?"Речь не обнаружена. Проверьте микрофон и повторите запись.":"Распознавание отменено или недоступно.");if(!turn.isEmpty())event("voice-asr-fail:"+turn,noSpeech.get()?"No speech":"Cancelled or unavailable");}});
    }
    @JavascriptInterface public void whisperStop(){recordStop.set(true);}
    @JavascriptInterface public void piperSpeak(String text,String language){piperSpeakTagged(text,language,"");}
    @JavascriptInterface public void piperSpeakFor(String text,String language,String turn){if(turn!=null&&turn.matches("v[0-9a-f]{24}"))piperSpeakTagged(text,language,turn);}
    private synchronized void piperSpeakTagged(String text,String language,String turn){
        if(closed||busy.get()||!speechPackReady()||text==null||text.trim().isEmpty()||text.length()>500){event("neural-speech-status","Нужен речевой пакет и английский текст до 500 символов.");if(!turn.isEmpty())event("voice-tts-fail:"+turn,"Prerequisites");return;}
        final String id=newSpeechId();final AtomicBoolean stop=new AtomicBoolean();speechId=id;neuralStop=stop;final AtomicBoolean success=new AtomicBoolean();
        activity.runOnUiThread(this::releasePlayer);
        enqueue(()->{
            File f=NeuralSpeechProvider.io(activity,id,"wav");
            try{android.os.Bundle args=new android.os.Bundle();args.putString("text",text);args.putString("voice","en-GB".equals(language)?"en_GB-alba-medium":"en_US-ljspeech-medium");
                event("neural-speech-status","Piper синтезирует речь…");android.os.Bundle result=speechCall("tts",id,args);
                if(stop.get()||result==null||!result.getBoolean("ok")||!f.isFile())throw new IOException("Piper failed");
                success.set(true);activity.runOnUiThread(()->{try{if(closed||stop.get()){f.delete();if(!turn.isEmpty())event("voice-tts-fail:"+turn,"Cancelled");return;}releasePlayer();player=new android.media.MediaPlayer();playerFile=f;player.setDataSource(f.getAbsolutePath());player.setOnCompletionListener(p->{if(player!=p)return;releasePlayer();f.delete();if(stop.get())return;event("neural-speech-status","Воспроизведение завершено.");if(!turn.isEmpty())event("voice-tts-done:"+turn,"");});player.setOnPreparedListener(p->{if(player==p&&!closed&&!stop.get()){p.start();event("neural-speech-status","Piper воспроизводит синтезированную речь.");if(!turn.isEmpty())event("voice-tts-playing:"+turn,"");}});player.setOnErrorListener((p,what,extra)->{if(player==p){releasePlayer();if(!turn.isEmpty())event("voice-tts-fail:"+turn,"Playback error");}return true;});player.prepareAsync();}catch(Exception e){releasePlayer();f.delete();event("neural-speech-status","Воспроизведение недоступно.");if(!turn.isEmpty())event("voice-tts-fail:"+turn,"Playback unavailable");}});
            }finally{if(!success.get())f.delete();}
        },()->{if(id.equals(speechId))speechId=null;if(!success.get()){event("neural-speech-status","Синтез отменён или недоступен.");if(!turn.isEmpty())event("voice-tts-fail:"+turn,"Cancelled or unavailable");}});
    }
    @JavascriptInterface public synchronized void cancel(){importStop.set(true);textStop.set(true);neuralStop.set(true);recordStop.set(true);String tid=textId; boolean clear=cacheUsedByUi;cacheUsedByUi=false;if(tid!=null||clear)TEXT_CANCEL.execute(()->{try{if(tid!=null)textCall("cancel",tid,null);if(clear){android.os.Bundle a=new android.os.Bundle();a.putString("cache_scope",cacheScope);a.putBinder("cache_owner",cacheOwner);textCall("clear-cache",newSpeechId(),a);}}catch(RuntimeException ignored){}});String id=speechId;activity.runOnUiThread(this::releasePlayer);if(id!=null)SPEECH_CANCEL.execute(()->{try{speechCall("cancel",id,null);}catch(RuntimeException ignored){}});}
    void recognizeLegacy(String language,java.util.function.Consumer<String> completion){
        if(closed)return;
        if(busy.get()){event("speech-status","Дождись завершения текущей операции.");completion.accept("");return;}
        speech.start(language,completion);
    }
    @JavascriptInterface public void recognizeLocal(String language){if(!closed)speech.start(language);}
    @JavascriptInterface public void stopLocalSpeech(){speech.stop();}
    void pause(){event("voice-abort","");speech.stop();cancel();}
    void close(){closed=true;cancel();speech.close();}
}
