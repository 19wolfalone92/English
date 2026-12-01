package com.wolfie.english;
import android.content.Context;
import java.io.*;
import java.util.UUID;
import java.util.function.BooleanSupplier;
/** No external storage, no network. All three original inputs verified before publication. */
final class GecModelStore {
 private GecModelStore(){}
 static boolean packaged(Context c){try{for(String n:GecEngine.NAMES)try(InputStream ignored=c.getAssets().open("gec/"+n)){}return true;}catch(IOException|LinkageError e){return false;}}
 static boolean bundled(Context c){return packaged(c)&&ExactTokenizer.available();}
 static synchronized File ensure(Context c,BooleanSupplier cancelled)throws Exception{
  File dest=new File(c.getFilesDir(),"gec-models");
  if(dest.isDirectory()){boolean ok=true;try{for(int i=0;i<GecEngine.NAMES.length;i++)GecEngine.verify(new File(dest,GecEngine.NAMES[i]),GecEngine.SHA[i]);}catch(Exception e){ok=false;}if(ok)return dest;throw new IOException("Installed GEC model corrupt; repair required");}
  File stage=new File(c.getFilesDir(),"gec-stage-"+UUID.randomUUID());if(!stage.mkdir())throw new IOException("GEC staging unavailable");
  try{
   for(int i=0;i<GecEngine.NAMES.length;i++){
    String n=GecEngine.NAMES[i];File f=new File(stage,n);
    try(InputStream in=c.getAssets().open("gec/"+n);FileOutputStream out=new FileOutputStream(f)){byte[] b=new byte[65536];int k;long size=0;while((k=in.read(b))!=-1){if(cancelled.getAsBoolean())throw new InterruptedIOException("GEC cancelled");size+=k;if(size>32L*1024*1024)throw new IOException("GEC model size limit");out.write(b,0,k);}out.getFD().sync();}
    GecEngine.verify(f,GecEngine.SHA[i]);
   }
   if(cancelled.getAsBoolean()||!stage.renameTo(dest))throw new IOException("GEC publish cancelled or failed");return dest;
  }finally{if(stage.exists()){File[] fs=stage.listFiles();if(fs!=null)for(File f:fs)f.delete();stage.delete();}}
 }
}
