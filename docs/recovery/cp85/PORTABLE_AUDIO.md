# CP85 portable audio recovery — VERIFIED
Original frozen source: cbf1242f448292ead63fd69d0b4ad7819e6d0319.
Portable archive creation and independent restore: workflow 46607042032, job 142502338493, artifact 15466681192.
Permanent Library: /Wolfie English/Engineering/CP85/CP85-portable-frozen-audio.zip
Library file ID: libfile_9219fadb6bb8819192371bcd7c7679d0
Outer ZIP SHA-256 (GitHub original): e3ccea74f7eda951fb629129182b431164471dcbb999bbf8be5fc54f0e2415be
Inner frozen-audio-v1.zip SHA-256: d5295b8c044b84ae27da0a544d31caf9ead5b35355e6de01a0f36ab63f886fec
Manifest SHA-256: 189379e3536153a52282a484262ba0e47f04e635a32212386b7a71c488f2f915
Inventory: 1227 total files, including 1217 MP3 and 10 metadata files; no synthesis or curriculum changes.
The inner ZIP size is 272316218 bytes. The independent clean restore ran after deleting the original APK and its downloaded ZIP; all original paths and SHA-256 values were checked.

## Recovery without GitHub Actions artifact access
Obtain the permanent archive from the owner's Library; keep the outer ZIP and its pinned digest. Extract the four packaged files (audio archive, manifest, pins, verification). Use Python 3.12+ and the exact recovery script at commit 14d81ba80166c1023708ecf57f8b58112508ec6d (scripts/cp85_restore_audio_pack.py).
Run from the target source checkout, setting the two extracted file paths:

```bash
python3 /path/to/cp85_restore_audio_pack.py restore \
  --archive /path/to/frozen-audio-v1.zip \
  --manifest /path/to/manifest.json \
  --archive-sha256 d5295b8c044b84ae27da0a544d31caf9ead5b35355e6de01a0f36ab63f886fec \
  --manifest-sha256 189379e3536153a52282a484262ba0e47f04e635a32212386b7a71c488f2f915 \
  --assets app/src/main/assets
```
The script rejects a different existing asset without overwriting it, unexpected ZIP entries, and wrong SHA-256. It stages all members before publishing, verifies every member, and verifies all installed files again. If interrupted during publication, rerun with the same trusted archive; existing exact files are accepted. This is an engineering recovery tool, not runtime model activation.
The automatic GitHub CI still downloads the previous artifact; the verified local restore route now provides independent durability. Permanent signing and physical-device qualification remain open.
