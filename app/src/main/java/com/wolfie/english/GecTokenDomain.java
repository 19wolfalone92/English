package com.wolfie.english;
/**
 * Token domain of the original SHA-256 verified T5 tokenizer.
 * Unigram ordinary tokens 3..31999, 0 PAD, 1 EOS, 2 UNK;
 * 32000..32099 sentinel/special, 32100..32127 absent padded logits.
 * Do not substitute a lower-scoring token for an invalid greedy output.
 * The exhaustive host test checks this predicate against the exact tokenizer.
 */
final class GecTokenDomain {
    private GecTokenDomain(){}
    static boolean isTextToken(long id){return id>=3 && id<32000;}
}
