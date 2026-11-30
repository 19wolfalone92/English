package com.wolfie.english;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import java.util.ArrayList;

/** Explicit on-device service only. No fallback to a network recognizer, no raw audio retained by Wolfie. */
final class OfflineSpeech {
    interface Events { void send(String type,String value); }
    private final Activity activity; private final Events events;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private SpeechRecognizer recognizer; private int epoch; private boolean closed;
    private static final int REQUEST_MIC=1052;
    OfflineSpeech(Activity activity,Events events){this.activity=activity;this.events=events;}
    void start(String language){onMain(()->startOnUi(language));}
    private void onMain(Runnable action){if(Looper.myLooper()==Looper.getMainLooper())action.run();else ui.post(action);}
    private void startOnUi(String language){
        if(closed||activity.isDestroyed()||activity.isFinishing()||!activity.hasWindowFocus())return;
        if(!"en-US".equals(language)&&!"en-GB".equals(language)){events.send("speech-status","Выбери en-US или en-GB.");return;}
        try{if(Build.VERSION.SDK_INT<31||!SpeechRecognizer.isOnDeviceRecognitionAvailable(activity)){events.send("speech-status","Локальное распознавание недоступно на устройстве. Введи текст вручную.");return;}}catch(RuntimeException e){events.send("speech-status","Локальный сервис недоступен. Введи текст вручную.");return;}
        if(activity.checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){
            activity.requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},REQUEST_MIC);
            events.send("speech-status","Разреши микрофон, затем нажми кнопку ещё раз. Запись не начата.");return;
        }
        stopOnUi(false);final int session=++epoch;
        try{
            recognizer=SpeechRecognizer.createOnDeviceSpeechRecognizer(activity);
            recognizer.setRecognitionListener(new RecognitionListener(){
                private boolean valid(){return !closed&&epoch==session&&recognizer!=null;}
                public void onReadyForSpeech(Bundle p){if(valid())events.send("speech-status","Говори по-английски.");}
                public void onBeginningOfSpeech(){}
                public void onRmsChanged(float rms){}
                public void onBufferReceived(byte[] bytes){} // intentionally not retained
                public void onEndOfSpeech(){if(valid())events.send("speech-status","Распознавание текста…");}
                public void onError(int error){if(valid()){stopOnUi(false);events.send("speech-status","Локальное распознавание не завершено (код "+error+"). Повтори или введи текст вручную.");}}
                public void onResults(Bundle b){if(!valid())return;ArrayList<String> values=b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);String value=values==null||values.isEmpty()?"":values.get(0);stopOnUi(false);if(value==null||value.trim().isEmpty()){events.send("speech-status","Нет результата.");return;}events.send("speech-final",value.length()>500?value.substring(0,500):value);events.send("speech-status","Распознанный текст. Проверь точность перед грамматическим анализом.");}
                public void onPartialResults(Bundle b){} // no speculative corrections on partial words
                public void onEvent(int type,Bundle b){}
            });
            Intent request=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE,language).putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true).putExtra(RecognizerIntent.EXTRA_MAX_RESULTS,3);
            recognizer.startListening(request);
            events.send("speech-status","Микрофон активирован для локального распознавания.");
            ui.postDelayed(()->{if(!closed&&epoch==session&&recognizer!=null){stopOnUi(false);events.send("speech-status","Лимит 30 секунд. Начни новый ответ.");}},30000);
        }catch(RuntimeException e){stopOnUi(false);events.send("speech-status","Локальный сервис не запустился. Сетевой режим не используется.");}
    }
    void stop(){onMain(()->{if(!closed)stopOnUi(true);});}
    private void stopOnUi(boolean notify){++epoch;SpeechRecognizer old=recognizer;recognizer=null;if(old!=null){try{old.cancel();}catch(RuntimeException ignored){}try{old.destroy();}catch(RuntimeException ignored){}}if(notify)events.send("speech-status","Микрофон остановлен.");}
    void close(){onMain(()->{closed=true;stopOnUi(false);ui.removeCallbacksAndMessages(null);});}
}
