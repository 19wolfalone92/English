package com.wolfie.english;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
/** Test APK only, separate owner process. No production manifest or APK contains this provider. */
public final class LeaseProbeProvider extends ContentProvider {
 private static final Binder OWNER=new Binder();
 @Override public boolean onCreate(){return true;}
 @Override public Bundle call(String method,String arg,Bundle extras){
  try{
   int target=getContext().getPackageManager().getApplicationInfo("com.wolfie.english",0).uid;
   if(Binder.getCallingUid()!=target)throw new SecurityException("Test target only");
  }catch(android.content.pm.PackageManager.NameNotFoundException e){throw new SecurityException(e);}
  Bundle result=new Bundle();
  if("owner".equals(method)){result.putBinder("owner",OWNER);result.putInt("pid",android.os.Process.myPid());return result;}
  if("terminate".equals(method)){
   new Handler(Looper.getMainLooper()).postDelayed(()->android.os.Process.killProcess(android.os.Process.myPid()),100);
   return result;
  }
  throw new IllegalArgumentException("Unknown test operation");
 }
 @Override public Cursor query(Uri u,String[] p,String s,String[] a,String o){throw new UnsupportedOperationException();}
 @Override public String getType(Uri u){return null;}
 @Override public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
 @Override public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
 @Override public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
}
