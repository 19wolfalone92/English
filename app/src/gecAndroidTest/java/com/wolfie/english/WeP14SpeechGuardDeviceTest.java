package com.wolfie.english;

import android.content.Context;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.File;
import java.io.FileInputStream;
import static org.junit.Assert.*;

/** Targeted Android runtime regression. Text vectors are not ASR measurements.
 * The pinned speech pack is installed for the subsequent real-PCM voice test. */
@RunWith(AndroidJUnit4.class)
public class WeP14SpeechGuardDeviceTest {
    @Test public void actualAndroidGuardAndPinnedPack() throws Exception {
        String[] rejected = {"[Noise] [Silence]", "(music)\t[NO_SPEECH]",
            "[Noise]\n( silence ) [blank_audio]", "[noise]_[silence]",
            "[NOISE] (MUSIC)\r\n[blank audio]"};
        for (String value : rejected) {
            try { SpeechInputGuard.requireTranscript(value); fail("Non-speech sequence admitted"); }
            catch (SpeechInputGuard.NoSpeechException expected) { }
        }
        StringBuilder sequence = new StringBuilder();
        for (int i=0; i<10000; i++) sequence.append("[Noise] ");
        try { SpeechInputGuard.requireTranscript(sequence.toString()); fail("Long marker sequence admitted"); }
        catch (SpeechInputGuard.NoSpeechException expected) { }
        String[] retained = {"[Noise] I can hear you.", "The word [Silence] is a title.",
            "[Noise] [unexpected]", "[Noise] (music) hello", "[Noise] [Silence", "(noise]",
            "Hello, как дела?", "[noise] [silence] [applause]"};
        for (String value : retained) assertEquals(value, SpeechInputGuard.requireTranscript(value));
        Context c = InstrumentationRegistry.getInstrumentation().getTargetContext();
        try (FileInputStream in = new FileInputStream(new File(c.getFilesDir(), "cp84-speech-pack.zip"))) {
            SpeechModelStore.install(c, in, () -> false);
        }
        SpeechModelStore.verify(c);
        assertTrue(SpeechModelStore.ready(c));
        android.util.Log.i("WolfieWeP14", "14 text vectors verified on Android; pinned pack installed; not microphone or ASR qualification");
    }
}
