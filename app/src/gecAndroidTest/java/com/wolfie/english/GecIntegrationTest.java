package com.wolfie.english;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.*;
import org.junit.runner.RunWith;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CancellationException;
import static org.junit.Assert.*;
@RunWith(AndroidJUnit4.class)
public class GecIntegrationTest {
 @Test public void actualBundledModelsAndExactTokenizer() throws Exception {
  android.content.Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();
  assertTrue(GecModelStore.bundled(c));
  File dir=GecModelStore.ensure(c,()->false);
  try(GecEngine e=new GecEngine(dir)){
   byte[] raw;try(InputStream in=InstrumentationRegistry.getInstrumentation().getContext().getAssets().open("gec-parity.json")){ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] b=new byte[4096];int n;while((n=in.read(b))!=-1)out.write(b,0,n);raw=out.toByteArray();}
   JSONArray rows=new JSONArray(new String(raw,StandardCharsets.UTF_8));
   for(int i=0;i<rows.length();i++){JSONObject row=rows.getJSONObject(i);JSONArray a=row.getJSONArray("ids");long[] expected=new long[a.length()];for(int j=0;j<a.length();j++)expected[j]=a.getLong(j);assertArrayEquals(row.getString("text"),expected,e.tokenize(row.getString("text")));}
   String a=e.propose("We has three small dogs.",()->false);assertEquals("We have three small dogs.",a);
   assertEquals("I bought two books yesterday.",e.propose("I bought two books yesterday.",()->false));
   try{e.propose("We has three small dogs.",()->true);fail("cancel ignored");}catch(CancellationException ok){}
   assertEquals(a,e.propose("We has three small dogs.",()->false));
   try{e.tokenize("bad\u0000input");fail("invalid control accepted");}catch(IllegalArgumentException ok){}
   android.util.Log.i("WolfieGecIntegration","exact tokenizer parity cases="+rows.length()+"; model output="+a);
  }
 }
}
