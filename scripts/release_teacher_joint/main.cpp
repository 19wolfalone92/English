
#include <llama.h>
#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
static std::string hex(const std::string&s){const char*h="0123456789abcdef";std::string r;for(unsigned char c:s){r+=h[c>>4];r+=h[c&15];}return r;}
int main(int argc,char**argv){
 try{
 if(argc!=3)throw std::runtime_error("args");
 llama_backend_init();auto mp=llama_model_default_params();mp.n_gpu_layers=0;mp.use_mmap=true;
 std::unique_ptr<llama_model,decltype(&llama_model_free)> m(llama_model_load_from_file(argv[1],mp),llama_model_free);
 if(!m)throw std::runtime_error("load");
 auto v=llama_model_get_vocab(m.get());auto tmpl=llama_model_chat_template(m.get(),nullptr);
 if(!tmpl)throw std::runtime_error("template");
 auto cp=llama_context_default_params();cp.n_ctx=1024;cp.n_batch=64;cp.n_ubatch=32;cp.n_threads=4;cp.n_threads_batch=4;
 std::ifstream in(argv[2]);std::string row;int nr=0;
 while(std::getline(in,row)){
  auto a=row.find('\t'),b=row.find('\t',a+1);
  if(a==std::string::npos||b==std::string::npos)throw std::runtime_error("tsv");
  auto id=row.substr(0,a),mode=row.substr(a+1,b-a-1),user=row.substr(b+1);
  int choices=std::stoi(mode);
  llama_chat_message msgs[]={{"system","You are an English tutor. Give concise explanations in Russian or English as requested. Do not claim to grade exams."},{"user",user.c_str()}};
  std::vector<char> f(16384);int n=llama_chat_apply_template(tmpl,msgs,2,true,f.data(),f.size());if(n<=0||n>(int)f.size())throw std::runtime_error("format");
  std::vector<llama_token> tok(768);n=llama_tokenize(v,f.data(),n,tok.data(),tok.size(),true,true);if(n<=0||n+(choices?32:256)>1024)throw std::runtime_error("context");tok.resize(n);
  std::unique_ptr<llama_context,decltype(&llama_free)> ctx(llama_init_from_model(m.get(),cp),llama_free);
  if(!ctx)throw std::runtime_error("ctx");
  auto start=std::chrono::steady_clock::now();
  for(int i=0;i<n;i+=64)if(llama_decode(ctx.get(),llama_batch_get_one(tok.data()+i,std::min(64,n-i)))!=0)throw std::runtime_error("prefill");
  std::unique_ptr<llama_sampler,decltype(&llama_sampler_free)> s(nullptr,llama_sampler_free);
  if(choices){
    std::string grammar=R"gbnf(root ::= "{" ws "\"choice\"" ws ":" ws choice ws "}"
ws ::= " "?
choice ::= "0")gbnf";
    for(int i=1;i<=choices;i++)grammar+=" | \""+std::to_string(i)+"\"";
    grammar+='\n';
    s.reset(llama_sampler_chain_init(llama_sampler_chain_default_params()));
    auto*g=llama_sampler_init_grammar(v,grammar.c_str(),"root");if(!g)throw std::runtime_error("grammar");llama_sampler_chain_add(s.get(),g);llama_sampler_chain_add(s.get(),llama_sampler_init_greedy());
  }else s.reset(llama_sampler_init_greedy());
  std::string output;std::vector<int> ids;bool eos=false;
  for(int i=0;i<(choices?32:256);i++){auto t=llama_sampler_sample(s.get(),ctx.get(),-1);if(llama_vocab_is_eog(v,t)){eos=true;break;}
    ids.push_back(t);char b[4096];int z=llama_token_to_piece(v,t,b,sizeof(b),0,false);if(z<0||z>(int)sizeof(b))throw std::runtime_error("piece");output.append(b,z);if(i+1<(choices?32:256)&&llama_decode(ctx.get(),llama_batch_get_one(&t,1))!=0)throw std::runtime_error("decode");}
  auto ms=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-start).count();
  std::cout<<id<<'\t'<<n<<'\t'<<ids.size()<<'\t'<<eos<<'\t'<<ms<<'\t'<<hex(output)<<std::endl;++nr;
 }
 m.reset();llama_backend_free();if(!nr)throw std::runtime_error("zero rows");return 0;
 }catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<std::endl;return 1;}
}
