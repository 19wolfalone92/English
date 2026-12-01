package com.wolfie.english;
import android.content.Context;
import android.os.SystemClock;
import android.util.Log;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.k2fsa.sherpa.onnx.GeneratedAudio;
import java.io.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.CancellationException;
import org.json.*;
import org.junit.*;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class NeuralSpeechEvidenceTest {
 static String[] words(String s){s=s.toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9' ]"," ").trim().replaceAll(" +"," ");return s.isEmpty()?new String[0]:s.split(" ");}
 static int edits(String[] a,String[] b){int[] row=new int[b.length+1];for(int j=0;j<=b.length;j++)row[j]=j;for(int i=1;i<=a.length;i++){int prior=row[0];row[0]=i;for(int j=1;j<=b.length;j++){int old=row[j];row[j]=Math.min(Math.min(row[j]+1,row[j-1]+1),prior+(a[i-1].equals(b[j-1])?0:1));prior=old;}}return row[b.length];}
 static byte[] read(File f)throws IOException{try(InputStream in=new FileInputStream(f);ByteArrayOutputStream o=new ByteArrayOutputStream()){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1){if(o.size()+n>4000000)throw new IOException("Fixture limit");o.write(b,0,n);}return o.toByteArray();}}
 @Test public void actualWhisper()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();File root=new File(c.getFilesDir(),"speech-fixtures");
  NeuralSpeechEngine e=new NeuralSpeechEngine();JSONArray manifest=new JSONArray(new String(read(new File(root,"manifest.json")),StandardCharsets.UTF_8));JSONArray results=new JSONArray();int errors=0,total=0;
  for(int i=0;i<manifest.length();i++){
   JSONObject m=manifest.getJSONObject(i);String id=m.getString("id");assertTrue(id.matches("[a-z0-9-]+"));
   byte[] raw=read(new File(root,id+".pcm"));assertEquals(0,raw.length%2);ShortBuffer sb=ByteBuffer.wrap(raw).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer();float[] x=new float[sb.remaining()];for(int j=0;j<x.length;j++)x[j]=sb.get()/32768f;
   long start=SystemClock.elapsedRealtime();String hyp=e.recognize(new File(root,"whisper"),x,16000,()->false);int err=edits(words(m.getString("reference")),words(hyp)),n=words(m.getString("reference")).length;
   if(m.getString("kind").equals("human-clean")){errors+=err;total+=n;}
   JSONObject r=new JSONObject().put("id",id).put("kind",m.getString("kind")).put("reference",m.getString("reference")).put("hypothesis",hyp).put("errors",err).put("words",n).put("elapsedMs",SystemClock.elapsedRealtime()-start);results.put(r);Log.i("WolfieSpeechEvidence",r.toString());
  }
  assertTrue(total>0);Log.i("WolfieSpeechEvidence","human-clean WER="+((double)errors/total)+" words="+total+" errors="+errors);
  try(FileOutputStream out=new FileOutputStream(new File(root,"results.json"))){out.write(results.toString().getBytes(StandardCharsets.UTF_8));}
 }
 @Test public void actualPiper()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();File root=new File(c.getFilesDir(),"speech-fixtures");
  NeuralSpeechEngine e=new NeuralSpeechEngine();
  // Independent process for synthesis; no acceptance threshold changed.
  for(String locale:new String[]{"en_US-ljspeech-medium","en_GB-alba-medium"}){
   File dir=new File(root,locale);
   for(int i=0;i<2;i++){String prompt=i==0?"Dr. Smith will arrive at 10:30. Please bring two books.":"I haven't seen you since Monday. How are you?";
    long start=SystemClock.elapsedRealtime();GeneratedAudio a=e.synthesize(dir,locale+".onnx",prompt,()->false);long ms=SystemClock.elapsedRealtime()-start;
    assertTrue(a.save(new File(root,locale+"-"+i+".wav").getAbsolutePath()));Log.i("WolfieSpeechEvidence","TTS "+locale+" "+i+" ms="+ms+" samples="+a.getSamples().length+" rate="+a.getSampleRate());
   }
   try{e.synthesize(dir,locale+".onnx","Cancelled.",()->true);fail("cancel ignored");}catch(CancellationException ok){}
   java.util.concurrent.atomic.AtomicInteger checks=new java.util.concurrent.atomic.AtomicInteger();
   try{e.synthesize(dir,locale+".onnx","This is the first sentence. This is the second sentence.",()->checks.incrementAndGet()>=3);fail("active cancel ignored");}catch(CancellationException ok){assertTrue(checks.get()>=3);}
   GeneratedAudio recovered=e.synthesize(dir,locale+".onnx","The lesson continues.",()->false);assertTrue(recovered.getSamples().length>0);
   Log.i("WolfieSpeechEvidence","TTS cancellation and recovery "+locale+" checks="+checks.get());
  }
 }
}
