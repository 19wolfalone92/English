package com.wolfie.english;
import android.content.Context;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;
import java.util.function.BooleanSupplier;

/** Model pack manifest is pinned in the APK, never trusted from the imported ZIP. */
final class SpeechModelStore {
 private static final long TOTAL_LIMIT=300L*1024*1024;
 
 private static Map<String,VerifiedModelPack.Entry> manifest(Context c)throws Exception{
  String raw;try(InputStream in=c.getAssets().open("speech-model-manifest.json")){raw=new String(ProgressCodec.readBounded(in,1024*1024),StandardCharsets.UTF_8);}
  JSONObject o=new JSONObject(raw);if(o.getInt("version")!=1)throw new IOException("Manifest version");
  JSONArray a=o.getJSONArray("files");if(a.length()<8||a.length()>4096)throw new IOException("Manifest count");
  Map<String,VerifiedModelPack.Entry> m=new TreeMap<>();long total=0;
  for(int i=0;i<a.length();i++){JSONObject r=a.getJSONObject(i);String n=r.getString("path"),sha=r.getString("sha256");long size=r.getLong("bytes");
   if(!n.matches("(whisper|en_US-ljspeech-medium|en_GB-alba-medium)/[A-Za-z0-9._/!+@ -]+")||Arrays.asList(n.split("/",-1)).contains("..")||Arrays.asList(n.split("/",-1)).contains(".")||Arrays.asList(n.split("/",-1)).contains("")||!sha.matches("[a-f0-9]{64}")||size<0||(total+=size)>TOTAL_LIMIT||m.put(n,new VerifiedModelPack.Entry(size,sha))!=null)throw new IOException("Manifest entry");
  }return m;
 }
 private static VerifiedModelPack pack(Context c){return new VerifiedModelPack(c.getFilesDir(),"speech-models-v1");}
 static File root(Context c){return pack(c).root();}
 static boolean ready(Context c){return pack(c).ready();}
 static void install(Context c,InputStream input,BooleanSupplier stop)throws Exception{pack(c).install(input,manifest(c),stop);}
 static void verify(Context c)throws Exception{pack(c).verify(manifest(c),()->false);}
 static VerifiedModelPack.Lease openVerified(Context c,BooleanSupplier stop)throws Exception{return openVerified(c,stop,null);}
 static VerifiedModelPack.Lease openVerified(Context c,BooleanSupplier stop,int[] phase)throws Exception{
  VerifiedModelPack model=pack(c);
  if(phase!=null)phase[0]=1;
  return model.openVerified(manifest(c),stop,phase);
 }
}
