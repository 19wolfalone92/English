package com.wolfie.english;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.*;
import org.junit.runner.RunWith;
import java.io.File;
import java.util.concurrent.CancellationException;
import android.util.Log;
import android.os.SystemClock;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class GecEngineEvidenceTest {
 @Test public void actualAndroidInference() throws Exception {
  File models=new File(InstrumentationRegistry.getInstrumentation().getTargetContext().getFilesDir(),"gec-models");
  try(GecEngine engine=new GecEngine(models)){
   String[] text={"The students was ready for class.","I bought two books yesterday.","We has three small dogs.","  My friend walks to school.  ","I doesn't work on Sundays."};
   long[][] ids={{37,481,47,1065,21,853,5,1},{27,2944,192,1335,4981,5,1},{101,65,386,422,3887,5,1},{499,1565,10681,12,496,5,3,1},{27,744,31,17,161,30,1771,7,5,1}};
   String[] expected={"The students were ready for the class.","I bought two books yesterday.","We have three small dogs.","My friend walks to school.","I don't work on Sundays."};
   for(int i=0;i<text.length;i++){assertArrayEquals(ids[i],engine.tokenize(text[i]));long start=SystemClock.elapsedRealtime();String actual=engine.propose(text[i],()->false);Log.i("WolfieGecEvidence","DEV "+i+" | "+actual+" | ms="+(SystemClock.elapsedRealtime()-start));assertEquals(expected[i],actual);}
   try{engine.propose(text[0],()->true);fail("Cancellation ignored");}catch(CancellationException ok){}
   assertEquals(expected[2],engine.propose(text[2],()->false));
   try{engine.tokenize("Привет");fail("Unqualified Unicode accepted");}catch(IllegalArgumentException ok){}
  }
 }
}
