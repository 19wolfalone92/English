package com.wolfie.english;
/** Numeric local timing only. Never log text, audio, user progress, file paths or credentials. */
final class PerfTrace {
 private PerfTrace(){}
 static long now(){return android.os.SystemClock.elapsedRealtimeNanos();}
 static void end(String stage,long start){android.util.Log.i("WolfiePerf","stage="+stage+" ns="+Math.max(0,now()-start));}
 static void count(String stage,int value){android.util.Log.i("WolfiePerf","stage="+stage+" count="+value);}
}
