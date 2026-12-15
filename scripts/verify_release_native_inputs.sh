#!/usr/bin/env bash
# Restore the previously qualified build inputs, not a floating library version.
# Historical provenance: run 46608369334, job 142506875397.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ANDROID_HOME:?SDK required}"
: "${GH_TOKEN:?GitHub Actions read token required}"
: "${GITHUB_API_URL:?}"
: "${GITHUB_REPOSITORY:?}"
test "$GITHUB_REPOSITORY" = "19wolfalone92/English"
mkdir -p app/libs native-evidence speech-pack
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
curl --fail --silent --show-error --location --retry 2 https://github.com/k2-fsa/sherpa-onnx/releases/download/v1.12.20/sherpa-onnx-static-link-onnxruntime-1.12.20.aar -o "$work/sherpa-original.aar"
printf '%s  %s\n' c8a88a8390ea699b24c49a31c56e8b2e3515c5cd5a2a49f8555a3b3fd68d253a "$work/sherpa-original.aar" | sha256sum -c
python3 scripts/cp85_isolate_sherpa.py "$work/sherpa-original.aar" app/libs/sherpa-onnx.aar native-evidence/sherpa-linkage.json
sha256sum app/libs/sherpa-onnx.aar | tee native-evidence/sherpa-transformed.sha256
# Reuse the original build evidence and model pack rather than regenerate them.
fetch_artifact() {
  local id="$1" digest="$2" dest="$3"
  curl --fail --silent --show-error --location --retry 2 -H "Authorization: Bearer $GH_TOKEN" "$GITHUB_API_URL/repos/$GITHUB_REPOSITORY/actions/artifacts/$id/zip" -o "$dest"
  printf '%s  %s\n' "$digest" "$dest" | sha256sum -c
}
fetch_artifact 15466524677 a3ef4c82da1ddf78b3722650b51aa6169f15179a5fba376f9ad174edc636aa7b "$work/build-evidence.zip"
fetch_artifact 15465879306 cfc17dd656b402776a982954ea1079bbf025bd3af409b4992845698cefb8b9d8 "$work/speech-pack.zip"
python3 - "$work" <<'PY'
import hashlib,json,pathlib,shutil,sys,zipfile
root=pathlib.Path(sys.argv[1])
def unique(z,name):
    matches=[p for p in z.namelist() if pathlib.PurePosixPath(p).name==name]
    assert len(matches)==1,(name,matches)
    return matches[0]
with zipfile.ZipFile(root/'build-evidence.zip') as z:
    assert z.testzip() is None
    lock=z.read(unique(z,'tokenizer-Cargo.lock'))
    assert b'name = "wolfie-tokenizer"' in lock
    pathlib.Path('native-tokenizer/Cargo.lock').write_bytes(lock)
with zipfile.ZipFile(root/'speech-pack.zip') as z:
    assert z.testzip() is None
    manifest=z.read(unique(z,'manifest.json'))
    with z.open(unique(z,'speech-models-v1.zip')) as f,open('speech-pack/speech-models-v1.zip','wb') as out:
        shutil.copyfileobj(f,out)
p=pathlib.Path('speech-pack/speech-models-v1.zip')
with p.open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()=='f5788e7d4d3a364e0181e404bf2e3013207dc62308cdb7cec18e279d92414235'
doc=json.loads(manifest)
assert doc['version']==1 and len(doc['files'])==721
assert sum(r['bytes'] for r in doc['files'])==266355992
with zipfile.ZipFile(p) as z:
    names=[r['path'] for r in doc['files']]
    assert len(set(names))==len(names) and sorted(z.namelist())==sorted(names)
    for r in doc['files']:
        assert z.getinfo(r['path']).file_size==r['bytes']
        with z.open(r['path']) as f: assert hashlib.file_digest(f,'sha256').hexdigest()==r['sha256']
pathlib.Path('app/src/main/assets/speech-model-manifest.json').write_bytes(manifest)
pathlib.Path('speech-pack/manifest.json').write_bytes(manifest)
print('Original speech pack: 721/721 bytes and SHA-256 verified')
PY
sha256sum speech-pack/speech-models-v1.zip | tee speech-pack/archive.sha256
set -euo pipefail
mkdir -p native-evidence
rustup toolchain install 1.94.0 --profile minimal
rustup target add --toolchain 1.94.0 aarch64-linux-android x86_64-linux-android
ndk="$ANDROID_HOME/ndk/27.2.12479018/toolchains/llvm/prebuilt/linux-x86_64/bin"
export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$ndk/aarch64-linux-android24-clang"
export CARGO_TARGET_X86_64_LINUX_ANDROID_LINKER="$ndk/x86_64-linux-android24-clang"
export RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384"
cd native-tokenizer
test -s Cargo.lock
cp Cargo.lock ../native-evidence/tokenizer-Cargo.lock
for pair in aarch64-linux-android:arm64-v8a x86_64-linux-android:x86_64; do
  target="${pair%:*}"; abi="${pair#*:}"
  cargo +1.94.0 build --release --locked --target "$target"
  mkdir -p "../app/src/gec/jniLibs/$abi"
  cp "target/$target/release/libwolfie_tokenizer.so" "../app/src/gec/jniLibs/$abi/"
done
cd ..
set -euo pipefail
mkdir -p gec-models
base=https://huggingface.co/visheratin/t5-efficient-tiny-grammar-correction/resolve/a98f126664317cf2e68d33234c7072fdd6b289f3
for n in encoder_model_quant.onnx init_decoder_quant.onnx tokenizer.json; do curl --fail --silent --show-error --location --retry 2 "$base/$n" -o "gec-models/$n"; done
set -euo pipefail
mkdir -p app/src/main/assets/gec app/src/androidTest/assets native-evidence
cd gec-models
printf '%s\n' 'ba0b3277cd0b956070d41d9fd57d36620171a4325e1a2a946afaee2354dd784d  encoder_model_quant.onnx' '472a1609d7cc004424826ed61dc99a59dc7ec07d9c43e9394fbeb3595734a596  init_decoder_quant.onnx' 'd7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335  tokenizer.json' | sha256sum -c
cp encoder_model_quant.onnx init_decoder_quant.onnx tokenizer.json ../app/src/main/assets/gec/
cd ..
python3 -m pip install tokenizers==0.22.1
python3 - <<'PY'
import json
from tokenizers import Tokenizer
tok=Tokenizer.from_file('gec-models/tokenizer.json')
cases=["The students was ready for class.","I bought two books yesterday.","We has three small dogs.","  My friend walks to school.  ","I doesn't work on Sundays.","I don’t know.", "She’s here.", "He said “hello”.", "a\u00a0book", "a\u202fbook", "a\tbook", "a\nbook", "Price: 1,234.50.", "Café", "Cafe\u0301", "English и русский", "ＡＢＣ １２３", "Emoji 🙂 test", "He paid £10.50.", "The U.S.A. is large.", "a—b…c", "one   two", "The long sentence contains many separate words and punctuation; "*8]
rows=[dict(text=s,ids=tok.encode(s).ids) for s in cases]
assert all(1<len(r['ids'])<=256 for r in rows)
open('app/src/androidTest/assets/gec-parity.json','w').write(json.dumps(rows,ensure_ascii=False))
open('native-evidence/gec-parity.json','w').write(json.dumps(rows,ensure_ascii=False))
PY
