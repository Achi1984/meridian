#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Darwin ]]; then echo "macOS mit Xcode erforderlich" >&2; exit 2; fi
xcodebuild -version
xcodebuild -list -project MeridianAchi.xcodeproj
args=(-project MeridianAchi.xcodeproj -scheme MeridianAchi -configuration Debug -derivedDataPath "${TMPDIR:-/tmp}/MeridianAchi-DD" CODE_SIGNING_ALLOWED=NO)
xcodebuild "${args[@]}" -destination 'generic/platform=iOS Simulator' build
device=$(xcrun simctl list devices available -j | python3 -c 'import json,sys; print(next((d["udid"] for k,ds in sorted(json.load(sys.stdin)["devices"].items(),reverse=True) if "iOS-" in k for d in ds if d["name"].startswith("iPhone")),""))')
[[ -n "$device" ]] || { echo "Kein iPhone-Simulator verfügbar"; exit 1; }
xcrun simctl bootstatus "$device" -b
app="${TMPDIR:-/tmp}/MeridianAchi-DD/Build/Products/Debug-iphonesimulator/MeridianAchi.app"
bundle=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Info.plist")
xcrun simctl install "$device" "$app"
xcrun simctl launch "$device" "$bundle"
sleep 4
xcrun simctl terminate "$device" "$bundle"
echo "TEST Simulator launch passed"
xcodebuild "${args[@]}" -destination "platform=iOS Simulator,id=$device" -parallel-testing-enabled NO test
xcodebuild -project MeridianAchi.xcodeproj -scheme MeridianAchi -configuration Release -destination 'generic/platform=iOS' CODE_SIGNING_ALLOWED=NO build
