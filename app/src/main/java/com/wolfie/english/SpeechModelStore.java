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
 private static final class Entry{final long size;final String sha;Entry(long s,String h){size=s;sha=h;}}
 private static Map<String,Entry> manifest(Context c)throws Exception{
  String raw;try(InputStream in=c.getAssets().open("speech-model-manifest.json")){raw=new String(ProgressCodec.readBounded(in,1024*1024),StandardCharsets.UTF_8);}
  JSONObject o=new JSONObject(raw);if(o.getInt("version")!=1)throw new IOException("Manifest version");
  JSONArray a=o.getJSONArray("files");if(a.length()<8||a.length()>4096)throw new IOException("Manifest count");
  Map<String,Entry> m=new TreeMap<>();long total=0;
  for(int i=0;i<a.length();i++){JSONObject r=a.getJSONObject(i);String n=r.getString("path"),sha=r.getString("sha256");long size=r.getLong("bytes");
   if(!n.matches("(whisper|en_US-ljspeech-medium|en_GB-alba-medium)/[A-Za-z0-9._/!+@ -]+")||Arrays.asList(n.split("/",-1)).contains("..")||Arrays.asList(n.split("/",-1)).contains(".")||Arrays.asList(n.split("/",-1)).contains("")||!sha.matches("[a-f0-9]{64}")||size<0||(total+=size)>TOTAL_LIMIT||m.put(n,new Entry(size,sha))!=null)throw new IOException("Manifest entry");
  }return m;
 }
 static File root(Context c){return new File(c.getFilesDir(),"speech-models-v1");}
 static boolean ready(Context c){return new File(root(c),".verified").isFile();}
 private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format(Locale.ROOT,"%02x",x&255));return s.toString();}
 private static String sha(File f,long size)throws Exception{MessageDigest d=MessageDigest.getInstance("SHA-256");try(InputStream in=new FileInputStream(f)){byte[] b=new byte[65536];long n=0;int k;while((k=in.read(b))!=-1){n+=k;if(n>size)throw new IOException("Size");d.update(b,0,k);}if(n!=size)throw new IOException("Size");}return hex(d.digest());}
 private static void remove(File f){if(f.isDirectory()){File[] a=f.listFiles();if(a!=null)for(File x:a)remove(x);}f.delete();}
 static synchronized void install(Context c,InputStream input,BooleanSupplier stop)throws Exception{
  Map<String,Entry> expected=manifest(c);File dst=root(c);if(dst.exists()){verify(c);return;}
  File stage=new File(c.getFilesDir(),"speech-stage-"+UUID.randomUUID());if(!stage.mkdir())throw new IOException("Cannot stage");
  try(ZipInputStream zip=new ZipInputStream(new BufferedInputStream(input))){
   Set<String> seen=new HashSet<>();ZipEntry z;byte[] b=new byte[65536];
   while((z=zip.getNextEntry())!=null){String n=z.getName();Entry r=expected.get(n);
    if(z.isDirectory()||r==null||!seen.add(n))throw new IOException("Unexpected ZIP entry");
    File f=new File(stage,n);if(!f.getCanonicalPath().startsWith(stage.getCanonicalPath()+File.separator)||(!f.getParentFile().isDirectory()&&!f.getParentFile().mkdirs()))throw new IOException("Path");
    MessageDigest md=MessageDigest.getInstance("SHA-256");long count=0;
    try(FileOutputStream out=new FileOutputStream(f)){int k;while((k=zip.read(b))!=-1){if(stop.getAsBoolean())throw new InterruptedIOException("Cancelled");count+=k;if(count>r.size)throw new IOException("Size");md.update(b,0,k);out.write(b,0,k);}out.getFD().sync();}
    if(count!=r.size||!hex(md.digest()).equals(r.sha))throw new IOException("Model integrity");zip.closeEntry();
   }
   if(!seen.equals(expected.keySet())||stop.getAsBoolean())throw new IOException("Incomplete pack");
   try(FileOutputStream out=new FileOutputStream(new File(stage,".verified"))){out.write(1);out.getFD().sync();}
   if(!stage.renameTo(dst))throw new IOException("Publication failed");
  }finally{if(stage.exists())remove(stage);}
 }
 static void verify(Context c)throws Exception{
  if(!ready(c))throw new IOException("Model pack absent");
  for(Map.Entry<String,Entry> x:manifest(c).entrySet()){File f=new File(root(c),x.getKey());Entry r=x.getValue();
   if(!f.isFile()||f.length()!=r.size||!sha(f,r.size).equals(r.sha))throw new IOException("Installed speech model integrity");
  }
 }
}
