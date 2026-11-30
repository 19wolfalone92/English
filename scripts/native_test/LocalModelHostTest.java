import com.wolfie.english.LocalModel;
import java.io.*;import java.nio.file.*;import java.security.*;
public class LocalModelHostTest{
 static String sha(byte[] b)throws Exception{return java.util.HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));}
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args)throws Exception{File root=Files.createTempDirectory("model-host").toFile();byte[] b=new byte[128];System.arraycopy("GGUF".getBytes(),0,b,0,4);String hash=sha(b);File f=LocalModel.importModel(new ByteArrayInputStream(b),root,hash);check(f.length()==128);LocalModel.verify(f,hash);check(LocalModel.importModel(new ByteArrayInputStream(b),root,hash).equals(f));int n=0;for(String h:new String[]{"bad","0".repeat(64)})try{LocalModel.importModel(new ByteArrayInputStream(b),root,h);throw new AssertionError();}catch(IOException e){n++;}check(n==2);byte[] wrong=b.clone();wrong[0]=0;try{LocalModel.importModel(new ByteArrayInputStream(wrong),root,sha(wrong));throw new AssertionError();}catch(IOException e){n++;}check(root.list().length==1);check(!LocalModel.available());System.out.println("PASS model import identity, duplicate, 3 rejected inputs, no partial files, missing native fallback; synthetic bytes, not real GGUF inference");}
}
