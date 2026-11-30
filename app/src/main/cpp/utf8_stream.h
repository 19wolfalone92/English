#pragma once
#include <string>
#include <stdexcept>
// Accept only complete UTF-8 scalar values; hold trailing partial bytes between tokens.
class Utf8Stream {
    std::string pending;
public:
    std::string push(const std::string& bytes){
        pending+=bytes;size_t i=0;
        while(i<pending.size()){
            unsigned char c=pending[i];size_t n= c<0x80?1:c>=0xc2&&c<=0xdf?2:c>=0xe0&&c<=0xef?3:c>=0xf0&&c<=0xf4?4:0;
            if(!n)throw std::runtime_error("invalid UTF-8 lead");
            if(i+n>pending.size())break;
            for(size_t j=1;j<n;j++)if((static_cast<unsigned char>(pending[i+j])&0xc0)!=0x80)throw std::runtime_error("invalid UTF-8 continuation");
            if(n>=3){unsigned char d=pending[i+1];if((c==0xe0&&d<0xa0)||(c==0xed&&d>=0xa0)||(c==0xf0&&d<0x90)||(c==0xf4&&d>=0x90))throw std::runtime_error("invalid UTF-8 scalar");}
            i+=n;
        }
        auto out=pending.substr(0,i);pending.erase(0,i);return out;
    }
    bool complete()const{return pending.empty();}
};
