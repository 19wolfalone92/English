package com.wolfie.english;

import org.json.JSONArray;
import org.json.JSONObject;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** Android platform JSON adapter. Kept separate so the storage core can be host tested. */
public final class AndroidAudioManifest implements AudioPackageStore.ManifestParser {
    @Override public AudioPackageStore.Manifest parse(byte[] bytes) throws Exception {
        JSONObject obj=new JSONObject(new String(bytes,StandardCharsets.UTF_8));
        int schema=obj.getInt("schema");String module=obj.getString("module");
        JSONArray a=obj.getJSONArray("tracks");if(a.length()<1||a.length()>300)throw new IllegalArgumentException("Track count");
        List<AudioPackageStore.Track> tracks=new ArrayList<>();
        for(int i=0;i<a.length();i++){JSONObject t=a.getJSONObject(i);String file=t.getString("file");if(!t.getString("id").matches("mission-v2-[0-9]{3}")||!t.getString("text_sha256").matches("[0-9a-f]{64}")||!file.equals(t.getString("id")+".mp3"))throw new IllegalArgumentException("Track identity mismatch");if(!"synthetic".equals(t.getString("source"))||!t.getString("engine").startsWith("kokoro"))throw new IllegalArgumentException("Unexpected source");tracks.add(new AudioPackageStore.Track(file,t.getString("sha256"),t.getLong("bytes")));}
        return new AudioPackageStore.Manifest(schema,module,tracks);
    }
}
