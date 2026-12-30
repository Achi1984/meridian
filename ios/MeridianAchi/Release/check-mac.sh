#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Darwin ]]; then echo "macOS mit Xcode erforderlich" >&2; exit 2; fi
out=$(mktemp -d "${TMPDIR:-/tmp}/MeridianAchi-check.XXXXXX")
echo "Abnahmeprotokoll in $out"
node Release/check-dashboard.cjs
python3 Release/preflight.py | tee "$out/preflight.txt"
xcodebuild -version | tee "$out/xcode.txt"
xcodebuild -list -project MeridianAchi.xcodeproj
args=(-project MeridianAchi.xcodeproj -scheme MeridianAchi -configuration Debug -derivedDataPath "$out/DD" CODE_SIGNING_ALLOWED=NO)
pair=$(xcrun simctl list devices available -j | python3 -c '
import json,sys,re
options=[]
for runtime,devices in json.load(sys.stdin)["devices"].items():
    version=re.search(r"\.iOS-(\d+(?:-\d+)*)$",runtime)
    if not version: continue
    v=tuple(map(int,version[1].split("-")))
    for d in devices:
        if v[0]>=17 and d["name"].startswith("iPhone") and d.get("deviceTypeIdentifier"):
            options.append((v,runtime,d["deviceTypeIdentifier"]))
if not options: sys.exit("Kein iPhone-Simulator ab iOS 17 vorhanden")
print(*max(options)[1:])')
read -r runtime model <<< "$pair"
device=$(xcrun simctl create "Meridian-Offline-$$" "$model" "$runtime")
[[ -n "$device" ]] || { echo "Kein iPhone-Simulator verfügbar"; exit 1; }
cleanup() {
  if [[ -n "${bootpid:-}" ]]; then kill "$bootpid" 2>/dev/null || true; fi
  xcrun simctl shutdown "$device" >/dev/null 2>&1 || true
  xcrun simctl delete "$device"
}
trap cleanup EXIT
printf '%s\n' "$pair" > "$out/simulator.txt"
echo "Simulator boot and debug build started at $SECONDS s"
xcrun simctl bootstatus "$device" -b > "$out/boot.log" 2>&1 &
bootpid=$!
xcodebuild "${args[@]}" -destination 'generic/platform=iOS Simulator' build
bootrc=0
wait "$bootpid" || bootrc=$?
bootpid=""
tail -n 6 "$out/boot.log"
# A migration warning by itself did not prevent launch in the previous runs.
# Retry only simulator readiness, never an app failure or failed tests.
if [[ $bootrc -ne 0 ]] || ! xcrun simctl getenv "$device" HOME >/dev/null; then
  xcrun simctl shutdown "$device" || true
  xcrun simctl bootstatus "$device" -b
fi
echo "Simulator ready at $SECONDS s"
app="$out/DD/Build/Products/Debug-iphonesimulator/MeridianAchi.app"
bundle=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Info.plist")
xcrun simctl install "$device" "$app"
xcrun simctl launch "$device" "$bundle"
sleep 4
xcrun simctl io "$device" screenshot "$out/start.png"
xcrun simctl terminate "$device" "$bundle"
# Discard the smoke-test installation on this temporary simulator. XCTest
# installs a different host with the test bundle embedded in PlugIns.
xcrun simctl uninstall "$device" "$bundle"
echo "TEST Simulator launch passed"
xcodebuild "${args[@]}" -destination "platform=iOS Simulator,id=$device" -parallel-testing-enabled NO -resultBundlePath "$out/Tests.xcresult" test | tee "$out/tests.log"
grep -q "IPhoneBudgetAcceptance.*testBudgetRendering.*passed" "$out/tests.log"
grep -q "IPhoneBudgetAcceptance.*testOverlapRendering.*passed" "$out/tests.log"
grep -q "IPhoneBudgetAcceptance.*testLockedSessionClearsPaperRows.*passed" "$out/tests.log"
grep -q "IPhoneBudgetAcceptance.*testNativeMetricsRendering15.*passed" "$out/tests.log"
grep -q "PaperSnapshotTests.*testLocalStopImageRecognition.*passed" "$out/tests.log"
grep -q "PaperSnapshotTests.*testOvernightWealthChartRendering.*passed" "$out/tests.log"
grep -q "PaperSnapshotTests.*testPhaseCardRendering.*passed" "$out/tests.log"
grep -q "PaperSnapshotTests.*testStrategyOverviewRendering.*passed" "$out/tests.log"
grep -q "PaperSnapshotTests.*testRankCardRendering.*passed" "$out/tests.log"
grep -q "PaperSnapshotTests.*testExitComparisonRendering.*passed" "$out/tests.log"
grep -q "StrategyResilienceTests.*testExitComparisonAndLeaveOneOut.*passed" "$out/tests.log"
xcodebuild -project MeridianAchi.xcodeproj -scheme MeridianAchi -configuration Release -derivedDataPath "$out/DD" -destination 'generic/platform=iOS' CODE_SIGNING_ALLOWED=NO build
bash Release/check-iphone.sh "$out/DD/Build/Products/Release-iphoneos/MeridianAchi.app" | tee "$out/package.txt"
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  echo "Simulator, XCTest and iPhone package passed in $SECONDS s" >> "$GITHUB_STEP_SUMMARY"
fi
echo "Simulator and unsigned package checked. Device and TestFlight remain open."
