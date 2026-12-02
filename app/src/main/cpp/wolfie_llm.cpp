#include <jni.h>
#include <llama.h>
#include "utf8_stream.h"
#include <mutex>
#include <memory>
#include <vector>
#include <stdexcept>
#include <string>
#include <algorithm>
#include <thread>
#ifdef __ANDROID__
#include <android/log.h>
#define W_STAGE(s) __android_log_print(ANDROID_LOG_INFO,"WolfieNativeStage","%s",s)
#else
#define W_STAGE(s) ((void)0)
#endif

namespace {
std::once_flag backend;
std::mutex nativeMutex;
struct State {JNIEnv* env; jobject owner; jmethodID cancelled;};
bool abort_decode(void* p){auto& s=*static_cast<State*>(p);return s.env->ExceptionCheck()||s.env->CallBooleanMethod(s.owner,s.cancelled);}
std::string bytes(JNIEnv* e,jbyteArray a){if(!a)throw std::runtime_error("missing input");auto n=e->GetArrayLength(a);if(n<1||n>8192)throw std::runtime_error("input limit");std::string s(n,'\0');e->GetByteArrayRegion(a,0,n,reinterpret_cast<jbyte*>(&s[0]));if(e->ExceptionCheck()||s.find('\0')!=std::string::npos)throw std::runtime_error("invalid input");return s;}
// UTF-8 → UTF-16 via Java String(byte[], UTF_8); NewStringUTF uses modified UTF-8 and is unsuitable.
void emit(JNIEnv* e,jobject sink,jmethodID onText,const std::string& s){if(s.empty())return;auto a=e->NewByteArray(s.size());if(!a)throw std::runtime_error("allocation");e->SetByteArrayRegion(a,0,s.size(),reinterpret_cast<const jbyte*>(s.data()));auto cls=e->FindClass("java/lang/String");auto ctor=e->GetMethodID(cls,"<init>","([BLjava/lang/String;)V");auto charset=e->NewStringUTF("UTF-8");auto str=e->NewObject(cls,ctor,a,charset);if(!e->ExceptionCheck())e->CallVoidMethod(sink,onText,str);e->DeleteLocalRef(a);e->DeleteLocalRef(charset);e->DeleteLocalRef(str);e->DeleteLocalRef(cls);if(e->ExceptionCheck())throw std::runtime_error("callback failed");}
}
extern "C" JNIEXPORT jint JNICALL Java_com_wolfie_english_LocalModel_generateNative(JNIEnv* e,jobject self,jbyteArray modelPath,jbyteArray prompt,jint maxTokens,jobject sink){
 try{
  std::unique_lock<std::mutex> lock(nativeMutex,std::try_to_lock);if(!lock.owns_lock())throw std::runtime_error("Native engine busy");
  if(maxTokens<1||maxTokens>256)throw std::runtime_error("token limit");
  auto file=bytes(e,modelPath),user=bytes(e,prompt);W_STAGE("backend-init");std::call_once(backend,[]{llama_backend_init();});W_STAGE("backend-ready");
  auto cls=e->GetObjectClass(self);State state{e,self,e->GetMethodID(cls,"isCancelled","()Z")};e->DeleteLocalRef(cls);auto sc=e->GetObjectClass(sink);auto cb=e->GetMethodID(sc,"onText","(Ljava/lang/String;)V");e->DeleteLocalRef(sc);if(!state.cancelled||!cb||e->ExceptionCheck())throw std::runtime_error("callback lookup");
  W_STAGE("load-model");auto mp=llama_model_default_params();mp.n_gpu_layers=0;mp.use_mmap=true;
  std::unique_ptr<llama_model,decltype(&llama_model_free)> model(llama_model_load_from_file(file.c_str(),mp),llama_model_free);if(!model)throw std::runtime_error("model load failed");W_STAGE("model-loaded");if(abort_decode(&state))return 0;
  W_STAGE("context-init");auto cp=llama_context_default_params();cp.n_ctx=1024;cp.n_batch=64;cp.n_ubatch=32;const auto threads=std::max(1u,std::min(4u,std::thread::hardware_concurrency()));cp.n_threads=threads;cp.n_threads_batch=threads; // CPU only; cancellation checked between calls (JNIEnv not thread-safe).
  std::unique_ptr<llama_context,decltype(&llama_free)> ctx(llama_init_from_model(model.get(),cp),llama_free);if(!ctx)throw std::runtime_error("context allocation failed");W_STAGE("context-ready");
  W_STAGE("tokenize");auto vocab=llama_model_get_vocab(model.get());const char* tmpl=llama_model_chat_template(model.get(),nullptr);if(!tmpl)throw std::runtime_error("model chat template missing");
  llama_chat_message msgs[]={{"system","You are an English tutor. Give concise explanations in Russian or English as requested. Do not claim to grade exams."},{"user",user.c_str()}};
  std::vector<char> formatted(16384);int n=llama_chat_apply_template(tmpl,msgs,2,true,formatted.data(),formatted.size());if(n<=0||n>static_cast<int>(formatted.size()))throw std::runtime_error("chat template unsupported or too large");
  std::vector<llama_token> tokens(768);n=llama_tokenize(vocab,formatted.data(),n,tokens.data(),tokens.size(),true,true);if(n<=0||n+maxTokens>1024)throw std::runtime_error("context limit");tokens.resize(n);
#ifdef __ANDROID__
  __android_log_print(ANDROID_LOG_INFO,"WolfieNativeStage","prompt-tokens=%d ctx=%u batch=%u ubatch=%u threads=%u",n,(unsigned)cp.n_ctx,(unsigned)cp.n_batch,(unsigned)cp.n_ubatch,threads);
#endif
  W_STAGE("prefill-batch64-ubatch32");W_STAGE("prefill");for(int i=0;i<n;i+=64){if(abort_decode(&state))return 0;if(llama_decode(ctx.get(),llama_batch_get_one(tokens.data()+i,std::min(64,n-i)))!=0)throw std::runtime_error("prompt decode failed");}
  W_STAGE("prefill-ready");std::unique_ptr<llama_sampler,decltype(&llama_sampler_free)> sampler(llama_sampler_init_greedy(),llama_sampler_free);if(!sampler)throw std::runtime_error("sampler failed");Utf8Stream stream;int count=0;
  while(count<maxTokens&&!abort_decode(&state)){
   if(count==0)W_STAGE("sample-first");auto tok=llama_sampler_sample(sampler.get(),ctx.get(),-1);if(llama_vocab_is_eog(vocab,tok))break;
   char buffer[4096];int len=llama_token_to_piece(vocab,tok,buffer,sizeof(buffer),0,false);if(len<0||len>static_cast<int>(sizeof(buffer)))throw std::runtime_error("token piece limit");
   emit(e,sink,cb,stream.push(std::string(buffer,len)));++count;if(count==1)W_STAGE("first-token");if(count<maxTokens&&!abort_decode(&state)&&llama_decode(ctx.get(),llama_batch_get_one(&tok,1))!=0)throw std::runtime_error("token decode failed");
  }
  if(!stream.complete()&&!abort_decode(&state))throw std::runtime_error("incomplete terminal UTF-8");W_STAGE("generation-return");return count;
 }catch(const std::exception& ex){if(!e->ExceptionCheck()){auto c=e->FindClass("java/io/IOException");if(c)e->ThrowNew(c,ex.what());}return -1;}
}
