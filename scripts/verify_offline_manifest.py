#!/usr/bin/env python3
"""Check permissions of the final merged binary APK, not the source manifest."""
import os
from pathlib import Path
import re
import subprocess
import sys

FORBIDDEN = {"android.permission.INTERNET", "android.permission.ACCESS_NETWORK_STATE"}

def verify(apk):
    aapt = Path(os.environ["ANDROID_HOME"]) / "build-tools/35.0.0/aapt"
    result = subprocess.run([str(aapt), "dump", "permissions", apk], check=True,
                            capture_output=True, text=True)
    print(result.stdout, end="")
    if not re.search(r"(?m)^package:", result.stdout):
        raise RuntimeError("aapt did not identify APK package")
    permissions = set(re.findall(r"(?m)^uses-permission(?:-sdk-\d+)?:\s*name='([^']+)'", result.stdout))
    if "android.permission.RECORD_AUDIO" not in permissions:
        raise RuntimeError("RECORD_AUDIO absent or permission dump unrecognized")
    found = permissions & FORBIDDEN
    if found:
        raise RuntimeError("offline permission policy violated: " + ", ".join(sorted(found)))
    print("OFFLINE_PERMISSION_GATE PASS:", apk)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: verify_offline_manifest.py APK [APK ...]")
    for apk in sys.argv[1:]:
        verify(apk)
