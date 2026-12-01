package com.wolfie.english;
import org.junit.*;
import org.junit.rules.TemporaryFolder;
import java.io.*;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.zip.*;
import static org.junit.Assert.*;
public class VerifiedModelPackTest {
 @Rule public TemporaryFolder temp=new TemporaryFolder();
 private static final byte[] A={1,2,3,4},B={5,6,7};
 private static String sha(byte[] b)throws Exception{StringBuilder s=new StringBuilder();for(byte x:MessageDigest.getInstance("SHA-256").digest(b))s.append(String.format("%02x",x&255));return s.toString();}
 private static Map<String,VerifiedModelPack.Entry> expected()throws Exception{
  Map<String,VerifiedModelPack.Entry> m=new TreeMap<>();m.put("whisper/a",new VerifiedModelPack.Entry(A.length,sha(A)));m.put("piper/b",new VerifiedModelPack.Entry(B.length,sha(B)));return m;
 }
 private static InputStream zip(String[] names,byte[][] payload)throws Exception{
  ByteArrayOutputStream bytes=new ByteArrayOutputStream();try(ZipOutputStream z=new ZipOutputStream(bytes)){for(int i=0;i<names.length;i++){z.putNextEntry(new ZipEntry(names[i]));z.write(payload[i]);z.closeEntry();}}
  return new ByteArrayInputStream(bytes.toByteArray());
 }
 private static InputStream good()throws Exception{return zip(new String[]{"whisper/a","piper/b"},new byte[][]{A,B});}
 private VerifiedModelPack pack(){return new VerifiedModelPack(temp.getRoot(),"speech-models-v1");}
 private static void reject(Throwing f)throws Exception{try{f.run();fail("Accepted invalid operation");}catch(IOException expected){}}
 interface Throwing{void run()throws Exception;}
 @Test public void initialInstallAndIdempotence()throws Exception{VerifiedModelPack p=pack();p.install(good(),expected(),()->false);assertTrue(p.ready());p.verify(expected(),()->false);p.install(new ByteArrayInputStream(new byte[0]),expected(),()->false);assertArrayEquals(A,Files.readAllBytes(new File(p.root(),"whisper/a").toPath()));}
 @Test public void repairCorruptActiveDirectoryOnlyAfterValidReplacement()throws Exception{
  VerifiedModelPack p=pack();p.install(good(),expected(),()->false);File a=new File(p.root(),"whisper/a");Files.write(a.toPath(),new byte[]{9});
  reject(()->p.verify(expected(),()->false));assertFalse(p.ready());
  reject(()->p.install(zip(new String[]{"whisper/a","piper/b"},new byte[][]{A,A}),expected(),()->false));
  assertArrayEquals(new byte[]{9},Files.readAllBytes(a.toPath()));assertFalse(p.ready());
  p.install(good(),expected(),()->false);p.verify(expected(),()->false);assertArrayEquals(A,Files.readAllBytes(a.toPath()));assertFalse(new File(temp.getRoot(),"speech-models-v1.repair-old").exists());
 }
 @Test public void rejectsWrongPathMissingMemberAndOversize()throws Exception{
  VerifiedModelPack p=pack();
  reject(()->p.install(zip(new String[]{"../outside"},new byte[][]{A}),expected(),()->false));assertFalse(new File(temp.getRoot(),"outside").exists());
  reject(()->p.install(zip(new String[]{"whisper/a"},new byte[][]{A}),expected(),()->false));assertFalse(p.ready());
  reject(()->p.install(zip(new String[]{"whisper/a","piper/b"},new byte[][]{A,new byte[100]}),expected(),()->false));assertFalse(p.ready());
 }
 @Test public void cancellationAndRestartCleanStaging()throws Exception{
  VerifiedModelPack p=pack();AtomicBoolean stop=new AtomicBoolean(true);reject(()->p.install(good(),expected(),stop::get));assertFalse(p.ready());
  File stale=new File(temp.getRoot(),"speech-models-v1.stage-interrupted");assertTrue(stale.mkdir());Files.write(new File(stale,"partial").toPath(),A);
  stop.set(false);p.install(good(),expected(),stop::get);assertFalse(stale.exists());p.verify(expected(),()->false);
 }
 @Test public void verifiedBackupRecoveredAfterInterruptedRename()throws Exception{
  VerifiedModelPack p=pack();p.install(good(),expected(),()->false);File backup=new File(temp.getRoot(),"speech-models-v1.repair-old");assertTrue(p.root().renameTo(backup));assertFalse(p.ready());p.install(new ByteArrayInputStream(new byte[0]),expected(),()->false);p.verify(expected(),()->false);assertFalse(backup.exists());
 }
 @Test public void leasePreventsConcurrentMutation()throws Exception{
  VerifiedModelPack p=pack();p.install(good(),expected(),()->false);
  try(VerifiedModelPack.Lease ignored=p.openVerified(expected(),()->false)){reject(()->p.install(good(),expected(),()->false));reject(()->p.verify(expected(),()->false));}
  p.verify(expected(),()->false);
 }

 // A separate JVM is necessary: FileLock.isValid() and the JVM overlap
 // table alone cannot detect release of a POSIX kernel record lock.
 public static final class LeaseProbe {
  public static void main(String[] args)throws Exception{
   VerifiedModelPack p=new VerifiedModelPack(new File(args[0]),"speech-models-v1");
   try(VerifiedModelPack.Lease ignored=p.acquire()){System.exit(3);}
   catch(IOException busy){if(!"Pack busy".equals(busy.getMessage()))throw busy;System.exit(0);}
  }
 }
 private int externalLease()throws Exception{
  String cp=new File(LeaseProbe.class.getProtectionDomain().getCodeSource().getLocation().toURI()).getPath()
   +File.pathSeparator+new File(VerifiedModelPack.class.getProtectionDomain().getCodeSource().getLocation().toURI()).getPath();
  File javaBin=new File(new File(System.getProperty("java.home"),"bin"),"java");
  Process child=new ProcessBuilder(javaBin.getPath(),"-cp",cp,LeaseProbe.class.getName(),temp.getRoot().getCanonicalPath()).redirectErrorStream(true).start();
  if(!child.waitFor(15,java.util.concurrent.TimeUnit.SECONDS)){child.destroyForcibly();throw new IOException("External lease probe timed out");}
  String output=new String(child.getInputStream().readAllBytes(),java.nio.charset.StandardCharsets.UTF_8);
  int code=child.exitValue();assertTrue("External lease probe failed: "+output,code==0||code==3);return code;
 }
 @Test public void rejectedLocalContenderCannotReleaseKernelLease()throws Exception{
  VerifiedModelPack p=pack();p.install(good(),expected(),()->false);
  VerifiedModelPack alias=new VerifiedModelPack(new File(temp.getRoot(),"."),"speech-models-v1");
  try(VerifiedModelPack.Lease ignored=p.openVerified(expected(),()->false)){
   assertEquals("External owner must be excluded before contention",0,externalLease());
   reject(()->alias.install(good(),expected(),()->false));
   reject(()->p.verify(expected(),()->false));
   assertEquals("Local rejection must not release process-associated kernel lock",0,externalLease());
  }
  assertEquals("External owner must be admitted after release",3,externalLease());
  p.verify(expected(),()->false);
 }

 @Test public void repairThroughAncestorAliasAndCleanInterruptedStage()throws Exception{
  File actual=temp.newFolder("actual-storage"), alias=new File(temp.getRoot(),"storage-alias");
  Files.createSymbolicLink(alias.toPath(),actual.toPath());
  VerifiedModelPack p=new VerifiedModelPack(alias,"speech-models-v1");
  p.install(good(),expected(),()->false);
  File a=new File(p.root(),"whisper/a");Files.write(a.toPath(),new byte[]{9});
  reject(()->p.verify(expected(),()->false));
  File stage=new File(alias,"speech-models-v1.stage-abandoned");assertTrue(stage.mkdir());
  Files.write(new File(stage,"partial").toPath(),A);
  p.install(good(),expected(),()->false);p.verify(expected(),()->false);
  assertArrayEquals(A,Files.readAllBytes(a.toPath()));
  assertFalse(stage.exists());
  assertFalse(new File(alias,"speech-models-v1.repair-old").exists());
 }
 @Test public void cleanupNeverTraversesEntrySymlinkAndRemovesDanglingLink()throws Exception{
  File outside=temp.newFolder("outside"), sentinel=new File(outside,"sentinel");
  Files.write(sentinel.toPath(),B);
  VerifiedModelPack p=pack();
  File stage=new File(temp.getRoot(),"speech-models-v1.stage-abandoned");assertTrue(stage.mkdir());
  Files.createSymbolicLink(new File(stage,"escape").toPath(),outside.toPath());
  Files.createSymbolicLink(new File(stage,"dangling").toPath(),new File(outside,"missing").toPath());
  p.install(good(),expected(),()->false);p.verify(expected(),()->false);
  assertFalse(stage.exists());assertArrayEquals(B,Files.readAllBytes(sentinel.toPath()));
 }

 @Test public void verificationDoesNotCacheSameSizeSameTimestampCorruption()throws Exception{
  VerifiedModelPack p=pack();p.install(good(),expected(),()->false);
  p.verify(expected(),()->false);
  File f=new File(p.root(),"whisper/a");long old=f.lastModified();byte[] before=Files.readAllBytes(f.toPath());byte[] bad=before.clone();bad[0]^=1;
  Files.write(f.toPath(),bad);assertTrue(f.setLastModified(old));
  reject(()->p.verify(expected(),()->false));assertFalse(p.ready());
  p.install(good(),expected(),()->false);p.verify(expected(),()->false);assertArrayEquals(before,Files.readAllBytes(f.toPath()));
 }
}
