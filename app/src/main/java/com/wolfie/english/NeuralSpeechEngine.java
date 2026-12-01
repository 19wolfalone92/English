package com.wolfie.english;

import com.k2fsa.sherpa.onnx.*;
import java.io.*;
import java.util.concurrent.CancellationException;
import java.util.function.BooleanSupplier;

/** One offline speech backend for Whisper and Piper. No network, no system ASR/TTS fallback.
 * Candidate accepts vetted private model directories; sessions are released per operation.
 */
public final class NeuralSpeechEngine {
    private static File require(File dir,String name)throws IOException{
        File f=new File(dir,name);
        if(!f.isFile()||f.length()==0||!f.getCanonicalFile().getParentFile().equals(dir.getCanonicalFile()))throw new IOException("Missing model file: "+name);
        return f;
    }
    private static void check(BooleanSupplier stop){if(stop.getAsBoolean()||Thread.currentThread().isInterrupted())throw new CancellationException();}
    public synchronized String recognize(File dir,float[] samples,int rate,BooleanSupplier stop)throws IOException{
        check(stop);SpeechInputGuard.validate(samples,rate,stop);
        OfflineWhisperModelConfig w=new OfflineWhisperModelConfig();
        w.setEncoder(require(dir,"tiny.en-encoder.int8.onnx").getAbsolutePath());
        w.setDecoder(require(dir,"tiny.en-decoder.int8.onnx").getAbsolutePath());w.setLanguage("en");w.setTask("transcribe");
        OfflineModelConfig m=new OfflineModelConfig();m.setWhisper(w);m.setTokens(require(dir,"tiny.en-tokens.txt").getAbsolutePath());m.setNumThreads(2);m.setProvider("cpu");m.setDebug(false);
        OfflineRecognizerConfig cfg=new OfflineRecognizerConfig();cfg.setModelConfig(m);cfg.getFeatConfig().setSampleRate(16000);cfg.getFeatConfig().setFeatureDim(80);
        long load=PerfTrace.now();OfflineRecognizer r=new OfflineRecognizer(null,cfg);PerfTrace.end("asr_load",load);
        try{check(stop);OfflineStream s=r.createStream();try{long inference=PerfTrace.now();s.acceptWaveform(samples,rate);r.decode(s);check(stop);String result=SpeechInputGuard.requireTranscript(r.getResult(s).getText());PerfTrace.end("asr_inference",inference);return result;}finally{s.release();}}finally{r.release();}
    }
    // Sherpa JNI resolves invoke(float[]) -> java.lang.Integer, not the erased
    // Java lambda bridge invoke(Object). Keep an explicit typed method.
    public static final class TtsCallback implements kotlin.jvm.functions.Function1<float[],Integer> {
        private final BooleanSupplier stop;
        TtsCallback(BooleanSupplier stop){this.stop=stop;}
        @Override public Integer invoke(float[] samples){return stop.getAsBoolean()?0:1;}
    }
    public synchronized GeneratedAudio synthesize(File dir,String modelName,String text,BooleanSupplier stop)throws IOException{
        check(stop);if(text==null||text.trim().isEmpty()||text.length()>500||text.contains("\u0000"))throw new IOException("Text limit");
        if(!modelName.equals("en_US-ljspeech-medium.onnx")&&!modelName.equals("en_GB-alba-medium.onnx"))throw new IOException("Unqualified voice");
        File data=new File(dir,"espeak-ng-data");if(!data.isDirectory())throw new IOException("Phonemizer data missing");
        OfflineTtsVitsModelConfig v=new OfflineTtsVitsModelConfig();v.setModel(require(dir,modelName).getAbsolutePath());v.setTokens(require(dir,"tokens.txt").getAbsolutePath());v.setDataDir(data.getAbsolutePath());
        OfflineTtsModelConfig m=new OfflineTtsModelConfig();m.setVits(v);m.setNumThreads(2);m.setProvider("cpu");m.setDebug(false);
        OfflineTtsConfig c=new OfflineTtsConfig();c.setModel(m);c.setMaxNumSentences(2);
        long load=PerfTrace.now();OfflineTts t=new OfflineTts(null,c);PerfTrace.end("tts_load",load);
        try{check(stop);long inference=PerfTrace.now();GeneratedAudio a=t.generateWithCallback(text,0,1.0f,new TtsCallback(stop));check(stop);PerfTrace.end("tts_inference",inference);
            if(a.getSampleRate()<8000||a.getSampleRate()>48000||a.getSamples().length==0||a.getSamples().length>60*a.getSampleRate())throw new IOException("Invalid synthesized audio");
            double power=0;for(float x:a.getSamples()){if(!Float.isFinite(x)||Math.abs(x)>1.1f)throw new IOException("Invalid synthesized sample");power+=x*x;}if(power/a.getSamples().length<1e-8)throw new IOException("Silent synthesis");
            return a;
        }finally{t.release();}
    }
}
