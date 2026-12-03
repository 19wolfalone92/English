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
    unsigned threads=0,limit=0,mode=0;
    uint64_t integrity=0;
    std::vector<int32_t> exact_prompt; // E only; process-local, never persisted
    uint64_t epoch=0;
    std::vector<int32_t> prefix;
    std::vector<uint8_t> data;
    ~KvSnapshot(){clear();}
    // Detect accidental corruption of in-memory state before passing bytes to llama.cpp.
    // This is not a cryptographic authenticity claim or a disk format.
    uint64_t checksum() const noexcept {
        uint64_t h=14695981039346656037ull;
        auto mix=[&](uint64_t x){for(unsigned i=0;i<8;i++){h^=(x>>(8*i))&255u;h*=1099511628211ull;}};
        mix(mode);mix(epoch);mix(threads);mix(limit);mix(data.size());mix(prefix.size());mix(exact_prompt.size());
        for(unsigned char c:scope)mix(c);for(unsigned char c:digest)mix(c);
        for(int32_t t:prefix)mix((uint32_t)t);for(int32_t t:exact_prompt)mix((uint32_t)t);
        for(uint8_t b:data){h^=b;h*=1099511628211ull;}return h;
    }
    void seal() noexcept {integrity=checksum();}
    void clear() noexcept {wipe(prefix);wipe(exact_prompt);wipe(data);scope.clear();digest.clear();threads=limit=mode=0;epoch=integrity=0;}
    bool matches(const std::string& s,const std::string& d,unsigned t,unsigned l,uint64_t e,unsigned m=0) const {
        return !s.empty()&&scope==s&&digest==d&&threads==t&&limit==l&&epoch==e&&mode==m&&!data.empty()&&data.size()<=KV_CAP&&prefix.size()<=768&&exact_prompt.size()<=768&&integrity==checksum();
    }
    size_t common(const std::vector<int32_t>& tokens) const noexcept {
        if(tokens.empty()||(mode==4&&exact_prompt!=tokens))return 0;
        size_t n=0;while(n<prefix.size()&&n+1<tokens.size()&&prefix[n]==tokens[n])++n;
        return (n/KV_BLOCK)*KV_BLOCK;
    }
    static size_t keep(size_t n) noexcept{return n?((n-1)/KV_BLOCK)*KV_BLOCK:0;}
};
}
