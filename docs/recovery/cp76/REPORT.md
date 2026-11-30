# Wolfie English — CP76-WIP

Date: 2026-11-30. PARTIAL / HOLD. Release 1.0.0: NO GO.

## Verified recovery
- All 42 registered Library artifact identifiers and 9 WIP identifiers present; 42 recorded artifact sizes sum to 2,422,271,519 bytes. Independent raw binary rehash of all 42 was not possible because the current local executor returns ClientError.
- 9 WIP blobs verified against saved SHA-256 text digests with original terminal LF; Git blob readback matched. CMake: Git blob 91dca6f22a5365a1bb66c4ae2ba17b62e4b78b59, SHA-256 8c1b43df7fdb84f10d50b877e15dd14ea1f562a2f3d6497a3819dcb4a0192e97. Lab request 066d1be6-2a5d-4c30-8d5b-b7d7f62eccbf.
- Exact original 343-file Git tree 6521bb794ee2a5f02270a51015181b530dab0a9a reconstructed using 239/239 patch postimages. Strict preimage/context/postimage checks; no failed patch. Recovery commit 793f01d0a14ee23444672028644f06cd36845ec1 uses exact tree, not original local history (original local commit feaf8fa87aa308ebce9326c3fc8ae0f6b11d8930 was absent remotely).
- Eight WIP source blobs integrated without substitutions; 344-file candidate eedac931106f4f6b09884e5d504913f0817e44d2, commit 48661346a4ca8f047b2160690b669e2ff1a9a6be. Ninth JSONL is evidence only.
- Candidate branch feature/wolfie-cp74-recovery-20261130. Browser smoke fixed for actual authored 24-question v3 forms at ce8f5a87e3c24ec9807cd46196c6147a26609d3d; Android instrumented suite's two obsolete 2/8 checks corrected at 64964b2ff3acc9908956f22a4d55860f773cb4a0. Current candidate tree 76c827337bfeefdb23a4f1bcb9b1f71f9d3c01e1. No modification of curriculum or production UI in these two corrections.
- PR #5 remained open at 402b3f925bb875b533e4e2db7977a1f2ed437a57 during recovery; no merge. Separate branches chosen to isolate recovery and qualification.

## CI observations
| Run | Observed outcome |
|---|---|
| 46507133012 | FAIL: old browser diagnostic expected 8, not actual 24 questions |
| 46507133250 | FAIL: five API 33–37 instrumentation jobs, stale diagnostic assertion; actual Android build and device execution reached |
| 46508397123 | PASS: QA merged manifests and fail-closed signing configuration, evidence artifact 15421996017 |
| 46509204984 | In progress, browser test correction |
| 46510161381 | In progress, latest full build |
| 46510161048 | In progress, latest API33–37 rerun |
| 46509467877 | Research APK compiled, structural native checks PASS, actual 16 KiB runtime/launch step in progress at observation |

API33/36/37 original logs independently show AssertionError on text includes('2/8'). No claim of passing corrected test until rerun completes.

## 16 KiB and real inference
Native research branch recovery/wolfie-native-16k-cp75-20261130, ff22b0ebe01229c96f73e76bb053aa4f1ea4c829. Hosted toolchain compiled actual product native sources. Fail-fast packaged native ELF verifier, zipalign -c -P 16 and official apksigner all succeeded in 46509467877. Genuine x86_64 16 KiB image resolved. Runtime launch, model digest validation, Java/JNI generation, cancellation and raw outputs not yet confirmed at the observation. Research APK deliberately omits generated curriculum audio; it is not a distributable product. Full candidate binary checks remain open.

## Permanent QA signing
QA branch recovery/wolfie-qa-signing-cp75-20261130 at a0f81102d715ffe6c309561f9fdc3b0f1ad64c38. Version Name 0.10.13-qa / Version Code 39 inherited from candidate. Independent com.wolfie.english.qa, non-debuggable, separate signing config, fail-closed missing owner key and native source. Actual merged manifests verified for main, preview and QA. Protected owner key provisioning, backup and recovery verification, actual signed QA build, certificate fingerprint, APK SHA-256, installation and upgrade not yet available. No key created by recovery operations, no secret exposure. Existing device suite contains disposable test-only signing for its isolated upgrade experiment, not a QA owner key. No user-data migration or uninstall performed. The authorized permanent QA workflow requires protected key provisioning and backup attestation; do not use a temporary key as permanent identity.

## Acceptance
All 33 canonical IDs retained, original definitions and provenance retained; where original verbatim numerical thresholds were not recovered the previous formal provenance limitation remains. PASS 6, FAIL 4, PARTIAL 15, NOT TESTED 2, UNVERIFIED 3, BLOCKED 3. R04 changed to PASS, R10 to PARTIAL. QA manifest and native research structural success do not alone pass the release criteria. Educational expert, learner and independent evaluation remain outstanding.

## Limits
Current local container/Python return ClientError, despite another chat's positive probe. Official GitHub connector can write; EG GitHub remains READ_ONLY. Heavy Executor NOT_CONNECTED. No callable protected secret write or signing executor available. Standard public GitHub hosted runners only; no new paid resources initiated. FEATURE FREEZE and CONTENT FREEZE maintained. No production release or merge. Artifact 15421996017 ZIP reported SHA-256 0195d83e642564993eb73c87c0e48470a2fc71ffe8ff70e07bc0db8a73d19836 (not APK digest). See acceptance-33.csv and evidence.json. This document records observed CI states, not eventual outcomes.
