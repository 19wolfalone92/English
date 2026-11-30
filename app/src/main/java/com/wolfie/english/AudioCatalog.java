package com.wolfie.english;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
/** Registry for immutable audio directories. A pointer refers to exactly one digest per module. */
public final class AudioCatalog {
    private final File root;
    private static final Object LOCK=new Object();
    public AudioCatalog(File root)throws IOException{if(!root.isDirectory()&&!root.mkdirs())throw new IOException("Audio root unavailable");this.root=root.getCanonicalFile();}
    public static boolean module(String x){return x!=null&&x.matches("wolfie-neural-[a-z0-9-]{1,60}");}
    public static boolean hash(String x){return x!=null&&x.matches("[0-9a-f]{64}");}
    private File child(String name)throws IOException{File f=new File(root,name);if(!f.getCanonicalFile().equals(f.getAbsoluteFile()))throw new IOException("Nonlocal entry");return f;}
    private File pointer(String m)throws IOException{if(!module(m))throw new IOException("Invalid module");return child(m+".active");}
    public File directory(String m,String d)throws IOException{if(!module(m)||!hash(d))throw new IOException("Invalid identity");return child(m+"-"+d);}
    public static String sha(File f,long limit)throws Exception{if(!f.isFile()||f.length()>limit||f.length()<1)throw new IOException("Invalid file length");MessageDigest d=MessageDigest.getInstance("SHA-256");long n=0;try(InputStream in=new FileInputStream(f)){byte[] b=new byte[32768];int k;while((k=in.read(b))!=-1){n+=k;if(n>limit)throw new IOException("Read limit");d.update(b,0,k);}}StringBuilder s=new StringBuilder();for(byte b:d.digest())s.append(String.format(Locale.ROOT,"%02x",b&255));return s.toString();}
    public String active(String m)throws IOException{synchronized(LOCK){File f=pointer(m);if(!f.isFile())return null;if(f.length()!=64)throw new IOException("Corrupt active pointer");byte[] b=new byte[64];try(DataInputStream in=new DataInputStream(new FileInputStream(f))){in.readFully(b);}String d=new String(b,StandardCharsets.US_ASCII);if(!hash(d))throw new IOException("Corrupt active identity");return d;}}
    /** Caller must verify manifest and tracks before activation. Pointer replacement is atomic on Android/Linux. */
    public void activate(String m,String d)throws Exception{synchronized(LOCK){File dir=directory(m,d),manifest=new File(dir,"manifest.json");if(!dir.isDirectory()||!sha(manifest,1024*1024).equals(d))throw new IOException("Invalid manifest identity");File dest=pointer(m),tmp=File.createTempFile("active-",".part",root);try{try(FileOutputStream out=new FileOutputStream(tmp)){out.write(d.getBytes(StandardCharsets.US_ASCII));out.getFD().sync();}if(!tmp.renameTo(dest))throw new IOException("Pointer publish failed");}finally{tmp.delete();}}}
    public void deactivate(String m)throws IOException{synchronized(LOCK){File p=pointer(m);if(p.exists()&&!p.delete())throw new IOException("Cannot deactivate");}}
    public List<String[]> versions()throws IOException{synchronized(LOCK){List<String[]> out=new ArrayList<>();File[] files=root.listFiles();if(files==null)throw new IOException("Cannot list store");for(File f:files){String n=f.getName();int split=n.length()-65;if(split<1||!f.isDirectory())continue;String m=n.substring(0,split),d=n.substring(split+1);if(n.charAt(split)!='-'||!module(m)||!hash(d))continue;child(n);String a;try{a=active(m);}catch(IOException e){a=null;}out.add(new String[]{m,d,d.equals(a)?"active":"inactive"});}out.sort(Comparator.comparing(x->x[0]+x[1]));return out;}}
}
