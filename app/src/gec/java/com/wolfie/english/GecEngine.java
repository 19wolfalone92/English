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

/** Experimental offline GEC. ASCII input only until full normalization parity is proven.
 * Outputs are proposals, not authoritative grades. Sessions are owned by this engine.
 */
public final class GecEngine implements AutoCloseable {
    private static final String[] NAMES={"encoder_model_quant.onnx","init_decoder_quant.onnx","tokenizer.json"};
    private static final String[] SHA={"ba0b3277cd0b956070d41d9fd57d36620171a4325e1a2a946afaee2354dd784d","472a1609d7cc004424826ed61dc99a59dc7ec07d9c43e9394fbeb3595734a596","d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335"};
    private final OrtEnvironment env;
    private final OrtSession encoder, decoder;
    private final String[] pieces;
    private final Map<Character,List<Integer>> index=new HashMap<>();
    private final double[] scores;
    private boolean closed;
    private static void verify(File f,String sha) throws Exception {
        MessageDigest d=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new FileInputStream(f)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)d.update(b,0,n);}
        StringBuilder h=new StringBuilder();for(byte b:d.digest())h.append(String.format(Locale.ROOT,"%02x",b&255));
        if(!h.toString().equals(sha))throw new IOException("Model integrity failure: "+f.getName());
    }
    public GecEngine(File directory) throws Exception {
        for(int i=0;i<NAMES.length;i++)verify(new File(directory,NAMES[i]),SHA[i]);
        ByteArrayOutputStream data=new ByteArrayOutputStream();
        try(InputStream in=new FileInputStream(new File(directory,NAMES[2]))){byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)data.write(b,0,n);}
        JSONObject model=new JSONObject(new String(data.toByteArray(),StandardCharsets.UTF_8)).getJSONObject("model");
        if(!"Unigram".equals(model.getString("type"))||model.getInt("unk_id")!=2)throw new IOException("Unexpected tokenizer");
        JSONArray vocab=model.getJSONArray("vocab");pieces=new String[vocab.length()];scores=new double[vocab.length()];
        for(int i=0;i<vocab.length();i++){JSONArray row=vocab.getJSONArray(i);String p=pieces[i]=row.getString(0);scores[i]=row.getDouble(1);
            if(i>2&&!p.isEmpty()&&!p.startsWith("<"))index.computeIfAbsent(p.charAt(0),k->new ArrayList<>()).add(i);}
        env=OrtEnvironment.getEnvironment();env.setTelemetry(false);
        OrtSession e=null,d=null;
        try(OrtSession.SessionOptions options=new OrtSession.SessionOptions()){
            options.setIntraOpNumThreads(2);options.setInterOpNumThreads(1);
            e=env.createSession(new File(directory,NAMES[0]).getAbsolutePath(),options);
            d=env.createSession(new File(directory,NAMES[1]).getAbsolutePath(),options);
        }catch(Exception ex){if(e!=null)e.close();if(d!=null)d.close();throw ex;}
        encoder=e;decoder=d;
    }
    public long[] tokenize(String raw){
        if(raw==null||raw.length()>512||raw.trim().isEmpty()||!raw.matches("[ -~]+")||raw.contains("<")||raw.contains(">"))throw new IllegalArgumentException("Only bounded plain ASCII English is qualified");
        String s=raw.replaceAll(" +"," ").replace(' ','▁');if(!s.startsWith("▁"))s="▁"+s;
        int n=s.length();double[] dp=new double[n+1];Arrays.fill(dp,Double.NEGATIVE_INFINITY);dp[0]=0;
        int[] prev=new int[n+1],token=new int[n+1];
        for(int i=0;i<n;i++)if(Double.isFinite(dp[i])){
            for(int id:index.getOrDefault(s.charAt(i),Collections.emptyList())){
                String p=pieces[id];int j=i+p.length();if(j<=n&&s.startsWith(p,i)&&dp[i]+scores[id]>dp[j]){dp[j]=dp[i]+scores[id];prev[j]=i;token[j]=id;}
            }
        }
        if(!Double.isFinite(dp[n]))throw new IllegalArgumentException("Unsupported token");
        ArrayList<Long> ids=new ArrayList<>();for(int j=n;j>0;j=prev[j])ids.add((long)token[j]);Collections.reverse(ids);ids.add(1L);
        if(ids.size()>128)throw new IllegalArgumentException("Input token limit");long[] a=new long[ids.size()];for(int i=0;i<a.length;i++)a[i]=ids.get(i);return a;
    }
    private static void check(BooleanSupplier stop){if(stop.getAsBoolean()||Thread.currentThread().isInterrupted())throw new CancellationException();}
    public synchronized String propose(String raw,BooleanSupplier stop) throws Exception {
        if(closed)throw new IllegalStateException("Closed");check(stop);
        long[] ids=tokenize(raw),mask=new long[ids.length];Arrays.fill(mask,1);
        try(OnnxTensor input=OnnxTensor.createTensor(env,new long[][]{ids});OnnxTensor attention=OnnxTensor.createTensor(env,new long[][]{mask});
            OrtSession.Result encoded=encoder.run(Map.of("input_ids",input,"attention_mask",attention))){
            OnnxTensor hidden=(OnnxTensor)encoded.get("hidden_states").orElseThrow(()->new IOException("Missing hidden states"));
            long[] prefix={0};StringBuilder result=new StringBuilder();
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
                check(stop);if(next==1){String out=result.toString().replace('▁',' ').trim();if(out.isEmpty())throw new IOException("Empty proposal");return out;}
                if(next<3||next>=pieces.length||pieces[next].startsWith("<"))throw new IOException("Unsupported generated token");
                result.append(pieces[next]);prefix=Arrays.copyOf(prefix,prefix.length+1);prefix[prefix.length-1]=next;
            }
        }
        throw new IOException("Generation did not reach EOS");
    }
    @Override public synchronized void close() throws OrtException {if(!closed){closed=true;try{decoder.close();}finally{encoder.close();}}}
}
