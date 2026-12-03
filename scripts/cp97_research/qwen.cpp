#include <llama.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <fstream>
#include <iostream>
#include <memory>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using Clock=std::chrono::steady_clock;
static double ms(Clock::time_point t){return std::chrono::duration<double,std::milli>(Clock::now()-t).count();}
static std::string hex(const std::string& s){const char* h="0123456789abcdef";std::string r;for(unsigned char c:s){r+=h[c>>4];r+=h[c&15];}return r;}
static std::vector<llama_token> tokenize(llama_model* m,const std::string& user){
    auto v=llama_model_get_vocab(m);auto tmpl=llama_model_chat_template(m,nullptr);if(!tmpl)throw std::runtime_error("template");
    llama_chat_message msgs[]={{"system","You are an English tutor. Give concise explanations in Russian or English as requested. Do not claim to grade exams."},{"user",user.c_str()}};
    std::vector<char> f(16384);int n=llama_chat_apply_template(tmpl,msgs,2,true,f.data(),f.size());if(n<=0||n>(int)f.size())throw std::runtime_error("format");
    std::vector<llama_token> tok(768);n=llama_tokenize(v,f.data(),n,tok.data(),tok.size(),true,true);if(n<=0||n+128>1024)throw std::runtime_error("context");tok.resize(n);return tok;
}
static void run(llama_context* ctx,llama_token* tok,int n){for(int i=0;i<n;i+=64)if(llama_decode(ctx,llama_batch_get_one(tok+i,std::min(64,n-i)))!=0)throw std::runtime_error("decode");llama_synchronize(ctx);}
static std::set<llama_token> variants(const llama_vocab* v,const std::vector<std::string>& words){
   std::set<llama_token> r;for(const auto& w:words){llama_token a[8];int n=llama_tokenize(v,w.data(),w.size(),a,8,false,false);if(n==1)r.insert(a[0]);}if(r.empty())throw std::runtime_error("empty variant set");return r;
}
static double lse(const float* logits,const std::set<llama_token>& ids){double max=-INFINITY;for(auto id:ids)max=std::max(max,(double)logits[id]);double sum=0;for(auto id:ids)sum+=std::exp(logits[id]-max);if(!std::isfinite(max)||!std::isfinite(sum)||sum<=0)throw std::runtime_error("logit invalid");return max+std::log(sum);}
int main(int argc,char** argv){
  try{
    if(argc!=4)throw std::runtime_error("args");std::string mode=argv[3];bool score=mode=="score";if(!score&&mode!="baseline")throw std::runtime_error("mode");
    llama_backend_init();auto mp=llama_model_default_params();mp.n_gpu_layers=0;mp.use_mmap=true;
    std::unique_ptr<llama_model,decltype(&llama_model_free)> model(llama_model_load_from_file(argv[1],mp),llama_model_free);if(!model)throw std::runtime_error("model");
    auto vocab=llama_model_get_vocab(model.get());auto yes=variants(vocab,{"Yes"," yes","yes"," Yes","YES"," YES"}),no=variants(vocab,{"No"," no","no"," No","NO"," NO"});
    for(auto id:yes)if(no.count(id))throw std::runtime_error("variant overlap");
    auto cp=llama_context_default_params();cp.n_ctx=1024;cp.n_batch=64;cp.n_ubatch=32;cp.n_threads=2;cp.n_threads_batch=2;
    std::ifstream in(argv[2]);std::string line;if(!in)throw std::runtime_error("input");
    std::cout<<"case\tkey\tmode\tprompt_tokens\tms\tscore\toutput_hex\n";
    int rows=0;while(std::getline(in,line)){
      auto a=line.find('\t'),b=line.find('\t',a+1);if(a==std::string::npos||b==std::string::npos)throw std::runtime_error("tsv");
      auto id=line.substr(0,a),key=line.substr(a+1,b-a-1),prompt=line.substr(b+1);auto tok=tokenize(model.get(),prompt);
      auto start=Clock::now();std::unique_ptr<llama_context,decltype(&llama_free)> ctx(llama_init_from_model(model.get(),cp),llama_free);if(!ctx)throw std::runtime_error("ctx");
      run(ctx.get(),tok.data(),tok.size());double value=0;std::string output;
      if(score){auto logits=llama_get_logits_ith(ctx.get(),-1);if(!logits)throw std::runtime_error("logits");value=lse(logits,yes)-lse(logits,no);}
      else{
        std::unique_ptr<llama_sampler,decltype(&llama_sampler_free)> sampler(llama_sampler_init_greedy(),llama_sampler_free);if(!sampler)throw std::runtime_error("sampler");
        for(int i=0;i<128;i++){auto t=llama_sampler_sample(sampler.get(),ctx.get(),-1);if(llama_vocab_is_eog(vocab,t))break;
          char p[4096];int n=llama_token_to_piece(vocab,t,p,sizeof(p),0,false);if(n<0||n>(int)sizeof(p))throw std::runtime_error("piece");output.append(p,n);if(i+1<128)run(ctx.get(),&t,1);}
      }
      std::cout<<id<<'\t'<<key<<'\t'<<mode<<'\t'<<tok.size()<<'\t'<<ms(start)<<'\t'<<value<<'\t'<<hex(output)<<'\n'<<std::flush;++rows;
    }
    if(rows<=0)throw std::runtime_error("row count");model.reset();llama_backend_free();return 0;
  }catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}
}
