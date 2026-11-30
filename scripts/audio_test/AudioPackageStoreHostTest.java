import com.wolfie.english.AudioPackageStore;
import java.io.*;import java.nio.file.*;import java.util.*;import java.util.zip.*;
public class AudioPackageStoreHostTest {
 static int passed=0;
 static void ok(boolean b,String m){if(!b)throw new AssertionError(m);passed++;System.out.println("PASS "+m);}
 interface Attempt{void run()throws Exception;}
 static void reject(Attempt a,String m)throws Exception{boolean failed=false;try{a.run();}catch(IOException e){failed=true;}ok(failed,m);}
 public static void main(String[] args)throws Exception{
   File archive=new File(args[0]);List<String> rows=Files.readAllLines(Paths.get(args[1]));List<AudioPackageStore.Track> tracks=new ArrayList<>();for(String r:rows.subList(1,rows.size())){String[] a=r.split("\t");tracks.add(new AudioPackageStore.Track(a[0],a[1],Long.parseLong(a[2])));}
   byte[] original;try(ZipFile z=new ZipFile(archive)){original=z.getInputStream(z.getEntry("manifest.json")).readAllBytes();}
   AudioPackageStore.ManifestParser parser=b->{if(!Arrays.equals(b,original))throw new IOException("fixture manifest mismatch");return new AudioPackageStore.Manifest(1,rows.get(0),tracks);};
   File root=Files.createTempDirectory("wolfie-host-audio-").toFile();AudioPackageStore store=new AudioPackageStore(root);
   AudioPackageStore.Installed first=store.install(archive,parser);ok(!first.reused&&first.directory.list().length==tracks.size()+1,"real 30-track module installed and all hashes checked");
   ok(store.install(archive,parser).reused,"repeat install verifies and reuses version");
   AudioPackageStore again=new AudioPackageStore(root);ok(again.install(archive,parser).reused,"reopen store verifies persisted files");
   for(int i=2;i<args.length;i++){File bad=new File(args[i]);reject(()->store.install(bad,parser),"reject "+bad.getName());ok(first.directory.isDirectory(),"previous version retained");}
   File stage=new File(root,".stage-00000000-0000-0000-0000-000000000000");stage.mkdir();Files.write(new File(stage,"partial.mp3").toPath(),new byte[]{1,2});ok(store.recoverStaging()==1&&!stage.exists(),"cleanup interrupted stage");
   File target=new File(first.directory,tracks.get(0).file);try(RandomAccessFile r=new RandomAccessFile(target,"rw")){r.seek(0);r.write(r.read()^1);}reject(()->store.install(archive,parser),"corrupt existing version fails closed");
   reject(()->store.remove("../escape",first.digest),"invalid remove identifier rejected");store.remove(first.module,first.digest);ok(!first.directory.exists(),"explicit version removed");ok(!store.install(archive,parser).reused,"reinstall after removal");
   System.out.println("TOTAL "+passed+" PASS; host JDK only; manifest fixture parser, not Android platform adapter");
 }
}
