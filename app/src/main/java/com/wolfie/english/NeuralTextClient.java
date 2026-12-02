package com.wolfie.english;

import android.content.ContentProviderClient;
import android.content.Context;
import android.os.Bundle;
import android.os.RemoteException;

/** Never hold a stable provider dependency across heavy native work. No implicit retry. */
final class NeuralTextClient {
    private NeuralTextClient(){}
    static Bundle call(Context context,String method,String id,Bundle args){
        try(ContentProviderClient client=context.getContentResolver().acquireUnstableContentProviderClient(NeuralTextProvider.uri(context))){
            if(client==null)return null;
            return client.call(method,id,args);
        }catch(RemoteException dead){
            android.util.Log.w("WolfieTextProcess","Text worker unavailable; request not replayed");
            return null;
        }
    }
}
