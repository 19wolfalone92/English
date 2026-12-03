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
#include <chrono>
#include "kv_snapshot.h"
#ifdef __ANDROID__
#include <android/log.h>
#define W_STAGE(s) __android_log_print(ANDROID_LOG_INFO,"WolfieNativeStage","%s",s)
#else
#define W_STAGE(s) ((void)0)
#endif

namespace {
using Clock=std::chrono::steady_clock;
void timing(const char* stage,Clock::time_point start){
#ifdef __ANDROID__
 auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
 __android_log_print(ANDROID_LOG_INFO,"WolfiePerf","stage=%s ns=%lld",stage,(long long)ns);
#else
 (void)stage;(void)start;
#endif
}
std::once_flag backend;
std::mutex nativeMutex;
std::mutex cacheMutex;
uint64_t cacheEpoch=1;
std::unique_ptr<wolfie::KvSnapshot> savedCache;
// Experimental single-slot manager. The slot is moved into the serialized operation.
// Eviction invalidates its epoch, never frees the in-flight model or context.
struct ModelSlot {
 std::string file,digest,scope; int mode=0;
 std::unique_ptr<llama_model,decltype(&llama_model_free)> model{nullptr,llama_model_free};
 std::unique_ptr<llama_context,decltype(&llama_free)> context{nullptr,llama_free};
};
std::mutex modelMutex;
uint64_t modelEpoch=1;
std::unique_ptr<ModelSlot> idleModel;
void evictModel(){
 std::unique_ptr<ModelSlot> old;
 {std::lock_guard<std::mutex> l(modelMutex);++modelEpoch;old=std::move(idleModel);}
}
// Invalidation never waits for the inference mutex or a native decode. Ownership of
// an in-flight snapshot is local to the generation; no stale request can republish it.


struct State {JNIEnv* env; jobject owner; jmethodID cancelled;};
bool abort_decode(void* p){auto& s=*static_cast<State*>(p);return s.env->ExceptionCheck()||s.env->CallBooleanMethod(s.owner,s.cancelled);}
std::string bytes(JNIEnv* e,jbyteArray a){if(!a)throw std::runtime_error("missing input");auto n=e->GetArrayLength(a);if(n<1||n>8192)throw std::runtime_error("input limit");std::string s(n,'\0');e->GetByteArrayRegion(a,0,n,reinterpret_cast<jbyte*>(&s[0]));if(e->ExceptionCheck()||s.find('\0')!=std::string::npos)throw std::runtime_error("invalid input");return s;}
// UTF-8 → UTF-16 via Java String(byte[], UTF_8); NewStringUTF uses modified UTF-8 and is unsuitable.
void emit(JNIEnv* e,jobject sink,jmethodID onText,const std::string& s){if(s.empty())return;auto a=e->NewByteArray(s.size());if(!a)throw std::runtime_error("allocation");e->SetByteArrayRegion(a,0,s.size(),reinterpret_cast<const jbyte*>(s.data()));auto cls=e->FindClass("java/lang/String");auto ctor=e->GetMethodID(cls,"<init>","([BLjava/lang/String;)V");auto charset=e->NewStringUTF("UTF-8");auto str=e->NewObject(cls,ctor,a,charset);if(!e->ExceptionCheck())e->CallVoidMethod(sink,onText,str);e->DeleteLocalRef(a);e->DeleteLocalRef(charset);e->DeleteLocalRef(str);e->DeleteLocalRef(cls);if(e->ExceptionCheck())throw std::runtime_error("callback failed");}
}
extern "C" JNIEXPORT void JNICALL Java_com_wolfie_english_LocalModel_clearCacheNative(JNIEnv*,jclass){
 std::lock_guard<std::mutex> l(cacheMutex);++cacheEpoch;savedCache.reset();
}
extern "C" JNIEXPORT void JNICALL Java_com_wolfie_english_LocalModel_evictModelNative(JNIEnv*,jclass){evictModel();}
extern "C" JNIEXPORT jboolean JNICALL Java_com_wolfie_english_LocalModel_modelResidentNative(JNIEnv*,jclass){
 std::lock_guard<std::mutex> l(modelMutex);return idleModel?JNI_TRUE:JNI_FALSE;
}
extern "C" JNIEXPORT jint JNICALL Java_com_wolfie_english_LocalModel_generateNative(JNIEnv* e,jobject self,jbyteArray modelPath,jbyteArray prompt,jint maxTokens,jobject sink,jbyteArray scopeBytes,jbyteArray digestBytes,jboolean trace,jint ordinalChoices,jbyteArray managerScopeBytes,jint managerMode){
 try{
  std::unique_lock<std::mutex> lock(nativeMutex,std::try_to_lock);if(!lock.owns_lock())throw std::runtime_error("Native engine busy");
  uint64_t epoch;std::unique_ptr<wolfie::KvSnapshot> previous,pending;
  {std::lock_guard<std::mutex> l(cacheMutex);epoch=cacheEpoch;previous=std::move(savedCache);}
  std::string scope=scopeBytes?bytes(e,scopeBytes):"",digest=bytes(e,digestBytes);
  if(ordinalChoices<0||ordinalChoices>3)throw std::runtime_error("choice bound");
  bool useCache=ordinalChoices==0&&scope.size()==32&&digest.size()==64;
  if(!useCache)previous.reset();
  if(maxTokens<1||maxTokens>256)throw std::runtime_error("token limit");
  auto file=bytes(e,modelPath),user=bytes(e,prompt);W_STAGE("backend-init");std::call_once(backend,[]{llama_backend_init();});W_STAGE("backend-ready");
  auto cls=e->GetObjectClass(self);State state{e,self,e->GetMethodID(cls,"isCancelled","()Z")};
  jmethodID traceToken=trace?e->GetMethodID(cls,"traceNativeToken","(I)V"):nullptr;
  jmethodID traceCache=trace?e->GetMethodID(cls,"traceCacheStats","(II)V"):nullptr;
  e->DeleteLocalRef(cls);if(trace&&(!traceToken||!traceCache))throw std::runtime_error("trace callback");auto sc=e->GetObjectClass(sink);auto cb=e->GetMethodID(sc,"onText","(Ljava/lang/String;)V");e->DeleteLocalRef(sc);if(!state.cancelled||!cb||e->ExceptionCheck())throw std::runtime_error("callback lookup");
  std::string managerScope=managerScopeBytes?bytes(e,managerScopeBytes):"";
  if(managerMode<0||managerMode>4||(managerMode>0&&(managerScope.size()!=32||digest!="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db")))throw std::runtime_error("manager bound");
  if((managerMode==3||managerMode==4)&&(!useCache||scope!=managerScope))throw std::runtime_error("manager KV scope");
  uint64_t slotEpoch;std::unique_ptr<ModelSlot> slot;
  {std::lock_guard<std::mutex> l(modelMutex);slotEpoch=modelEpoch;slot=std::move(idleModel);}
  if(!managerMode||managerMode==4||!slot||slot->scope!=managerScope||slot->digest!=digest||slot->file!=file||slot->mode!=managerMode)slot.reset();
  bool modelHit=slot&&slot->model;
  if(!slot){slot=std::make_unique<ModelSlot>();slot->file=file;slot->digest=digest;slot->scope=managerScope;slot->mode=managerMode;}
  W_STAGE("load-model");auto modelStart=Clock::now();auto mp=llama_model_default_params();mp.n_gpu_layers=0;mp.use_mmap=true;
  if(!slot->model)slot->model.reset(llama_model_load_from_file(file.c_str(),mp));
  auto& model=slot->model;if(!model)throw std::runtime_error("model load failed");W_STAGE("model-loaded");timing("qwen_native_model_load",modelStart);if(abort_decode(&state))return 0;
  W_STAGE("context-init");auto contextStart=Clock::now();auto cp=llama_context_default_params();cp.n_ctx=1024;cp.n_batch=64;cp.n_ubatch=32;const auto threads=std::max(1u,std::min(4u,std::thread::hardware_concurrency()));cp.n_threads=threads;cp.n_threads_batch=threads; // CPU only; cancellation checked between calls (JNIEnv not thread-safe).
  auto& ctx=slot->context;bool contextHit=bool(ctx);
  if(ctx){llama_synchronize(ctx.get());llama_memory_clear(llama_get_memory(ctx.get()),true);}
  else ctx.reset(llama_init_from_model(model.get(),cp));
  if(!ctx)throw std::runtime_error("context allocation failed");W_STAGE("context-ready");timing("qwen_native_context",contextStart);
#ifdef __ANDROID__
  __android_log_print(ANDROID_LOG_INFO,"WolfieNativeStage","cp97-manager mode=%d model-hit=%d context-hit=%d",(int)managerMode,(int)modelHit,(int)contextHit);
#endif
  if(trace){auto mc=e->GetObjectClass(self);auto mt=e->GetMethodID(mc,"traceManagerStats","(II)V");e->DeleteLocalRef(mc);if(!mt||e->ExceptionCheck())throw std::runtime_error("manager trace");e->CallVoidMethod(self,mt,(jint)modelHit,(jint)contextHit);if(e->ExceptionCheck())throw std::runtime_error("manager trace callback");}
  W_STAGE("tokenize");auto tokenStart=Clock::now();auto vocab=llama_model_get_vocab(model.get());const char* tmpl=llama_model_chat_template(model.get(),nullptr);if(!tmpl)throw std::runtime_error("model chat template missing");
  llama_chat_message msgs[]={{"system","You are an English tutor. Give concise explanations in Russian or English as requested. Do not claim to grade exams."},{"user",user.c_str()}};
  std::vector<char> formatted(16384);int n=llama_chat_apply_template(tmpl,msgs,2,true,formatted.data(),formatted.size());if(n<=0||n>static_cast<int>(formatted.size()))throw std::runtime_error("chat template unsupported or too large");
  std::vector<llama_token> tokens(768);n=llama_tokenize(vocab,formatted.data(),n,tokens.data(),tokens.size(),true,true);if(n<=0||n+maxTokens>1024)throw std::runtime_error("context limit");tokens.resize(n);timing("qwen_native_tokenize",tokenStart);
#ifdef __ANDROID__
  __android_log_print(ANDROID_LOG_INFO,"WolfieNativeStage","prompt-tokens=%d ctx=%u batch=%u ubatch=%u threads=%u",n,(unsigned)cp.n_ctx,(unsigned)cp.n_batch,(unsigned)cp.n_ubatch,threads);
#endif
  W_STAGE("prefill-batch64-ubatch32");W_STAGE("prefill");auto prefillStart=Clock::now();
  size_t reused=0;
  if(useCache&&previous&&previous->matches(scope,digest,threads,maxTokens,epoch,managerMode)){
    reused=previous->common(tokens);
    if(reused){
      const bool restored=llama_state_seq_set_data(ctx.get(),previous->data.data(),previous->data.size(),0)==previous->data.size();
      if(!restored||!llama_memory_seq_rm(llama_get_memory(ctx.get()),0,(llama_pos)reused,-1)){
        // Never decode over an ambiguous partial restore. Recreate an empty context.
        ctx.reset();ctx.reset(llama_init_from_model(model.get(),cp));if(!ctx)throw std::runtime_error("cold context allocation failed");reused=0;
      }
    }
  }
  previous.reset();
  const size_t keep=wolfie::KvSnapshot::keep(tokens.size());
  for(int i=(int)reused;i<n;i+=64){
    if(abort_decode(&state))return 0;
    // Snapshot BEFORE the final prefill chunk. Generated tokens and final logits are never retained.
    if(useCache&&(size_t)i==keep&&keep){
      llama_synchronize(ctx.get());const size_t size=llama_state_seq_get_size(ctx.get(),0);
      if(size&&size<=wolfie::KV_CAP){
        try{pending=std::make_unique<wolfie::KvSnapshot>();pending->data.resize(size);if(llama_state_seq_get_data(ctx.get(),pending->data.data(),size,0)==size){
          pending->prefix.assign(tokens.begin(),tokens.begin()+keep);pending->scope=scope;pending->digest=digest;pending->threads=threads;pending->limit=maxTokens;pending->epoch=epoch;pending->mode=managerMode;if(managerMode==4)pending->exact_prompt=tokens;pending->seal();
        }else pending.reset();}catch(const std::bad_alloc&){pending.reset();}
      }
    }
    if(llama_decode(ctx.get(),llama_batch_get_one(tokens.data()+i,std::min(64,n-i)))!=0)throw std::runtime_error("prompt decode failed");
  }
  llama_synchronize(ctx.get());timing("qwen_native_prefill",prefillStart);
#ifdef __ANDROID__
  __android_log_print(ANDROID_LOG_INFO,"WolfieNativeStage","cache-reused-tokens=%u snapshot-bytes=%u",(unsigned)reused,(unsigned)(pending?pending->data.size():0));
#endif
  W_STAGE("prefill-ready");std::unique_ptr<llama_sampler,decltype(&llama_sampler_free)> sampler(nullptr,llama_sampler_free);
  if(ordinalChoices){
    // Fixed syntax; only the model chooses an allowed numeric option or abstains (0).
    std::string grammar=R"gbnf(root ::= "{" ws "\"choice\"" ws ":" ws choice ws "}"
ws ::= " "?
choice ::= "0")gbnf";
    for(int i=1;i<=ordinalChoices;++i)grammar+=" | \""+std::to_string(i)+"\"";
    grammar+='\n';
    sampler.reset(llama_sampler_chain_init(llama_sampler_chain_default_params()));
    if(!sampler)throw std::runtime_error("sampler chain failed");
    auto* g=llama_sampler_init_grammar(vocab,grammar.c_str(),"root");if(!g)throw std::runtime_error("choice grammar failed");llama_sampler_chain_add(sampler.get(),g);
    auto* greedy=llama_sampler_init_greedy();if(!greedy)throw std::runtime_error("sampler failed");llama_sampler_chain_add(sampler.get(),greedy);
  }else sampler.reset(llama_sampler_init_greedy());
  if(!sampler)throw std::runtime_error("sampler failed");Utf8Stream stream;int count=0;auto decodeStart=Clock::now();long long emitNs=0;
  while(count<maxTokens&&!abort_decode(&state)){
   if(count==0)W_STAGE("sample-first");auto tok=llama_sampler_sample(sampler.get(),ctx.get(),-1);if(trace){e->CallVoidMethod(self,traceToken,(jint)tok);if(e->ExceptionCheck())throw std::runtime_error("token trace failed");}if(llama_vocab_is_eog(vocab,tok))break;
   char buffer[4096];int len=llama_token_to_piece(vocab,tok,buffer,sizeof(buffer),0,false);if(len<0||len>static_cast<int>(sizeof(buffer)))throw std::runtime_error("token piece limit");
   auto emitStart=Clock::now();emit(e,sink,cb,stream.push(std::string(buffer,len)));emitNs+=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-emitStart).count();++count;if(count==1)W_STAGE("first-token");if(count<maxTokens&&!abort_decode(&state)&&llama_decode(ctx.get(),llama_batch_get_one(&tok,1))!=0)throw std::runtime_error("token decode failed");
  }
  if(!stream.complete()&&!abort_decode(&state))throw std::runtime_error("incomplete terminal UTF-8");
  if(abort_decode(&state)||e->ExceptionCheck())return 0;
  int saved=0;
  {std::lock_guard<std::mutex> l(cacheMutex);if(useCache&&pending&&epoch==cacheEpoch&&count>0){saved=(int)pending->data.size();savedCache=std::move(pending);}}
  if(trace){e->CallVoidMethod(self,traceCache,(jint)reused,(jint)saved);if(e->ExceptionCheck()){std::lock_guard<std::mutex> l(cacheMutex);++cacheEpoch;savedCache.reset();throw std::runtime_error("cache trace failed");}}
  timing("qwen_native_generation",decodeStart);
#ifdef __ANDROID__
  __android_log_print(ANDROID_LOG_INFO,"WolfiePerf","stage=qwen_jni_callback ns=%lld",emitNs);
#endif
  // Context lifetime precedes model lifetime. No retained context in mode B.
  if(managerMode==1)ctx.reset();
  if(managerMode==4){ctx.reset();slot.reset();} // snapshot-only: release context before weights
  else if(managerMode&&count>0){
    std::lock_guard<std::mutex> l(modelMutex);
    if(slotEpoch==modelEpoch)idleModel=std::move(slot);
  }
  W_STAGE("generation-return");return count;
 }catch(const std::exception& ex){if(!e->ExceptionCheck()){auto c=e->FindClass("java/io/IOException");if(c)e->ThrowNew(c,ex.what());}return -1;}
}
