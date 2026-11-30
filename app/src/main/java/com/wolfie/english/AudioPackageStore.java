package com.wolfie.english;

import java.io.*;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;
import java.util.zip.*;

/** Private-directory immutable audio package storage. No progress mutations or network access.
 * Call on a worker thread. The caller must exclusively own root and must not expose it to other apps.
 * A manifest digest is a content identity, not a publisher signature. */
public final class AudioPackageStore {
    private static final long MAX_ARCHIVE = 128L*1024*1024, MAX_EXPANDED = 256L*1024*1024;
    private static final int MAX_MANIFEST = 1024*1024, MAX_TRACK = 16*1024*1024, MAX_TRACKS = 300;
    public static final class Track {
        public final String file, sha256; public final long bytes;
        public Track(String file,String sha256,long bytes){this.file=file;this.sha256=sha256;this.bytes=bytes;}
    }
    public static final class Manifest {
        public final int schema; public final String module; public final List<Track> tracks;
        public Manifest(int schema,String module,List<Track> tracks){this.schema=schema;this.module=module;this.tracks=Collections.unmodifiableList(new ArrayList<>(tracks));}
    }
    public interface ManifestParser { Manifest parse(byte[] manifest) throws Exception; }
    public static final class Installed {
        public final String module, digest; public final File directory; public final boolean reused;
        Installed(String module,String digest,File directory,boolean reused){this.module=module;this.digest=digest;this.directory=directory;this.reused=reused;}
    }
    private final File root;
    public AudioPackageStore(File privateRoot) throws IOException {
        if(!privateRoot.isDirectory()&&!privateRoot.mkdirs())throw new IOException("Cannot create audio store");
        root=privateRoot.getCanonicalFile();
    }
    private static IOException invalid(String m){return new IOException("AUDIO_PACKAGE_INVALID: "+m);}
    private static MessageDigest digest(){try{return MessageDigest.getInstance("SHA-256");}catch(NoSuchAlgorithmException e){throw new AssertionError(e);}}
    private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte x:b){s.append(Character.forDigit((x>>>4)&15,16));s.append(Character.forDigit(x&15,16));}return s.toString();}
    private static String sha(byte[] b){return hex(digest().digest(b));}
    private static boolean name(String n){return n!=null&&n.matches("[a-z0-9][a-z0-9_-]{0,100}\\.mp3");}
    private static boolean hash(String h){return h!=null&&h.matches("[0-9a-f]{64}");}
    private static void interrupted() throws InterruptedIOException {if(Thread.currentThread().isInterrupted())throw new InterruptedIOException("Audio import cancelled");}
    private static byte[] readBounded(InputStream in,int max) throws IOException {try(InputStream src=in;ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] b=new byte[8192];int n;while((n=src.read(b))!=-1){interrupted();if(n>max-out.size())throw invalid("manifest too large");out.write(b,0,n);}return out.toByteArray();}}
    private static void writeFile(File path,byte[] content) throws IOException {try(FileOutputStream out=new FileOutputStream(path)){out.write(content);out.getFD().sync();}}
    private static String stream(InputStream input,File out,long expected) throws IOException {
        MessageDigest d=digest();long count=0;
        try(InputStream in=input;FileOutputStream dst=out==null?null:new FileOutputStream(out)){
            byte[] buf=new byte[32768];int n;while((n=in.read(buf))!=-1){interrupted();if(n>expected-count)throw invalid("track exceeds manifest length");count+=n;d.update(buf,0,n);if(dst!=null)dst.write(buf,0,n);}if(count!=expected)throw invalid("track length mismatch");if(dst!=null)dst.getFD().sync();
        }return hex(d.digest());
    }
    private File child(File dir,String name)throws IOException {File f=new File(dir,name);if(!f.getCanonicalFile().equals(f.getAbsoluteFile())||!f.getCanonicalFile().getParentFile().equals(dir.getCanonicalFile()))throw invalid("nonlocal path");return f;}
    private static void deleteFlat(File dir)throws IOException {File[] children=dir.listFiles();if(children==null)throw invalid("cannot read directory");for(File f:children){if(!f.getCanonicalFile().equals(f.getAbsoluteFile())||f.isDirectory())throw invalid("unexpected nonregular entry");if(!f.delete())throw new IOException("cannot delete staged file");}if(!dir.delete())throw new IOException("cannot delete staged directory");}
    private boolean validExisting(File dir,byte[] manifest,Map<String,Track> tracks)throws IOException {
        if(!dir.isDirectory())return false;File[] entries=dir.listFiles();if(entries==null||entries.length!=tracks.size()+1)return false;
        File m=child(dir,"manifest.json");if(!m.isFile()||m.length()!=manifest.length||!Arrays.equals(readBounded(new FileInputStream(m),MAX_MANIFEST),manifest))return false;
        for(Track t:tracks.values()){File f=child(dir,t.file);if(!f.isFile()||f.length()!=t.bytes||!stream(new FileInputStream(f),null,t.bytes).equals(t.sha256))return false;}return true;
    }
    /** Stage a bounded copy from Storage Access Framework; caller owns source stream. */
    public synchronized File copyArchive(InputStream in)throws IOException {
        File temp=File.createTempFile("incoming-",".zip",root);boolean ok=false;long count=0;
        try(FileOutputStream dst=new FileOutputStream(temp)){byte[] b=new byte[32768];int n;while((n=in.read(b))!=-1){interrupted();if(n>MAX_ARCHIVE-count)throw invalid("archive too large");count+=n;dst.write(b,0,n);}dst.getFD().sync();ok=true;return temp;}finally{if(!ok)temp.delete();}
    }
    public synchronized Installed install(File archive,ManifestParser parser)throws Exception {
        interrupted();if(!archive.isFile()||archive.length()<=0||archive.length()>MAX_ARCHIVE)throw invalid("archive size");
        try(ZipFile zip=new ZipFile(archive)){
            Map<String,ZipEntry> entries=new HashMap<>();Enumeration<? extends ZipEntry> it=zip.entries();
            while(it.hasMoreElements()){ZipEntry e=it.nextElement();String n=e.getName();if(e.isDirectory()||(!n.equals("manifest.json")&&!name(n))||entries.put(n,e)!=null||entries.size()>MAX_TRACKS+1)throw invalid("unsafe, duplicate or excessive entry");}
            ZipEntry m=entries.remove("manifest.json");if(m==null||m.getSize()<0||m.getSize()>MAX_MANIFEST)throw invalid("missing or oversized manifest");
            byte[] raw=readBounded(zip.getInputStream(m),MAX_MANIFEST);if(raw.length!=m.getSize())throw invalid("manifest length mismatch");
            Manifest manifest=parser.parse(raw);if(manifest==null||manifest.schema!=1||manifest.module==null||!manifest.module.matches("wolfie-neural-[a-z0-9-]{1,60}")||manifest.tracks.isEmpty()||manifest.tracks.size()>MAX_TRACKS)throw invalid("unsupported manifest");
            Map<String,Track> tracks=new LinkedHashMap<>();long total=raw.length;
            for(Track t:manifest.tracks){if(t==null||!name(t.file)||!hash(t.sha256)||t.bytes<=0||t.bytes>MAX_TRACK||tracks.put(t.file,t)!=null)throw invalid("invalid track metadata");if(!entries.containsKey(t.file)||entries.get(t.file).getSize()!=t.bytes)throw invalid("ZIP/manifest mismatch");total+=t.bytes;if(total>MAX_EXPANDED)throw invalid("expanded limit");}
            if(!entries.keySet().equals(tracks.keySet()))throw invalid("unexpected ZIP entries");String id=sha(raw);File dest=child(root,manifest.module+"-"+id);
            if(dest.exists()){if(!validExisting(dest,raw,tracks))throw invalid("existing package failed integrity; no overwrite");for(Track t:tracks.values())if(!stream(zip.getInputStream(entries.get(t.file)),null,t.bytes).equals(t.sha256))throw invalid("incoming SHA-256 mismatch: "+t.file);return new Installed(manifest.module,id,dest,true);}
            if(root.getUsableSpace()<total+8*1024*1024)throw invalid("insufficient space");File stage=child(root,".stage-"+UUID.randomUUID());if(!stage.mkdir())throw new IOException("cannot create stage");boolean committed=false;
            try{writeFile(child(stage,"manifest.json"),raw);for(Track t:tracks.values()){interrupted();String actual=stream(zip.getInputStream(entries.get(t.file)),child(stage,t.file),t.bytes);if(!actual.equals(t.sha256))throw invalid("SHA-256 mismatch: "+t.file);}interrupted();if(dest.exists()||!stage.renameTo(dest))throw new IOException("cannot atomically publish audio directory");committed=true;return new Installed(manifest.module,id,dest,false);}finally{if(!committed&&stage.exists())deleteFlat(stage);}
        }
    }
    /** Only incomplete internal stages; never deletes published versions or learner data. */
    public synchronized int recoverStaging() throws IOException {
        int count=0;File[] files=root.listFiles();if(files==null)throw new IOException("cannot list store");for(File f:files){if(f.getName().matches("\\.stage-[0-9a-f-]{36}")&&f.isDirectory()){deleteFlat(child(root,f.getName()));count++;}}return count;
    }
    /** Remove an explicitly selected version; do not delete other versions automatically. */
    public synchronized void remove(String module,String digest)throws IOException {
        if(module==null||!module.matches("wolfie-neural-[a-z0-9-]{1,60}")||!hash(digest))throw invalid("invalid identity");File f=child(root,module+"-"+digest);if(f.exists())deleteFlat(f);
    }
}
