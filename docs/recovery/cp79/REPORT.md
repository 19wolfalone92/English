# Wolfie English — CP79-WIP

Previous checkpoint revision 78. RELEASE 1.0.0: NO GO. Candidate 0.10.13 (39). Feature/content freeze retained. PR #5 not merged.

## Confirmed progress
- Full CI 46518641483 SUCCESS; both original APK archives, APK SHA-256, CRC, signatures, ABI ELF/ZIP alignment and package metadata independently checked by audit 46522907784 SUCCESS. These are debug-signed candidates, NOT permanent QA. Do not uninstall or replace existing app with an incompatible cert.
- Audit restored and verified 1227 frozen audio files. QA workflow now reuses the pinned artifact instead of regeneration, has explicit PKCS12 and denies the known debug signer. Permanent signing was not activated; owner environment and backup unverified.
- Original AVD failure archive verified SHA/CRC. Explicit AVD directory, ini/config and list checks fixed the missing AVD error. Run 46522024300 steps 1–13 succeeded, including real boot, PAGE_SIZE=16384, install/launch and exact Qwen weights. JNI test still in progress at evidence capture. Research APK is not the full product.
- Pinned T5 original model graph and tokenizer qualification 46523447900 SUCCESS; five actual host inference outputs (development tests, not independent exam). New opt-in Android GEC engine uses original model hashes, bounded ASCII tokenizer, real encoder/init-decoder ONNX inference, EOS/cancellation guards and instrumented parity tests. Run 46524380781 completed SUCCESS: actual Android API35, PAGE_SIZE=16384, install/launch, all native ELF/ZIP checks, original verified GEC model input artifact, instrumentation OK (1 test) asserting five exact tokenizer and output pairs, cancellation and repeated generation. Artifact 15430210056. No claim of full Unicode parity, ASR/TTS completion or integrated teaching loop.

## Remaining gates
{"PASS":7,"FAIL":3,"PARTIAL":17,"NOT TESTED":2,"UNVERIFIED":3,"BLOCKED":1}. R09 BLOCKED -> PASS for narrow actual Android inference; AI07 BLOCKED -> PARTIAL. Prior six PASS retained. Independent teacher/educational conditions unchanged. No physical S23 connection. No authorized protected-secret write interface; local container/Python return ClientError, Heavy Executor not connected. Standard hosted public GitHub Actions only; no new paid resources initiated. No Gradle wrapper added; pinned Gradle 8.9 used.

All details and hashes: evidence.json. All original 33 gates: acceptance-33.csv. No exam or course content changed. Owner procedure: QA branch docs/QA_SIGNING_SETUP.md.
