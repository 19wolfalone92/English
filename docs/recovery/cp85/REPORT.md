# Wolfie English CP85 engineering report

Release 1.0.0: **NO GO**. FEATURE/CONTENT FREEZE active. No merge PR5. No paid resources initiated.

## Qualified candidate
Commit 0ddb15b089591da6fccac903d6fd34da62206097; run 46588388424/job 142439811260 success; ARM64 artifact 15457983446, SHA256 aba8a1d2bc21570e83ba3fca7e611dd313316b97cde926101d09695d4e63f492, 362977322 bytes. Universal artifact 15458324154, SHA256 c7406368af74e46061c82116fe83aaaa94b2d717300a8c887ceaa6b2f4571c18. Independent audit run 46590350406 success. ARM64 and universal debug certificates DIFFER; no update guarantee. ARM64 static ZIP/ELF/CRC and asset checks only; actual runtime on universal x86_64 Android35 with PAGE_SIZE=16384. All four engines actually executed in installed application, not one fully automatic dialogue. Speech pack 721 files, inner archive hash f5788e7d4d3a364e0181e404bf2e3013207dc62308cdb7cec18e279d92414235. Qwen original GGUF separate.

## Native integration
CP84 conflict was duplicate lib/x86/libonnxruntime.so. CP85 supported-ABI AAR filtering retained statically linked Sherpa JNI and Microsoft ORT for GEC, no pickFirst. First preflight assertion failed; corrected and verified. Full UI voice test run46589189705 failed with repeated null selector and MemoryInfra SIGTRAP. Cause linkage not proven. Repair commit 733d6f28203c7033ada4eb58f3f38ac7901004e2, run 46590803349 status in_progress, conclusion null. No full-cycle PASS claimed. Memory snapshots do not establish leak-free lifecycle.

## Educational and speech evidence
Original teacher exam 10/12 strict vs 9/12 CP84; six open ungraded. Retrieval 12/12 original,19/20 novel; selector19/20. Clean GEC 38/40 unchanged,2 changed,0 execution errors; not expert FPR. CoEdIT original weak result preserved. ASR 12 human speakers,28 original/derived audio trials,13/253 clean word errors; WER5.14%; physical mic/learner accent/phonetic assessment not tested. Piper actual dynamic waveform in installed app; prior US/GB isolated PASS retained; independent pronunciation review absent.

## Owner and reproducibility
QA source e43be1589d4f85767043520054bec7d776aa6193; owner protected signing and two independent tested backups absent; no permanent signing performed. Frozen audio restoration still uses a previous Actions artifact; archive evidence saved, durable fully independent reproducible build not established. Physical device inaccessible; no user progress migration or thermal/battery tests. Independent CEFR, pedagogy and RZA review absent.

## Matrix
All 33 original IDs retained, original columns unchanged. Seven PASS,17 PARTIAL,3 FAIL,2 NOT TESTED,3 UNVERIFIED,1 BLOCKED. No new gate fully closed. Historical verbatim thresholds not all recovered; do not invent substitutes. See acceptance-33.csv and evidence.json.
