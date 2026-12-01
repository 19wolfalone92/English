package com.wolfie.english;
import android.content.Context;
import android.os.Bundle;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.*;
import java.util.UUID;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class SpeechProductIntegrationTest {
 @Test public void actualSeparateProcessSpeechAndVerifiedPack()throws Exception{
  Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();
  File fixture=new File(c.getFilesDir(),"cp84-speech-pack.zip");
  try(InputStream in=new FileInputStream(fixture)){SpeechModelStore.install(c,in,()->false);}
  SpeechModelStore.verify(c);assertTrue(SpeechModelStore.ready(c));
  android.util.Log.i("WolfieSpeechProduct","Pack path="+SpeechModelStore.root(c).getAbsolutePath()+" canonical="+SpeechModelStore.root(c).getCanonicalPath());
  String initialId=UUID.randomUUID().toString().replace("-","");
  File initialPcm=NeuralSpeechProvider.io(c,initialId,"pcm");
  try(InputStream in=new FileInputStream(new File(c.getFilesDir(),"cp84-human.pcm"));FileOutputStream out=new FileOutputStream(initialPcm)){byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)out.write(b,0,n);}
  try(VerifiedModelPack.Lease lease=SpeechModelStore.openVerified(c,()->false)){
   try{SpeechModelStore.verify(c);fail("Concurrent local verify accepted");}catch(IOException expected){}
   Bundle busy=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"asr",initialId,null);
   assertNotNull(busy);assertFalse("Remote ASR admitted while pack locked",busy.getBoolean("ok"));assertEquals("IOException",busy.getString("value"));
  }
  Bundle initial=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"asr",initialId,null);
  assertNotNull(initial);assertTrue(initial.getString("value"),initial.getBoolean("ok"));assertTrue(initial.getString("value").toLowerCase().contains("gospel"));assertTrue(initialPcm.delete());
  android.util.Log.i("WolfieSpeechProduct","Initial human ASR and cross-process lease exclusion PASS: "+initial.getString("value"));
  // Exercise repair with the actual pinned model ZIP, not synthetic model weights.
  File tokens=new File(SpeechModelStore.root(c),"whisper/tiny.en-tokens.txt");
  assertTrue(tokens.isFile());
  try(FileOutputStream out=new FileOutputStream(tokens)){out.write(0);}
  try{SpeechModelStore.verify(c);fail("Corrupt model accepted");}catch(IOException expected){}
  assertFalse(SpeechModelStore.ready(c));
  try(InputStream in=new ByteArrayInputStream(new byte[0])){try{SpeechModelStore.install(c,in,()->false);fail("Truncated replacement accepted");}catch(IOException expected){}}
  assertFalse(SpeechModelStore.ready(c));
  try(InputStream in=new FileInputStream(fixture)){SpeechModelStore.install(c,in,()->false);}
  SpeechModelStore.verify(c);assertTrue(SpeechModelStore.ready(c));
  assertFalse("Repair backup not removed",new File(c.getFilesDir(),"speech-models-v1.repair-old").exists());
  File[] stages=c.getFilesDir().listFiles((dir,name)->name.startsWith("speech-models-v1.stage-"));
  assertNotNull(stages);assertEquals("Interrupted stage not cleaned",0,stages.length);
  android.util.Log.i("WolfieSpeechProduct","Corrupt pinned pack rejected; invalid replacement rejected; actual pinned pack repaired and verified.");
  String id=UUID.randomUUID().toString().replace("-","");
  File pcm=NeuralSpeechProvider.io(c,id,"pcm");
  // Digital silence is a negative input, not speech. Confirm the provider
  // refuses it, then uses the actual public human recording in the same process.
  try(FileOutputStream out=new FileOutputStream(pcm)){out.write(new byte[32000]);}
  Bundle silent=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"asr",id,null);
  assertNotNull(silent);assertFalse(silent.getBoolean("ok"));assertEquals("NoSpeechException",silent.getString("value"));assertTrue(pcm.delete());
  android.util.Log.i("WolfieSpeechProduct","Digital silence rejected; actual human recording recovery follows.");
  try(InputStream in=new FileInputStream(new File(c.getFilesDir(),"cp84-human.pcm"));FileOutputStream out=new FileOutputStream(pcm)){byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)out.write(b,0,n);}
  Bundle asr=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"asr",id,null);
  assertNotNull(asr);assertTrue(asr.getString("value"),asr.getBoolean("ok"));assertTrue(asr.getString("value").toLowerCase().contains("gospel"));pcm.delete();
  Bundle args=new Bundle();args.putString("text","Please bring your ticket at nine.");args.putString("voice","en_GB-alba-medium");
  Bundle tts=c.getContentResolver().call(NeuralSpeechProvider.uri(c),"tts",id,args);assertNotNull(tts);assertTrue(tts.getString("value"),tts.getBoolean("ok"));
  File wav=NeuralSpeechProvider.io(c,id,"wav");assertTrue(wav.length()>1000);try(InputStream in=new FileInputStream(wav)){byte[] b=new byte[12];assertEquals(12,in.read(b));assertEquals("RIFF",new String(b,0,4,java.nio.charset.StandardCharsets.US_ASCII));assertEquals("WAVE",new String(b,8,4,java.nio.charset.StandardCharsets.US_ASCII));}
  android.util.Log.i("WolfieSpeechProduct","ASR="+asr.getString("value")+"; TTS WAV bytes="+wav.length()+" sampleRate="+tts.getString("value"));wav.delete();
 }
}
