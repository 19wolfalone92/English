package com.wolfie.english;

import ai.onnxruntime.*;
import org.json.*;
import java.io.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.CancellationException;
import java.util.function.BooleanSupplier;

/** Offline GEC candidate with original Hugging Face tokenizer; proposals only.
 * Outputs are proposals, not authoritative grades. Sessions are owned by this engine.
 */
public final class GecEngine implements AutoCloseable {
    static final String[] NAMES={"encoder_model_quant.onnx","init_decoder_quant.onnx","tokenizer.json"};
    static final String[] SHA={"ba0b3277cd0b956070d41d9fd57d36620171a4325e1a2a946afaee2354dd784d","472a1609d7cc004424826ed61dc99a59dc7ec07d9c43e9394fbeb3595734a596","d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335"};
    private final OrtEnvironment env;
    private final OrtSession encoder, decoder;
    private final ExactTokenizer tokenizer;
    private boolean closed;
    static final class UnrepresentableInput extends IOException { UnrepresentableInput(){super("Unsupported input vocabulary; original preserved");} }
    static final class UnrepresentableOutput extends IOException { UnrepresentableOutput(){super("Unsupported generated token; original preserved");} }
    static void verify(File f,String sha) throws Exception {
        MessageDigest d=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new FileInputStream(f)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)d.update(b,0,n);}
        StringBuilder h=new StringBuilder();for(byte b:d.digest())h.append(String.format(Locale.ROOT,"%02x",b&255));
        if(!h.toString().equals(sha))throw new IOException("Model integrity failure: "+f.getName());
    }
    public GecEngine(File directory) throws Exception {
        for(int i=0;i<NAMES.length;i++)verify(new File(directory,NAMES[i]),SHA[i]);
        tokenizer=new ExactTokenizer(new File(directory,NAMES[2]));
        env=OrtEnvironment.getEnvironment();env.setTelemetry(false);
        OrtSession e=null,d=null;
        try(OrtSession.SessionOptions options=new OrtSession.SessionOptions()){
            options.setIntraOpNumThreads(2);options.setInterOpNumThreads(1);
            e=env.createSession(new File(directory,NAMES[0]).getAbsolutePath(),options);
            d=env.createSession(new File(directory,NAMES[1]).getAbsolutePath(),options);
        }catch(Exception ex){if(e!=null)e.close();if(d!=null)d.close();throw ex;}
        encoder=e;decoder=d;
    }
    public long[] tokenize(String raw) throws IOException {
        if(raw==null||raw.length()>1024||raw.trim().isEmpty()||raw.contains("<")||raw.contains(">"))throw new IllegalArgumentException("Invalid bounded learner text");
        for(int i=0;i<raw.length();i++){char c=raw.charAt(i);if(Character.isISOControl(c)&&c!='\t'&&c!='\n'&&c!='\r')throw new IllegalArgumentException("Control character");if(Character.isHighSurrogate(c)){if(i+1>=raw.length()||!Character.isLowSurrogate(raw.charAt(++i)))throw new IllegalArgumentException("Invalid Unicode");}else if(Character.isLowSurrogate(c))throw new IllegalArgumentException("Invalid Unicode");}
        long[] ids=tokenizer.encode(raw);
        if(ids==null||ids.length<2||ids.length>256||ids[ids.length-1]!=1)throw new IOException("Input token limit or invalid EOS");
        for(long id:ids)if(id<0||id>=32128)throw new IOException("Invalid token");
        return ids;
    }
    private static void check(BooleanSupplier stop){if(stop.getAsBoolean()||Thread.currentThread().isInterrupted())throw new CancellationException();}
    public synchronized String propose(String raw,BooleanSupplier stop) throws Exception {
        if(closed)throw new IllegalStateException("Closed");check(stop);
        long[] ids=tokenize(raw);for(int i=0;i<ids.length-1;i++)if(!GecTokenDomain.isTextToken(ids[i]))throw new UnrepresentableInput();
        long[] mask=new long[ids.length];Arrays.fill(mask,1);
        try(OnnxTensor input=OnnxTensor.createTensor(env,new long[][]{ids});OnnxTensor attention=OnnxTensor.createTensor(env,new long[][]{mask});
            OrtSession.Result encoded=encoder.run(Map.of("input_ids",input,"attention_mask",attention))){
            OnnxTensor hidden=(OnnxTensor)encoded.get("hidden_states").orElseThrow(()->new IOException("Missing hidden states"));
            long[] prefix={0};
            for(int step=0;step<128;step++){
                check(stop);int next;
                try(OnnxTensor p=OnnxTensor.createTensor(env,new long[][]{prefix});
                    OrtSession.Result decoded=decoder.run(Map.of("input_ids",p,"encoder_attention_mask",attention,"encoder_hidden_states",hidden),Set.of("logits"))){
                    OnnxTensor logits=(OnnxTensor)decoded.get("logits").orElseThrow(()->new IOException("Missing logits"));
                    FloatBuffer b=logits.getFloatBuffer();int offset=(prefix.length-1)*32128;
                    if(b.limit()!=prefix.length*32128)throw new IOException("Unexpected logits shape");
                    float best=Float.NEGATIVE_INFINITY;next=-1;
                    for(int i=0;i<32128;i++){float v=b.get(offset+i);if(!Float.isFinite(v))throw new IOException("Non-finite logit");if(v>best){best=v;next=i;}}
                }
                check(stop);if(next==1){String out=tokenizer.decode(Arrays.copyOfRange(prefix,1,prefix.length)).trim();if(out.isEmpty())throw new IOException("Empty proposal");return out;}
                if(!GecTokenDomain.isTextToken(next))throw new UnrepresentableOutput();
                prefix=Arrays.copyOf(prefix,prefix.length+1);prefix[prefix.length-1]=next;
            }
        }
        throw new IOException("Generation did not reach EOS");
    }
    @Override public synchronized void close() throws OrtException {if(!closed){closed=true;try{decoder.close();}finally{encoder.close();}}}
}
