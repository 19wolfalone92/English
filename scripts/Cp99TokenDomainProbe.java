package com.wolfie.english;
public final class Cp99TokenDomainProbe {
 public static void main(String[] args) {
  if(GecTokenDomain.isTextToken(-1)||GecTokenDomain.isTextToken(Long.MAX_VALUE))throw new AssertionError("bounds");
  for(int id=0;id<32128;id++)if(GecTokenDomain.isTextToken(id))System.out.println(id);
 }
}
