#!/bin/bash
set -euo pipefail
app="${1:?Pfad zum unsignierten iPhone-Build erforderlich}"
plutil -lint -- "$app/Info.plist" "$app/PrivacyInfo.xcprivacy"
test -s "$app/Catalog.js"
test -s "$app/Assets.car"
python3 -I - "$app" <<'PY'
import os,plistlib,sys
app=sys.argv[1]
with open(os.path.join(app,'Info.plist'),'rb') as f: p=plistlib.load(f)
assert p['CFBundleIdentifier']=='at.meridianachi.mobile'
assert 'iPhoneOS' in p['CFBundleSupportedPlatforms']
assert 1 in p['UIDeviceFamily']
assert p['CFBundleVersion'] and p['CFBundleShortVersionString']
assert not p.get('UIBackgroundModes')
assert os.path.isfile(os.path.join(app,p['CFBundleExecutable']))
assert not os.path.exists(os.path.join(app,'_CodeSignature'))
with open(os.path.join(app,'PrivacyInfo.xcprivacy'),'rb') as f:
    assert plistlib.load(f)['NSPrivacyTracking'] is False
assert p.get('NSFaceIDUsageDescription','').strip()
assert p.get('CFBundleIcons',{}).get('CFBundlePrimaryIcon')
assert not os.path.exists(os.path.join(app,'embedded.mobileprovision'))
print('TEST iPhone bundle passed',p['CFBundleIdentifier'],p['CFBundleShortVersionString'],p['CFBundleVersion'])
PY
