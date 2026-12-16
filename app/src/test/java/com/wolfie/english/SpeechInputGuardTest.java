package com.wolfie.english;
import org.junit.Test;
import java.io.IOException;
import java.util.Arrays;
import java.util.concurrent.CancellationException;
import static org.junit.Assert.*;
public class SpeechInputGuardTest {
 @Test(expected=SpeechInputGuard.NoSpeechException.class) public void rejectsDigitalSilence()throws Exception{SpeechInputGuard.validate(new float[16000],16000,()->false);}
 @Test(expected=SpeechInputGuard.NoSpeechException.class) public void rejectsConstantDc()throws Exception{float[] a=new float[1600];Arrays.fill(a,.001f);SpeechInputGuard.validate(a,16000,()->false);}
 @Test public void acceptsVeryQuietVariableInput()throws Exception{float[] a=new float[1600];a[799]=1/32768f;SpeechInputGuard.validate(a,16000,()->false);}
 @Test(expected=IOException.class) public void rejectsNonFinitePcm()throws Exception{float[] a=new float[1600];a[2]=Float.NaN;SpeechInputGuard.validate(a,16000,()->false);}
 @Test(expected=CancellationException.class) public void cancellationWins()throws Exception{SpeechInputGuard.validate(new float[1600],16000,()->true);}
 @Test public void rejectsDecoderMarkers()throws Exception{
  for(String s:new String[]{""," [ Silence ] ","[BLANK_AUDIO]","(music)","[NO_SPEECH]","[Noise][Silence]"}){
   try{SpeechInputGuard.requireTranscript(s);fail("accepted marker "+s);}catch(SpeechInputGuard.NoSpeechException expected){}
  }
 }
 @Test public void keepsActualWords()throws Exception{
  for(String s:new String[]{"Silence is important.","Music","I heard no speech.","[Silence] is a title."})assertEquals(s,SpeechInputGuard.requireTranscript(s));
 }
 @Test public void rejectsSeparatedDecoderMarkersWithoutBacktracking()throws Exception{
  for(String s:new String[]{"[Noise] [Silence]","(music)\t[NO_SPEECH]","[Noise]\n( silence ) [blank_audio]","[Noise]  [Silence] (music)","[noise]_[silence]","[NOISE] (MUSIC)\r\n[blank audio]","[Noise] ".repeat(10000)}){
   try{SpeechInputGuard.requireTranscript(s);fail("accepted marker sequence");}catch(SpeechInputGuard.NoSpeechException expected){}
  }
 }
 @Test public void preservesMixedAndUnrecognizedText()throws Exception{
  for(String s:new String[]{"[Noise] I can hear you.","The word [Silence] is a title.","Music and noise","[Noise] [unexpected]","[Noise] (music) hello","[Noise] [Silence","(noise]","[Noise] 42","The student said hello.","[noise] [silence] [applause]"})assertEquals(s,SpeechInputGuard.requireTranscript(s));
 }
}
