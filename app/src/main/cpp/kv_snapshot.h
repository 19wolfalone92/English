#pragma once
#include <algorithm>
#include <cstdint>
#include <cstddef>
#include <string>
#include <vector>
// No disk serialization. The only retained state is one aligned prefix and its bounded KV bytes.
namespace wolfie {
constexpr size_t KV_CAP = 16u * 1024u * 1024u;
constexpr size_t KV_BLOCK = 64;
template<class T> void wipe(std::vector<T>& v) noexcept {
    volatile unsigned char* p = reinterpret_cast<volatile unsigned char*>(v.data());
    for(size_t i=0;i<v.size()*sizeof(T);++i)p[i]=0;
    std::vector<T>().swap(v);
}
struct KvSnapshot {
    std::string scope,digest;
    unsigned threads=0,limit=0;
    uint64_t epoch=0;
    std::vector<int32_t> prefix;
    std::vector<uint8_t> data;
    ~KvSnapshot(){clear();}
    void clear() noexcept {wipe(prefix);wipe(data);scope.clear();digest.clear();threads=limit=0;epoch=0;}
    bool matches(const std::string& s,const std::string& d,unsigned t,unsigned l,uint64_t e) const {
        return !s.empty()&&scope==s&&digest==d&&threads==t&&limit==l&&epoch==e&&!data.empty()&&data.size()<=KV_CAP;
    }
    size_t common(const std::vector<int32_t>& tokens) const noexcept {
        if(tokens.empty())return 0;
        size_t n=0;while(n<prefix.size()&&n+1<tokens.size()&&prefix[n]==tokens[n])++n;
        return (n/KV_BLOCK)*KV_BLOCK;
    }
    static size_t keep(size_t n) noexcept{return n?((n-1)/KV_BLOCK)*KV_BLOCK:0;}
};
}
