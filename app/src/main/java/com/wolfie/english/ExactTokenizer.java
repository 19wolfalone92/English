package com.wolfie.english;
import java.io.*;
import java.nio.charset.StandardCharsets;
final class ExactTokenizer {
 private static final boolean AVAILABLE;
 static { boolean ok=false;try{System.loadLibrary("wolfie_tokenizer");ok=true;}catch(LinkageError e){}AVAILABLE=ok;}
 static boolean available(){return AVAILABLE;}
 private final byte[] path;
 ExactTokenizer(File file) throws IOException{if(!AVAILABLE)throw new IOException("Exact tokenizer unavailable");path=file.getAbsolutePath().getBytes(StandardCharsets.UTF_8);}
 long[] encode(String text)throws IOException{return encodeNative(path,text.getBytes(StandardCharsets.UTF_8));}
 String decode(long[] ids)throws IOException{return new String(decodeNative(path,ids),StandardCharsets.UTF_8);}
 private static native long[] encodeNative(byte[] path,byte[] input)throws IOException;
 private static native byte[] decodeNative(byte[] path,long[] ids)throws IOException;
}
