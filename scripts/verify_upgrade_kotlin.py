"""Verify the independently built migration test APK carries its Kotlin runtime."""
import os, re, subprocess, sys, tempfile, zipfile
from pathlib import Path
assert len(sys.argv) == 4
tool = Path(os.environ["ANDROID_HOME"]) / "build-tools/35.0.0/dexdump"
def count(path):
    hits = 0
    with zipfile.ZipFile(path) as apk, tempfile.TemporaryDirectory() as tmp:
        dex = [name for name in apk.namelist() if re.fullmatch(r"classes(?:[0-9]+)?\.dex", name)]
        assert dex, path
        for name in dex:
            f = Path(tmp) / name
            f.write_bytes(apk.read(name))
            output = subprocess.check_output([str(tool), str(f)], text=True, errors="replace")
            hits += len(re.findall(r"Class descriptor\s*:\s*'Lkotlin/jvm/internal/Intrinsics;'", output))
    return hits
old, new, harness = [count(path) for path in sys.argv[1:]]
print(f"Intrinsics definitions: original={old}, candidate={new}, independent harness={harness}")
assert harness == 1, "Migration harness must independently include exactly one Intrinsics definition"
assert new == 1, "Current APK must contain Kotlin Runtime"
