package com.wolfie.english;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import java.io.*;
import java.nio.*;
import java.util.concurrent.atomic.AtomicBoolean;
import com.k2fsa.sherpa.onnx.GeneratedAudio;

/** Private separate process: never co-load the Sherpa runtime with GEC/llama in UI process. */
public final class NeuralSpeechProvider extends ContentProvider {
 private static final Object LOCK=new Object();private static String active;private static AtomicBoolean stopped;
 @Override public boolean onCreate(){return true;}
 static Uri uri(Context c){return Uri.parse("content://"+c.getPackageName()+".neural-speech");}
 static File io(Context c,String id,String ext)throws IOException{
  if(!id.matches("[0-9a-f]{32}")||!ext.matches("pcm|wav"))throw new IOException("Invalid request");
  File dir=new File(c.getFilesDir(),"speech-io");if(!dir.isDirectory()&&!dir.mkdirs())throw new IOException("IO directory");return new File(dir,id+"."+ext);
 }
 static Bundle reply(boolean ok,String value){Bundle b=new Bundle();b.putBoolean("ok",ok);b.putString("value",value);return b;}
 @Override public Bundle call(String method,String id,Bundle extras){
  Context c=getContext();if(c==null||Binder.getCallingUid()!=android.os.Process.myUid()||id==null||!id.matches("[0-9a-f]{32}"))return reply(false,"Rejected");
  if("cancel".equals(method)){synchronized(LOCK){if(id.equals(active)&&stopped!=null)stopped.set(true);}return reply(true,"");}
  if(!"asr".equals(method)&&!"tts".equals(method))return reply(false,"Unknown operation");
  AtomicBoolean stop=new AtomicBoolean();synchronized(LOCK){if(active!=null)return reply(false,"Speech engine busy");active=id;stopped=stop;}
  int asrPhase="asr".equals(method)?1:0; // 1=verify, 2=PCM, 3=recognize; 0=not ASR
  long operation=PerfTrace.now();long verify=PerfTrace.now();
  int[] asrVerify=asrPhase==1?new int[1]:null;
  try(VerifiedModelPack.Lease lease=asrVerify==null?SpeechModelStore.openVerified(c,stop::get):SpeechModelStore.openVerified(c,stop::get,asrVerify)){
   PerfTrace.end(method+"_verify",verify);
   if(stop.get())return reply(false,"Cancelled");
   NeuralSpeechEngine e=new NeuralSpeechEngine();File root=SpeechModelStore.root(c);
   if("asr".equals(method)){
    asrPhase=2;
    File f=io(c,id,"pcm");if(f.length()<3200||f.length()>960000||f.length()%2!=0)throw new IOException("PCM size");
    byte[] b;try(InputStream in=new FileInputStream(f)){b=ProgressCodec.readBounded(in,960000);}
    ShortBuffer s=ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer();float[] x=new float[s.remaining()];for(int i=0;i<x.length;i++)x[i]=s.get()/32768f;
    asrPhase=3;
    String result=e.recognize(new File(root,"whisper"),x,16000,stop::get);if(!stop.get())PerfTrace.end("asr_complete",operation);return stop.get()?reply(false,"Cancelled"):reply(true,result);
   }
   if(extras==null)throw new IOException("Missing input");String voice=extras.getString("voice",""),text=extras.getString("text","");
   if(!voice.equals("en_US-ljspeech-medium")&&!voice.equals("en_GB-alba-medium"))throw new IOException("Voice");
   GeneratedAudio a=e.synthesize(new File(root,voice),voice+".onnx",text,stop::get);File out=io(c,id,"wav");
   if(stop.get()||!a.save(out.getAbsolutePath())||!out.isFile()||out.length()<44||out.length()>6000000){out.delete();throw new IOException("Invalid output");}
   PerfTrace.end("tts_complete",operation);return reply(true,Integer.toString(a.getSampleRate()));
  }catch(Exception|LinkageError ex){
   if(asrPhase!=0&&!stop.get()&&!(ex instanceof java.util.concurrent.CancellationException))try{PerfTrace.count("asr_failure",asrPhase);}catch(RuntimeException ignored){}
   if(asrPhase==1&&asrVerify[0]!=0&&!stop.get()&&!Thread.currentThread().isInterrupted()&&!(ex instanceof java.util.concurrent.CancellationException)&&!(ex instanceof InterruptedIOException))try{PerfTrace.count("asr_verify_failure",asrVerify[0]);}catch(RuntimeException ignored){}
   return reply(false,ex.getClass().getSimpleName());
  }finally{synchronized(LOCK){active=null;stopped=null;}}
 }
 @Override public Cursor query(Uri u,String[] p,String s,String[] a,String o){throw new UnsupportedOperationException();}
 @Override public String getType(Uri u){return null;}
 @Override public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
 @Override public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
 @Override public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
}
