set -euo pipefail
cd ios/MeridianAchi
cp ../M2/Design.swift Sources/MeridianAchi.swift
device=$(xcrun simctl list devices available -j | python3 -c 'import json,sys; print(next(d["udid"] for k,ds in sorted(json.load(sys.stdin)["devices"].items(),reverse=True) if "iOS-" in k for d in ds if d["name"].startswith("iPhone")))')
xcrun simctl boot "$device" || true
xcodebuild -project MeridianAchi.xcodeproj -scheme MeridianAchi -configuration Debug -derivedDataPath "$RUNNER_TEMP/preview" -destination "platform=iOS Simulator,id=$device" CODE_SIGNING_ALLOWED=NO build > "$RUNNER_TEMP/build.txt" || { grep 'error:' "$RUNNER_TEMP/build.txt"; exit 1; }
xcrun simctl bootstatus "$device" -b
xcrun simctl install "$device" "$RUNNER_TEMP/preview/Build/Products/Debug-iphonesimulator/MeridianAchi.app"
xcrun simctl status_bar "$device" override --time "9:41" --batteryState charged --batteryLevel 100 || true
for screen in 0 1 2 3; do
  SIMCTL_CHILD_STYLE="$STYLE" SIMCTL_CHILD_PAGE="$screen" xcrun simctl launch --terminate-running-process "$device" at.meridianachi.mobile
  sleep 7
  xcrun simctl io "$device" screenshot "$RUNNER_TEMP/$screen.png"
  sips -s format jpeg -s formatOptions 87 --resampleWidth 750 "$RUNNER_TEMP/$screen.png" --out "$RUNNER_TEMP/$screen.jpg"
  python3 - "$screen" "$RUNNER_TEMP/$screen.jpg" <<'PY'
import sys,base64
b=base64.b64encode(open(sys.argv[2],"rb").read()).decode()
for i in range(0,len(b),1600):print("SIMFRAME_"+sys.argv[1]+"_"+b[i:i+1600])
PY
done
