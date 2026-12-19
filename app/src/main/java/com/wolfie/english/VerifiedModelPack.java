package com.wolfie.english;

import java.io.*;
import java.nio.channels.FileLock;
import java.nio.channels.OverlappingFileLockException;
import java.security.MessageDigest;
import java.util.*;
import java.util.function.BooleanSupplier;
import java.util.zip.*;

/** Package-private transactional storage. All readers hold a process-independent
 * lease until native inference has released the files. Never trust a ZIP manifest. */
final class VerifiedModelPack {
 static final long RESERVE=32L*1024*1024;
 static final class Entry {
  final long size; final String sha;
  Entry(long size,String sha){this.size=size;this.sha=sha;}
 }
 // POSIX process-associated record locks can be lost when ANY descriptor
 // for the inode is closed in the owning process. Reject local contention
 // before opening a second descriptor, including across pack instances.
 private static final Set<String> LOCAL_LEASES=new HashSet<>();
 private static void reserveLocal(String key)throws IOException{
  synchronized(LOCAL_LEASES){if(!LOCAL_LEASES.add(key))throw new IOException("Pack busy");}
 }
 private static void releaseLocal(String key){synchronized(LOCAL_LEASES){LOCAL_LEASES.remove(key);}}
 static final class Lease implements AutoCloseable {
  private final RandomAccessFile file; private final FileLock lock; private final String key;
  private boolean closed;
  Lease(RandomAccessFile file,FileLock lock,String key){this.file=file;this.lock=lock;this.key=key;}
  public synchronized void close()throws IOException{
   if(closed)return;
   try{lock.release();}finally{
    // Do not admit a second local reader until the descriptor is closed.
    // On a close failure retain the local reservation (fail closed).
    file.close();closed=true;releaseLocal(key);
   }
  }
 }
 private final File home,root,backup,lockFile; private final String prefix;
 VerifiedModelPack(File home,String name){
  if(!name.matches("[a-z0-9-]{1,60}"))throw new IllegalArgumentException("Invalid pack name");
  this.home=home;root=new File(home,name);backup=new File(home,name+".repair-old");
  lockFile=new File(home,name+".lock");prefix=name+".stage-";
 }
 File root(){return root;}
 boolean ready(){return new File(root,".verified").isFile();}
 Lease acquire()throws IOException{
  if(!home.isDirectory())throw new IOException("Pack storage unavailable");
  File canonicalLock=lockFile.getCanonicalFile();
  String key=canonicalLock.getPath();
  reserveLocal(key);
  RandomAccessFile f=null;
  try{
   f=new RandomAccessFile(canonicalLock,"rw");
   FileLock lock=f.getChannel().tryLock();
   if(lock==null)throw new IOException("Pack busy");
   return new Lease(f,lock,key);
  }catch(IOException|RuntimeException|Error e){
   // A local reservation must not leak on ordinary cross-process contention.
   // If close itself fails, retain the reservation rather than allow overlap.
   if(f!=null){try{f.close();}catch(IOException close){e.addSuppressed(close);throw e;}}
   releaseLocal(key);
   if(e instanceof OverlappingFileLockException)throw new IOException("Pack busy",e);
   throw e;
  }
 }
 static void checkCancelled(BooleanSupplier stop)throws InterruptedIOException{
  if(Thread.currentThread().isInterrupted()||stop.getAsBoolean())throw new InterruptedIOException("Cancelled");
 }
 static boolean safeName(String name){
  return name!=null&&name.matches("[A-Za-z0-9._/!+@ -]+")&&!name.startsWith("/")&&
   !Arrays.asList(name.split("/",-1)).contains("..")&&!Arrays.asList(name.split("/",-1)).contains(".")&&
   !Arrays.asList(name.split("/",-1)).contains("")&&!name.equals(".verified");
 }
 private static File member(File dir,String name)throws IOException{
  if(!safeName(name))throw new IOException("Unsafe model path");
  File f=new File(dir,name);
  if(!f.getCanonicalPath().startsWith(dir.getCanonicalPath()+File.separator))throw new IOException("Model path escape");
  return f;
 }
 private static String hex(byte[] b){char[] out=new char[b.length*2];String digits="0123456789abcdef";for(int i=0;i<b.length;i++){int v=b[i]&255;out[2*i]=digits.charAt(v>>>4);out[2*i+1]=digits.charAt(v&15);}return new String(out);}
 private static String sha(File f,long size,BooleanSupplier stop,MessageDigest d,byte[] b)throws Exception{
  d.reset();try(InputStream in=new FileInputStream(f)){
   long n=0;int k;while((k=in.read(b))!=-1){checkCancelled(stop);n+=k;if(n>size)throw new IOException("Model size");d.update(b,0,k);}if(n!=size)throw new IOException("Model size");
  }return hex(d.digest());
 }
 private static void remove(File f)throws IOException{
  // Resolve the parent separately: Android may expose the private files
  // directory through /data/user/0 -> /data/data. An ancestor alias is
  // not a symlink at this entry. Never recurse into an entry-level link.
  File parent=f.getParentFile();
  File expected=parent==null?f.getAbsoluteFile():new File(parent.getCanonicalFile(),f.getName());
  if(f.isDirectory()&&f.getCanonicalFile().equals(expected)){
   File[] a=f.listFiles();if(a==null)throw new IOException("Cannot list "+f.getName());
   for(File x:a)remove(x);
  }
  // delete() acts on the directory entry, including dangling symlinks.
  if(!f.delete()&&f.exists())throw new IOException("Cannot remove "+f.getName());
 }
 private void cleanStages()throws IOException{
  File[] files=home.listFiles();if(files==null)throw new IOException("Cannot list pack storage");
  for(File f:files)if(f.getName().startsWith(prefix))remove(f);
 }
 private static long total(Map<String,Entry> expected)throws IOException{
  long total=0;if(expected.isEmpty()||expected.size()>4096)throw new IOException("Pack inventory");
  for(Map.Entry<String,Entry> x:expected.entrySet()){
   Entry r=x.getValue();
   if(!safeName(x.getKey())||r==null||r.size<0||r.size>300L*1024*1024-total||!r.sha.matches("[a-f0-9]{64}"))throw new IOException("Pack manifest entry");
   total+=r.size;
  }return total;
 }
 private static void verifyAt(File dir,Map<String,Entry> expected,BooleanSupplier stop,boolean marker)throws Exception{
  checkCancelled(stop);
  if(!dir.isDirectory()||(marker&&!new File(dir,".verified").isFile()))throw new IOException("Model pack absent");
  // A single digest and 64 KiB buffer per verification, never cache a successful hash.
  MessageDigest d=MessageDigest.getInstance("SHA-256");byte[] b=new byte[65536];
  for(Map.Entry<String,Entry> x:expected.entrySet()){
   checkCancelled(stop);File f=member(dir,x.getKey());Entry r=x.getValue();
   if(!f.isFile()||f.length()!=r.size||!sha(f,r.size,stop,d,b).equals(r.sha))throw new IOException("Installed speech model integrity");
  }
 }
 void verify(Map<String,Entry> expected,BooleanSupplier stop)throws Exception{
  try(Lease ignored=acquire()){verifyLocked(expected,stop);}
 }
 Lease openVerified(Map<String,Entry> expected,BooleanSupplier stop)throws Exception{return openVerified(expected,stop,null);}
 Lease openVerified(Map<String,Entry> expected,BooleanSupplier stop,int[] phase)throws Exception{
  if(phase!=null)phase[0]=2;
  Lease lease=acquire();boolean ok=false;
  try{if(phase!=null)phase[0]=3;verifyLocked(expected,stop);if(phase!=null)phase[0]=0;ok=true;return lease;}finally{if(!ok)lease.close();}
 }
 private void verifyLocked(Map<String,Entry> expected,BooleanSupplier stop)throws Exception{
  total(expected);
  try{verifyAt(root,expected,stop,true);}
  catch(InterruptedIOException cancelled){throw cancelled;}
  catch(IOException corrupt){new File(root,".verified").delete();throw corrupt;}
 }
 void install(InputStream input,Map<String,Entry> expected,BooleanSupplier stop)throws Exception{
  long size=total(expected);
  try(Lease ignored=acquire()){
   checkCancelled(stop);cleanStages();
   if(root.exists()){
    try{verifyAt(root,expected,stop,true);if(backup.exists())remove(backup);return;}
    catch(InterruptedIOException cancelled){throw cancelled;}
    catch(IOException corrupt){new File(root,".verified").delete();}
   }
   // A previous interrupted publish can have left only the old directory.
   // Restore it only if it matches the currently trusted manifest exactly.
   if(!root.exists()&&backup.exists()){
    boolean valid=false;try{verifyAt(backup,expected,stop,true);valid=true;}
    catch(InterruptedIOException cancelled){throw cancelled;}catch(IOException corrupt){}
    if(valid){if(!backup.renameTo(root))throw new IOException("Recovery publish failed");return;}
   }
   if(home.getUsableSpace()<size+RESERVE)throw new IOException("Insufficient model storage");
   File stage=new File(home,prefix+UUID.randomUUID());if(!stage.mkdir())throw new IOException("Cannot stage");
   try{
    try(ZipInputStream zip=new ZipInputStream(new BufferedInputStream(input))){
     Set<String> seen=new HashSet<>();ZipEntry z;byte[] b=new byte[65536];
     while((z=zip.getNextEntry())!=null){
      checkCancelled(stop);String n=z.getName();Entry r=expected.get(n);
      if(z.isDirectory()||r==null||!seen.add(n))throw new IOException("Unexpected ZIP entry");
      File f=member(stage,n);if(!f.getParentFile().isDirectory()&&!f.getParentFile().mkdirs())throw new IOException("Model directory");
      MessageDigest md=MessageDigest.getInstance("SHA-256");long count=0;
      try(FileOutputStream out=new FileOutputStream(f)){
       int k;while((k=zip.read(b))!=-1){checkCancelled(stop);count+=k;if(count>r.size||home.getUsableSpace()<RESERVE+k)throw new IOException("Model size or free space");md.update(b,0,k);out.write(b,0,k);}out.getFD().sync();
      }
      if(count!=r.size||!hex(md.digest()).equals(r.sha))throw new IOException("Model integrity");zip.closeEntry();
     }
     if(!seen.equals(expected.keySet()))throw new IOException("Incomplete pack");
    }
    verifyAt(stage,expected,stop,false);checkCancelled(stop);
    try(FileOutputStream out=new FileOutputStream(new File(stage,".verified"))){out.write(1);out.getFD().sync();}
    // Never rename the old directory until all replacement bytes are verified.
    if(root.exists()){
     if(backup.exists())remove(backup);
     if(!root.renameTo(backup))throw new IOException("Quarantine failed");
    }
    if(!stage.renameTo(root)){
     if(!root.exists()&&backup.exists())backup.renameTo(root);
     throw new IOException("Publication failed");
    }
    verifyAt(root,expected,()->false,true);
    if(backup.exists())remove(backup);
   }finally{if(stage.exists())remove(stage);}
  }
 }
}
