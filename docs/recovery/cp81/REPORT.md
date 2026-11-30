# CP81 — qualification partial

RELEASE 1.0.0: NO GO. Candidate 0.10.13/39. Original 33 gates: 7 PASS, 17 PARTIAL, 3 FAIL, 2 NOT TESTED, 3 UNVERIFIED, 1 BLOCKED. No new complete gate; real engineering progress. Feature/content freeze and PR5 no merge retained.

## Actual integrated GEC
Full product debug build b8fd5421e451d3c0de61e186befff254315191e6: run 46529476993 SUCCESS; API35 16 KiB, install/launch, GecIntegrationTest OK, 23 exact tokenizer parity cases, cancellation/retry. Archive readback 46532005661 SUCCESS. APK SHA 92567435a72181aaee5b0a12c01c16ab1e6d662583a4b51f6403153219a6d091; debug certificate 931c0262a1913c4b7d00166043185354a2a45c37b7d9e17b9d1fe991fed47d58. Not permanent QA. UI code integrated, not full UI end-to-end certified. Direct pinned GEC model recovery and actual tested-debug export added in 80a7a26c; export run 46531697333 in progress.

## Qwen
Run 46522024300 cancelled. Retry 46528321771 proves actual GGUF generation and cancellation, not merely loading. 8 tokens in 180969 ms; 96 in 594982 ms; 36 in 243048 ms. English wrongly calls a definite; Russian wrongly says a is the first letter and an the last letter. Cancellation after 1 token, 47735 ms. Strict unchanged test timed out exit124. Full quality/latency/ANR/multi-turn not accepted. Debug CPU -O3 and available-thread cap change isolated in e5277661; CI 46532447235 in progress. This is a performance hypothesis to verify, not a proven fix or model quality change.

## Speech
Single Sherpa-ONNX static runtime compiled and native ELF checked. First actual speech run 46529400801 failed due verified LMKD kill of app. Second 46531180257 increased guest RAM and separated ASR/TTS test processes; API35 16K and two APK installs succeeded, then Android system process fatal android.fg and Activity broken pipe exit224 before inference. Underlying second failure not established. WER/dynamic TTS results absent.

## Assessment
Actual frozen JFLEG 747 Linux inference: zero runtime failures, raw GLEU 0.41539728359807865 equals baseline; screened 0.4086499106150672, strict exact metric unnormalized, no quality PASS. Original teacher bank all 18 processed, 7/12 keyed, 6 open human review; FAIL retained. No changed educational thresholds or exam content.

## QA and durable recovery
QA branch 45483b0ef477e192910e60bc199fd224f5e54174 contains identical integrated GEC source, owner-only PKCS12 script and exact commit approval gate. Protected environment/secret operations unavailable in connector; no key generated, no owner signing request. Full speech and teacher not integrated/accepted. Ten snapshots persisted in owner Library, metadata readback; local independent rehash unavailable. Physical read-only snapshot script syntax verified by CI, actual Samsung not connected. Standard hosted public CI only; no paid resources initiated.

See evidence.json for all exact identifiers and acceptance-33.csv for all original gates.
