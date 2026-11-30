package com.wolfie.english;

import android.os.SystemClock;
import android.util.Log;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.json.JSONObject;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.File;
import static org.junit.Assert.*;

/** Actual JNI calls; no fallback, no substituted answers, no claim of educational correctness. */
@RunWith(AndroidJUnit4.class)
public class LocalModelRuntimeEvidenceTest {
    @Test public void actualOutputAndCancellation() throws Exception {
        assertTrue("Real native library must load", LocalModel.available());
        String digest=InstrumentationRegistry.getArguments().getString("modelSha256");
        assertNotNull(digest);
        assertTrue(digest.matches("[0-9a-f]{64}"));
        File model=new File(InstrumentationRegistry.getInstrumentation().getTargetContext().getFilesDir(),"local-models/"+digest+".gguf");
        LocalModel.verify(model,digest);
        LocalModel engine=new LocalModel();
        boolean english=false,russian=false;
        String[] prompts={"Answer in English: explain the difference between a and an.","Ответь по-русски: объясни разницу между a и an."};
        for(int i=0;i<prompts.length;i++){
            StringBuilder output=new StringBuilder();
            long start=SystemClock.elapsedRealtime();
            int tokens=engine.generate(model,digest,prompts[i],96,output::append);
            long elapsed=SystemClock.elapsedRealtime()-start;
            JSONObject evidence=new JSONObject();
            evidence.put("prompt",prompts[i]);
            evidence.put("rawOutput",output.toString());
            evidence.put("tokens",tokens);
            evidence.put("elapsedMs",elapsed);
            evidence.put("modelSha256",digest);
            Log.i("WolfieNativeEvidence",evidence.toString());
            assertTrue("Actual tokens produced",tokens>0);
            assertFalse("Nonempty streamed output",output.toString().trim().isEmpty());
            if(i==0)english=output.toString().matches("(?s).*[A-Za-z].*");
            else russian=output.toString().matches("(?s).*[А-Яа-яЁё].*");
        }
        long start=SystemClock.elapsedRealtime();
        int tokens=engine.generate(model,digest,"Write a long English story about a library.",128,s->engine.cancel());
        Log.i("WolfieNativeEvidence",new JSONObject().put("cancelTokens",tokens).put("elapsedMs",SystemClock.elapsedRealtime()-start).toString());
        assertTrue("Cancellation stops an actual generation",tokens>0&&tokens<128);
        assertTrue("English output",english);
        assertTrue("Russian output",russian);
    }
}
