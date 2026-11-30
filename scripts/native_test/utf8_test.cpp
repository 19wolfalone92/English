#include "utf8_stream.h"
#include <cassert>
#include <iostream>
int main(){Utf8Stream s;assert(s.push("Hi ")=="Hi ");assert(s.push("\xd0").empty());assert(s.push("\x9f")=="П");assert(s.push("\xf0\x9f").empty());assert(s.push("\x98\x80")=="😀");assert(s.complete());for(auto bad:{"\xc0\x80","\xed\xa0\x80","\xf4\x90\x80\x80","\xe2\x28\xa1"}){bool caught=false;try{Utf8Stream t;t.push(bad);}catch(...){caught=true;}assert(caught);}std::cout<<"PASS UTF-8 streaming split tokens, Cyrillic, emoji, invalid encodings (host only)\n";}
