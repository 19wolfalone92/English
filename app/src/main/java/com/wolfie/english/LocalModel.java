package com.wolfie.english;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/** Model storage is private. No network, no progress writes. One generation at a time. */
public final class LocalModel {
    private static final long MAX_BYTES=3L*1024*1024*1024;
    private static final long MIN_FREE=128L*1024*1024;
    private static final class NativeBackend {
        static final boolean AVAILABLE;
        static { boolean ok=false; try {System.loadLibrary("wolfie_llm");ok=true;} catch(LinkageError e){} AVAILABLE=ok; }
    }
    public static boolean available(){return NativeBackend.AVAILABLE;}
    public interface Sink { void onText(String text); }
    private final GenerationControl control=new GenerationControl();
    // Set only by private debug instrumentation. Release activation requires a later qualification decision.
    static final boolean KV_CACHE_QUALIFIED=false;
    private static volatile boolean cacheTouched,managerTouched;
    private int modelHit,contextHit;
    @SuppressWarnings("unused") private void traceManagerStats(int model,int context){modelHit=model;contextHit=context;}
    int modelHit(){return modelHit;} int contextHit(){return contextHit;}
    static void evictModel(){if(managerTouched&&available())evictModelNative();}
    static boolean modelResident(){return managerTouched&&available()&&modelResidentNative();}
    private static native void evictModelNative();
    private static native boolean modelResidentNative();
    private MessageDigest tokenTrace;private String traceHash;private int reusedTokens,snapshotBytes;
    @SuppressWarnings("unused") private void traceNativeToken(int v){tokenTrace.update((byte)(v>>>24));tokenTrace.update((byte)(v>>>16));tokenTrace.update((byte)(v>>>8));tokenTrace.update((byte)v);}
    @SuppressWarnings("unused") private void traceCacheStats(int reused,int bytes){reusedTokens=reused;snapshotBytes=bytes;}
    String traceHash(){return traceHash;} int reusedTokens(){return reusedTokens;} int snapshotBytes(){return snapshotBytes;}
    static void clearCache(){if(cacheTouched&&available())clearCacheNative();}
    private static native void clearCacheNative();
    public GenerationControl.Ticket prepare(){return control.prepare();}
    public void cancel(){control.cancel();}
    public boolean isCancelled(){return control.isCancelled();}
    public boolean wasCancelled(GenerationControl.Ticket ticket){return control.wasCancelled(ticket); }
    public void abandon(GenerationControl.Ticket ticket){control.finish(ticket);}
    private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format(java.util.Locale.ROOT,"%02x",x&255));return s.toString();}
    /** Expected digest must come from a trusted source, not from the untrusted imported file. */
    public static File importModel(InputStream source, File root, String expected) throws Exception {
        if(expected==null||!expected.matches("[0-9a-f]{64}"))throw new IOException("Expected SHA-256 required");
        if(!root.isDirectory()&&!root.mkdirs())throw new IOException("Model store unavailable");
        File destination=new File(root,expected+".gguf");
        File stage=File.createTempFile("model-",".part",root);boolean committed=false;
        try{
            MessageDigest hash=MessageDigest.getInstance("SHA-256");long size=0;byte[] first=new byte[4];int firstSize=0;
            try(FileOutputStream out=new FileOutputStream(stage)){
                byte[] b=new byte[65536];int n;while((n=source.read(b))!=-1){if(Thread.currentThread().isInterrupted())throw new InterruptedIOException("Model import cancelled");if(n>MAX_BYTES-size||root.getUsableSpace()<MIN_FREE+n)throw new IOException("Model size/free-space limit");
                    for(int i=0;i<n&&firstSize<4;i++)first[firstSize++]=b[i];size+=n;hash.update(b,0,n);out.write(b,0,n);}
                out.getFD().sync();
            }
            if(size<32||first[0]!='G'||first[1]!='G'||first[2]!='U'||first[3]!='F'||!hex(hash.digest()).equals(expected))throw new IOException("GGUF header or SHA-256 mismatch");
            // Never replace an already installed model silently. A retry verifies existing bytes.
            if(destination.exists()){verify(destination,expected);return destination;}
            if(!stage.renameTo(destination))throw new IOException("Atomic model publish failed");committed=true;return destination;
        }finally{if(!committed)stage.delete();}
    }
    public static void verify(File model,String expected)throws Exception{verify(model,expected,()->false);}
    private static void verify(File model,String expected,java.util.function.BooleanSupplier cancelled)throws Exception{
        if(expected==null||!expected.matches("[0-9a-f]{64}")||!model.isFile()||model.length()<32||model.length()>MAX_BYTES)throw new IOException("Invalid model identity");
        MessageDigest d=MessageDigest.getInstance("SHA-256");try(InputStream in=new FileInputStream(model)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1){if(Thread.currentThread().isInterrupted()||cancelled.getAsBoolean())throw new InterruptedIOException();d.update(b,0,n);}}if(!hex(d.digest()).equals(expected))throw new IOException("Model digest mismatch");
    }
    /** Worker-thread only; caller checks device available RAM. Native session is freed on every return. */
    public int generate(File model,String expected,String prompt,int maxTokens,Sink sink)throws Exception{
        GenerationControl.Ticket ticket=prepare();
        return generatePrepared(ticket,model,expected,prompt,maxTokens,sink);
    }
    public int generatePrepared(GenerationControl.Ticket ticket,File model,String expected,String prompt,int maxTokens,Sink sink)throws Exception{
        return generatePrepared(ticket,model,expected,prompt,maxTokens,sink,null,false,0);
    }
    int generatePrepared(GenerationControl.Ticket ticket,File model,String expected,String prompt,int maxTokens,Sink sink,String scope,boolean trace,int ordinalChoices)throws Exception{
        return generatePrepared(ticket,model,expected,prompt,maxTokens,sink,scope,trace,ordinalChoices,null,0);
    }
    int generatePrepared(GenerationControl.Ticket ticket,File model,String expected,String prompt,int maxTokens,Sink sink,String scope,boolean trace,int ordinalChoices,String managerScope,int managerMode)throws Exception{
        control.start(ticket);boolean success=false;
        if(scope!=null)cacheTouched=true;
        if(managerMode>0)managerTouched=true;
        try{
        if(control.isCancelled())return 0;
        if(!available())throw new IOException("Native inference unavailable");if(prompt==null||prompt.trim().isEmpty()||prompt.getBytes(StandardCharsets.UTF_8).length>4096||prompt.contains("<|"))throw new IllegalArgumentException("Invalid prompt");
        if(maxTokens<1||maxTokens>256||sink==null)throw new IllegalArgumentException("Generation limits");
        if(control.isCancelled())return 0;
        long verify=PerfTrace.now();verify(model,expected,control::isCancelled);PerfTrace.end("qwen_verify",verify);if(control.isCancelled())return 0;
        if(scope!=null&&!scope.matches("[0-9a-f]{32}"))throw new IOException("Cache scope");
        if(managerMode<0||managerMode>4||(managerMode>0&&(managerScope==null||!managerScope.matches("[0-9a-f]{32}"))))throw new IOException("Manager scope");
        tokenTrace=trace?MessageDigest.getInstance("SHA-256"):null;traceHash=null;reusedTokens=snapshotBytes=modelHit=contextHit=0;
        int result=generateNative(model.getAbsolutePath().getBytes(StandardCharsets.UTF_8),prompt.getBytes(StandardCharsets.UTF_8),maxTokens,sink,scope==null?null:scope.getBytes(StandardCharsets.UTF_8),expected.getBytes(StandardCharsets.UTF_8),trace,ordinalChoices,managerScope==null?null:managerScope.getBytes(StandardCharsets.UTF_8),managerMode);
        if(trace)traceHash=hex(tokenTrace.digest());success=result>0&&!control.isCancelled();return result;
        }catch(InterruptedIOException e){if(control.isCancelled())return 0;throw e;}finally{tokenTrace=null;if(!success||control.isCancelled()){clearCache();evictModel();}control.finish(ticket);}
    }
    private native int generateNative(byte[] modelPath,byte[] prompt,int maxTokens,Sink sink,byte[] scope,byte[] digest,boolean trace,int ordinalChoices,byte[] managerScope,int managerMode);
}
