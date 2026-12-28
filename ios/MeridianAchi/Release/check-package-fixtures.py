"""Exercise the unsigned package checker with synthetic bundle contents."""
from pathlib import Path
import plistlib, subprocess, tempfile, shutil
release = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    for name in ('Assets.car', 'Catalog.js', 'App'):
        (p/name).write_text('fixture')
    shutil.copy(release.parent/'Sources/PrivacyInfo.xcprivacy', p)
    obj = dict(CFBundleIdentifier='at.meridianachi.mobile', CFBundleSupportedPlatforms=['iPhoneOS'],
               UIDeviceFamily=[1], CFBundleVersion='1', CFBundleShortVersionString='1.0',
               CFBundleExecutable='App', NSFaceIDUsageDescription='fixture',
               CFBundleIcons={'CFBundlePrimaryIcon':{'key':1}})
    for edit in [{}, {'UIBackgroundModes':['fetch']}, {'CFBundleIdentifier':'wrong'},
                 {'NSFaceIDUsageDescription':''}, {'CFBundleSupportedPlatforms':['iPhoneSimulator']},
                 {'UIDeviceFamily':[2]}, {'CFBundleExecutable':'missing'}]:
        (p/'Info.plist').write_bytes(plistlib.dumps({**obj, **edit}))
        r = subprocess.run(['bash', str(release/'check-iphone.sh'), d], capture_output=True)
        if bool(r.returncode) != bool(edit):
            raise RuntimeError((edit, r.stdout, r.stderr))
print('Seven synthetic package checks passed')
