#!/bin/bash
set -euo pipefail
app="${1:?Pfad zum unsignierten iPhone-Build erforderlich}"
plutil -lint "$app/Info.plist" "$app/PrivacyInfo.xcprivacy"
test -s "$app/Catalog.js"
test -s "$app/Assets.car"
python3 - "$app" <<'PY'
import os,plistlib,sys
app=sys.argv[1]
with open(os.path.join(app,'Info.plist'),'rb') as f: p=plistlib.load(f)
assert p['CFBundleIdentifier']=='at.meridianachi.mobile'
assert 'iPhoneOS' in p['CFBundleSupportedPlatforms']
assert 1 in p['UIDeviceFamily']
assert p['CFBundleVersion'] and p['CFBundleShortVersionString']
assert p.get('NSFaceIDUsageDescription','').strip()
assert p.get('CFBundleIcons',{}).get('CFBundlePrimaryIcon')
assert not os.path.exists(os.path.join(app,'embedded.mobileprovision'))
print('TEST iPhone bundle passed',p['CFBundleIdentifier'],p['CFBundleShortVersionString'],p['CFBundleVersion'])
PY
