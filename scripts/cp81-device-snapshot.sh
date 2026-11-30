#!/usr/bin/env bash
# Read-only diagnostic snapshot of one authorized connected Android phone.
# Run on Termux with android-tools or any trusted host with adb.
set -euo pipefail
umask 077
package=com.wolfie.english.qa
out="${1:-wolfie-device-$(date -u +%Y%m%dT%H%M%SZ).txt}"
test ! -e "$out"
test "$(adb devices | awk 'NR>1 && $2=="device" {n++} END {print n+0}')" -eq 1 || { echo "Connect exactly one authorized device."; exit 1; }
{
  printf 'UTC: '; date -u +%FT%TZ
  for prop in ro.product.manufacturer ro.product.model ro.build.version.release ro.build.version.sdk ro.product.cpu.abilist; do
    printf '%s: ' "$prop"; adb shell getprop "$prop"
  done
  printf 'PAGE_SIZE: '; adb shell getconf PAGE_SIZE
  adb shell pm path "$package" || { echo "QA package not installed; no test performed."; exit 1; }
  adb shell dumpsys package "$package" | grep -E 'versionCode=|versionName=|firstInstallTime=|lastUpdateTime=' || true
  adb shell dumpsys meminfo "$package" | grep -E 'TOTAL PSS|TOTAL RSS|TOTAL[[:space:]]|Java Heap|Native Heap' || true
  adb shell dumpsys battery | grep -E 'level:|temperature:|status:|health:' || true
  adb shell cat /proc/meminfo | grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' || true
  printf 'Package processes: '; adb shell pidof "$package" || true
  echo "Snapshot only. Does not certify inference, long sessions, ANR, battery consumption or updates."
} > "$out"
sha256sum "$out"
echo "Report: $out"
