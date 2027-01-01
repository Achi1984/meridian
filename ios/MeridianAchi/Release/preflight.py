"""Offline repository checks. No signing, App Store contact or provisioning."""
from pathlib import Path
import hashlib, json, plistlib, re, struct, xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
def check(ok, label):
    if not ok:
        raise ValueError(label)
    print("OK", label)

def run():
    x = root / 'MeridianAchi.xcodeproj'
    project = (x/'project.pbxproj').read_text()
    scheme = ET.parse(x/'xcshareddata/xcschemes/MeridianAchi.xcscheme')
    check(scheme.find('ArchiveAction').get('buildConfiguration')=='Release','Archive Release')
    check(any(t.get('skipped')=='NO' and t.find('BuildableReference').get('BlueprintName')=='MeridianAchiTests'
              for t in scheme.findall('.//TestableReference')), 'Test target')
    for ref in scheme.findall('.//BuildableReference'):
        check(ref.get('BlueprintIdentifier') in project,ref.get('BuildableName'))
    check(project.count('PRODUCT_BUNDLE_IDENTIFIER = "at.meridianachi.mobile";')==2,'App ID')
    check(project.count('TARGETED_DEVICE_FAMILY = "1";')>=2,'iPhone')
    check(project.count('INFOPLIST_KEY_NSFaceIDUsageDescription')==2,'Face ID')
    check('UIBackgroundModes' not in project and 'CODE_SIGN_ENTITLEMENTS' not in project,'No background capability in project settings')
    for file in sorted((root/'Sources').iterdir()):
        if file.suffix in ('.swift','.js','.xcprivacy'):
            check('path = "Sources/'+file.name+'";' in project,file.name)
    privacy = plistlib.loads((root/'Sources/PrivacyInfo.xcprivacy').read_bytes())
    check(privacy['NSPrivacyTracking'] is False and not privacy['NSPrivacyTrackingDomains'],'Privacy tracking flags')
    check(any(r['NSPrivacyAccessedAPIType'].endswith('UserDefaults') and r['NSPrivacyAccessedAPITypeReasons']
              for r in privacy['NSPrivacyAccessedAPITypes']),'UserDefaults reason present')
    base = root/'Assets.xcassets/AppIcon.appiconset'
    item = next(i for i in json.loads((base/'Contents.json').read_text())['images'] if i['size']=='1024x1024')
    png = (base/item['filename']).read_bytes()
    check(png[:8]==bytes.fromhex('89504e470d0a1a0a') and struct.unpack('>IIBB',png[16:26])==(1024,1024,8,2),'RGB icon header')
    files = [p for d in ['Sources','Tests','Release','Assets.xcassets','MeridianAchi.xcodeproj']
             for p in (root/d).rglob('*') if p.is_file() and p.suffix in
             ('.swift','.png','.json','.xcprivacy','.js','.pbxproj','.xcscheme','.sh','.py','.cjs')]
    for p in sorted(files):
        print(hashlib.sha256(p.read_bytes()).hexdigest(),p.relative_to(root))
    print("OPEN: Xcode, physical device, privacy review, signature, build availability and TestFlight")
if __name__=='__main__':
    run()
