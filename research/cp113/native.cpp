#include <llama.h>
#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
using Clock=std::chrono::steady_clock;
static double ms(Clock::time_point t){return std::chrono::duration<double,std::milli>(Clock::now()-t).count();}
static std::string hex(const std::string& s){const char* h="0123456789abcdef";std::string r;for(unsigned char c:s){r+=h[c>>4];r+=h[c&15];}return r;}
static std::vector<llama_token> tokenize(llama_model* m,const std::string& user,int budget,std::string& formatted){
    auto v=llama_model_get_vocab(m);auto tmpl=llama_model_chat_template(m,nullptr);if(!tmpl)throw std::runtime_error("template");
    llama_chat_message msgs[]={{"system","You are an English tutor. Give concise explanations in Russian or English as requested. Do not claim to grade exams."},{"user",user.c_str()}};
    std::vector<char> f(16384);int n=llama_chat_apply_template(tmpl,msgs,2,true,f.data(),f.size());if(n<=0||n>(int)f.size())throw std::runtime_error("format");
    formatted.assign(f.data(),n);std::vector<llama_token> tok(768);n=llama_tokenize(v,f.data(),n,tok.data(),tok.size(),true,true);if(n<=0||n+budget>1024)throw std::runtime_error("context");tok.resize(n);return tok;
}
static void run(llama_context* ctx,llama_token* tok,int n,int batch){
    for(int i=0;i<n;i+=batch)if(llama_decode(ctx,llama_batch_get_one(tok+i,std::min(batch,n-i)))!=0)throw std::runtime_error("decode");
    llama_synchronize(ctx);
}
int main(int argc,char** argv){
  try{
    if(argc!=5)throw std::runtime_error("args: model prompt-tsv mode budget"); int budget=std::stoi(argv[4]);if(budget!=64&&budget!=128&&budget!=256&&budget!=512)throw std::runtime_error("budget");
    std::string mode=argv[3];bool cache=false;bool constrained=false;bool reload=mode=="reload";int batch=64;
    if(mode!="persistent"&&mode!="reload")throw std::runtime_error("mode");
    llama_backend_init();auto mp=llama_model_default_params();mp.n_gpu_layers=0;mp.use_mmap=true;
    std::unique_ptr<llama_model,decltype(&llama_model_free)> model(nullptr,llama_model_free);
    auto cp=llama_context_default_params();cp.n_ctx=1024;cp.n_batch=batch;cp.n_ubatch=batch/2;cp.n_threads=2;cp.n_threads_batch=2;
    std::unique_ptr<llama_context,decltype(&llama_free)> ctx(nullptr,llama_free);
    std::vector<llama_token> prev;
    std::ifstream in(argv[2]);std::string line;if(!in)throw std::runtime_error("input");
    std::cout<<"case\tkey\tmode\tprompt_tokens\treused\tload_ms\tcontext_ms\tprefill_ms\tfirst_ms\ttotal_ms\tgenerated\ttokens\toutput_hex\tprompt_hex\tprompt_ids\tbudget\ttermination\teog_token\ttemplate_hex\n";
    int rows=0;while(std::getline(in,line)){
      auto a=line.find('\t'),b=line.find('\t',a+1);if(a==std::string::npos||b==std::string::npos)throw std::runtime_error("tsv");
      auto id=line.substr(0,a),key=line.substr(a+1,b-a-1),prompt=line.substr(b+1);auto start=Clock::now();double load_ms=0;if(!model){auto lt=Clock::now();model.reset(llama_model_load_from_file(argv[1],mp));if(!model)throw std::runtime_error("model");load_ms=ms(lt);}std::string formatted;auto tok=tokenize(model.get(),prompt,budget,formatted);
      auto contextStart=Clock::now();if(!cache||!ctx){ctx.reset(llama_init_from_model(model.get(),cp));if(!ctx)throw std::runtime_error("ctx");prev.clear();}
      double context=ms(contextStart);size_t common=0;
      if(cache&&!prev.empty()){
        // Never reuse generated tokens or final prompt logits. Recompute final prompt token.
        while(common<prev.size()&&common+1<tok.size()&&prev[common]==tok[common])++common;
        // Preserve the exact original prefill chunk boundaries; never reuse an incomplete chunk.
        common=(common/(size_t)batch)*(size_t)batch;
        if(!llama_memory_seq_rm(llama_get_memory(ctx.get()),0,(llama_pos)common,-1))throw std::runtime_error("KV partial remove");
      }
      auto prefill=Clock::now();run(ctx.get(),tok.data()+common,(int)(tok.size()-common),batch);double pp=ms(prefill);
      std::unique_ptr<llama_sampler,decltype(&llama_sampler_free)> sampler(nullptr,llama_sampler_free);
      if(constrained){
        const char* grammar=R"gbnf(root ::= "{" ws "\"choice\"" ws ":" ws choice ws "}"
ws ::= " "?
choice ::= "1" | "2"
)gbnf";
        sampler.reset(llama_sampler_chain_init(llama_sampler_chain_default_params()));
        if(!sampler)throw std::runtime_error("chain");
        auto* g=llama_sampler_init_grammar(llama_model_get_vocab(model.get()),grammar,"root");if(!g)throw std::runtime_error("grammar");llama_sampler_chain_add(sampler.get(),g);
        auto* greedy=llama_sampler_init_greedy();if(!greedy)throw std::runtime_error("greedy");llama_sampler_chain_add(sampler.get(),greedy);
      }else sampler.reset(llama_sampler_init_greedy());
      if(!sampler)throw std::runtime_error("sampler");
      std::vector<llama_token> generated;std::string output;double first=-1;std::string termination="BUDGET";llama_token eog=-1;
      for(int i=0;i<budget;i++){auto t=llama_sampler_sample(sampler.get(),ctx.get(),-1);if(first<0)first=ms(start);if(llama_vocab_is_eog(llama_model_get_vocab(model.get()),t)){termination="EOS_EOT";eog=t;break;}generated.push_back(t);
        char p[4096];int n=llama_token_to_piece(llama_model_get_vocab(model.get()),t,p,sizeof(p),0,false);if(n<0||n>(int)sizeof(p))throw std::runtime_error("piece");output.append(p,n);if(i+1<budget)run(ctx.get(),&t,1,1);
      }
      double total=ms(start);
      std::cout<<id<<'\t'<<key<<'\t'<<mode<<'\t'<<tok.size()<<'\t'<<common<<'\t'<<load_ms<<'\t'<<context<<'\t'<<pp<<'\t'<<first<<'\t'<<total<<'\t'<<generated.size()<<'\t';
      for(size_t i=0;i<generated.size();i++){if(i)std::cout<<',';std::cout<<generated[i];}std::cout<<'\t'<<hex(output)<<'\t'<<hex(formatted)<<'\t';for(size_t i=0;i<tok.size();i++){if(i)std::cout<<',';std::cout<<tok[i];}std::cout<<'\t'<<budget<<'\t'<<termination<<'\t'<<eog<<'\t'<<hex(llama_model_chat_template(model.get(),nullptr))<<'\n'<<std::flush;
      prev=tok;++rows;if(!cache)ctx.reset();if(reload)model.reset();
    }
    if(rows<=0||rows>40)throw std::runtime_error("row count");
    ctx.reset();model.reset();llama_backend_free();return 0;
  }catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}
}
