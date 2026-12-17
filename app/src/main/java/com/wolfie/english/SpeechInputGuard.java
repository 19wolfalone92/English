package com.wolfie.english;

import java.io.IOException;
import java.util.Locale;
import java.util.function.BooleanSupplier;
import java.util.concurrent.CancellationException;

/** Fail closed for digital silence/DC and exact non-speech decoder markers.
 * Not a voice-activity detector or pronunciation score. No amplitude threshold
 * rejects genuine low-volume speech. Never store or log private audio. */
final class SpeechInputGuard {
    static final class NoSpeechException extends IOException {
        NoSpeechException(){super("No usable speech");}
    }
    private SpeechInputGuard(){}
    static void validate(float[] samples,int rate,BooleanSupplier stop)throws IOException{
        if(rate!=16000||samples==null||samples.length<1600||samples.length>480000)throw new IOException("Expected 0.1–30 seconds of 16kHz mono audio");
        float min=Float.POSITIVE_INFINITY,max=Float.NEGATIVE_INFINITY;
        for(int i=0;i<samples.length;i++){
            if((i&4095)==0&&(stop.getAsBoolean()||Thread.currentThread().isInterrupted()))throw new CancellationException();
            float x=samples[i];if(!Float.isFinite(x)||Math.abs(x)>1.001f)throw new IOException("Invalid PCM");
            min=Math.min(min,x);max=Math.max(max,x);
        }
        if(stop.getAsBoolean()||Thread.currentThread().isInterrupted())throw new CancellationException();
        if(min==max)throw new NoSpeechException();
    }
    static String requireTranscript(String value)throws IOException{
        if(value==null)throw new NoSpeechException();
        String text=value.trim(),normalized=text.toLowerCase(Locale.ROOT).replaceAll("[\\s_]+"," ");
        if(text.isEmpty()||normalized.matches("(?:(?:\\[\\s*(?:silence|blank audio|no speech|music|noise)\\s*\\]|\\(\\s*(?:silence|blank audio|no speech|music|noise)\\s*\\)) *+)++"))throw new NoSpeechException();
        return text;
    }
}
