#include "../../app/src/main/cpp/kv_snapshot.h"
#include <cassert>
#include <iostream>
using wolfie::KvSnapshot;
int main(){
 KvSnapshot s;assert(!s.matches("a","b",2,128,1));assert(s.common({})==0);
 s.scope="a";s.digest="b";s.threads=2;s.limit=128;s.epoch=1;s.data.resize(32,7);
 for(int i=0;i<256;++i){s.prefix.push_back(i);}
 s.seal();std::vector<int32_t> t=s.prefix;
 assert(s.matches("a","b",2,128,1));assert(!s.matches("other","b",2,128,1));assert(!s.matches("a","other",2,128,1));assert(!s.matches("a","b",4,128,1));assert(!s.matches("a","b",2,256,1));assert(!s.matches("a","b",2,128,2));
 assert(s.common(t)==192); t.push_back(256);assert(s.common(t)==256);
 t[151]=-1;assert(s.common(t)==128);t[31]=-1;assert(s.common(t)==0);
 assert(KvSnapshot::keep(0)==0&&KvSnapshot::keep(64)==0&&KvSnapshot::keep(65)==64&&KvSnapshot::keep(256)==192&&KvSnapshot::keep(257)==256);
 s.mode=4;s.exact_prompt=t;s.seal();assert(s.matches("a","b",2,128,1,4));assert(!s.matches("a","b",2,128,1,3));
 auto different=t;different.back()=999;assert(s.common(different)==0);
 s.data[0]^=1;assert(!s.matches("a","b",2,128,1,4));s.data[0]^=1;assert(s.matches("a","b",2,128,1,4));
 s.prefix[0]^=1;assert(!s.matches("a","b",2,128,1,4));s.prefix[0]^=1;
 s.data.resize(wolfie::KV_CAP+1,3);assert(!s.matches("a","b",2,128,1));s.clear();assert(s.data.empty()&&s.data.capacity()==0&&s.prefix.empty()&&s.prefix.capacity()==0&&s.scope.empty());
 std::cout<<"PASS extended bounded KV identity/alignment/invalidation policy assertions; no native inference simulated\n";
}
