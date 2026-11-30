package com.wolfie.english;
import java.io.*;
/** Bounded single HTTP byte range. No paths or networking. */
public final class AudioRange {
    public final long start,end,total;public final boolean partial;
    private AudioRange(long s,long e,long t,boolean p){start=s;end=e;total=t;partial=p;}
    public long length(){return end-start+1;}
    public static AudioRange parse(String header,long size)throws IOException{
        if(size<=0)throw new IOException("Empty track");if(header==null||header.isEmpty())return new AudioRange(0,size-1,size,false);
        if(!header.matches("bytes=[0-9]*-[0-9]*"))throw new IOException("Invalid range");String[] parts=header.substring(6).split("-",-1);
        try{long start,end;if(parts[0].isEmpty()){long suffix=Long.parseLong(parts[1]);if(suffix<=0)throw new IOException("Invalid suffix");start=Math.max(0,size-suffix);end=size-1;}else{start=Long.parseLong(parts[0]);end=parts[1].isEmpty()?size-1:Math.min(size-1,Long.parseLong(parts[1]));}if(start>=size||end<start)throw new IOException("Unsatisfiable range");return new AudioRange(start,end,size,true);}catch(NumberFormatException e){throw new IOException("Invalid range",e);}
    }
    public InputStream open(File path)throws IOException{
        final RandomAccessFile f=new RandomAccessFile(path,"r");try{f.seek(start);}catch(IOException e){f.close();throw e;}
        return new InputStream(){long remaining=length();public int read()throws IOException{if(remaining==0)return -1;int v=f.read();if(v<0)throw new EOFException();remaining--;return v;}public int read(byte[] b,int off,int len)throws IOException{if(len==0)return 0;if(remaining==0)return -1;int n=f.read(b,off,(int)Math.min(len,remaining));if(n<0)throw new EOFException();remaining-=n;return n;}public void close()throws IOException{f.close();}};
    }
}
