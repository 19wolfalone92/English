package com.wolfie.english;
import android.content.Context;
import android.os.SystemClock;
import android.util.Log;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.k2fsa.sherpa.onnx.GeneratedAudio;
import java.io.*;
import java.nio.*;
import org.junit.*;
import org.junit.runner.RunWith;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class SpeechProbeTest {
 private File root(){return new File(InstrumentationRegistry.getInstrumentation().getTargetContext().getFilesDir(),"speech-fixtures");}
 @Test public void whisperSmoke()throws Exception{
  byte[] raw=NeuralSpeechEvidenceTest.read(new File(root(),"human-0.pcm"));
  ShortBuffer s=ByteBuffer.wrap(raw).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer();float[] x=new float[s.remaining()];for(int i=0;i<x.length;i++)x[i]=s.get()/32768f;
  Log.i("WolfieSpeechProbe","Whisper start; samples="+x.length);
  long start=SystemClock.elapsedRealtime();String text=new NeuralSpeechEngine().recognize(new File(root(),"whisper"),x,16000,()->false);
  Log.i("WolfieSpeechProbe","Whisper elapsedMs="+(SystemClock.elapsedRealtime()-start)+" actual="+text);
  assertFalse(text.trim().isEmpty());
 }
 @Test public void piperSmoke()throws Exception{
  Log.i("WolfieSpeechProbe","Piper start");long start=SystemClock.elapsedRealtime();
  GeneratedAudio a=new NeuralSpeechEngine().synthesize(new File(root(),"en_US-ljspeech-medium"),"en_US-ljspeech-medium.onnx","The train leaves at nine. Please bring your ticket.",()->false);
  assertTrue(a.save(new File(root(),"smoke.wav").getAbsolutePath()));
  Log.i("WolfieSpeechProbe","Piper elapsedMs="+(SystemClock.elapsedRealtime()-start)+" samples="+a.getSamples().length+" rate="+a.getSampleRate());
 }
}
