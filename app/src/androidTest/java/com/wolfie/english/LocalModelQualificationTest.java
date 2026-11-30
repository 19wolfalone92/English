package com.wolfie.english;

import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.File;
import static org.junit.Assert.*;

/** Real model only. Missing native library, model or digest is a failure, never a skipped PASS. */
@RunWith(AndroidJUnit4.class)
public class LocalModelQualificationTest {
    @Test public void actualBilingualGeneration() throws Exception {
        assertTrue("JNI library must be loaded", LocalModel.available());
        String digest=InstrumentationRegistry.getArguments().getString("modelSha256");
        assertNotNull("Pass trusted model SHA-256",digest);
        assertTrue(digest.matches("[0-9a-f]{64}"));
        File model=new File(InstrumentationRegistry.getInstrumentation().getTargetContext().getFilesDir(),"local-models/"+digest+".gguf");
        LocalModel.verify(model,digest);
        LocalModel engine=new LocalModel();
        for(String prompt:new String[]{"Answer in English: explain the difference between a and an.","Ответь по-русски: объясни разницу между a и an."}){
            StringBuilder output=new StringBuilder();
            int tokens=engine.generate(model,digest,prompt,96,output::append);
            assertTrue("Actual token count",tokens>0);
            assertTrue("Nonempty streamed output",output.toString().trim().length()>0);
            if(prompt.startsWith("Ответь"))assertTrue("Cyrillic output",output.toString().matches("(?s).*[А-Яа-яЁё].*"));
            else assertTrue("Latin output",output.toString().matches("(?s).*[A-Za-z].*"));
        }
        // A separate real session is cancelled from its first callback.
        int tokens=engine.generate(model,digest,"Write a long English story about a library.",128,s->engine.cancel());
        assertTrue("Cancellation stops generation after streaming starts",tokens>0&&tokens<128);
    }
}
