package com.wolfie.english;
import android.os.SystemClock;
import android.util.Log;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.File;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class LocalModelStageTest {
 @Test public void actualFirstTokens() throws Exception {
  assertTrue(LocalModel.available());
  String digest=InstrumentationRegistry.getArguments().getString("modelSha256");
  File f=new File(InstrumentationRegistry.getInstrumentation().getTargetContext().getFilesDir(),"local-models/"+digest+".gguf");
  Log.i("WolfieSmoke","verify-start");LocalModel.verify(f,digest);Log.i("WolfieSmoke","verify-end");
  LocalModel model=new LocalModel();StringBuilder out=new StringBuilder();long start=SystemClock.elapsedRealtime();
  int n=model.generate(f,digest,"Reply in English with a short greeting.",8,s->{if(out.length()==0)Log.i("WolfieSmoke","firstTextMs="+(SystemClock.elapsedRealtime()-start));out.append(s);});
  Log.i("WolfieSmoke","tokens="+n+" elapsedMs="+(SystemClock.elapsedRealtime()-start)+" actual="+out);
  assertTrue(n>0);assertFalse(out.toString().trim().isEmpty());
 }
}
