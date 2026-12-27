import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';

const checks = [];
const textExtensions = new Set([
  '.entitlements', '.json', '.md', '.pbxproj', '.plist', '.sh', '.strings',
  '.swift', '.txt', '.xcconfig', '.xcscheme', '.xml', '.yaml', '.yml'
]);
const secretAssignment = /\b(?:api[_-]?key|client[_-]?secret|secret(?:[_-]?key)?|access[_-]?token|private[_-]?key)\s*[:=]\s*["']?([A-Za-z0-9_+/=-]{16,})/gi;
const privateKeyBlock = /-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----/i;
const knownSecret = /\b(?:AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|gh[pousr]_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,})\b/;

function record(name, passed, detail = '') {
  checks.push({name, passed, detail});
}

function isPlaceholder(value) {
  return /^(?:\$\(|(?:your|replace|changeme|placeholder|example|dummy|todo|none|nil|test)(?:[_-]|\b))/i.test(value);
}

function readText(root, relativePath) {
  try {
    const fullPath = path.join(root, relativePath);
    if (!fs.lstatSync(fullPath).isFile()) return null;
    return fs.readFileSync(fullPath, 'utf8');
  } catch {
    return null;
  }
}

function walk(root, current = '') {
  const files = [];
  let entries;
  try {
    entries = fs.readdirSync(path.join(root, current), {withFileTypes: true});
  } catch {
    record('Project files are readable', false, current || '.');
    return files;
  }

  for (const entry of entries) {
    const relativePath = path.join(current, entry.name);
    if (entry.isSymbolicLink()) {
      record('Project contains no uninspected symbolic links', false, relativePath);
    } else if (entry.isDirectory()) {
      files.push(...walk(root, relativePath));
    } else if (entry.isFile()) {
      files.push(relativePath);
    }
  }
  return files;
}

function main() {
  if (new Date().getUTCFullYear() >= 2027) {
    console.error('Blocked: this offline check is not permitted in 2027 or later.');
    return 2;
  }

  const args = process.argv.slice(2);
  if (args.length !== 1) {
    console.error('Usage: node ios/qa/native-project-check.mjs <MeridianAchi-project-directory>');
    return 2;
  }

  const projectRoot = path.resolve(args[0]);
  try {
    if (!fs.lstatSync(projectRoot).isDirectory()) throw new Error('not a directory');
  } catch {
    console.error('Project path must point to an existing directory.');
    return 2;
  }

  const requiredDirectories = [
    'MeridianAchi.xcodeproj',
    'MeridianAchi.xcodeproj/xcshareddata/xcschemes',
    'Assets.xcassets/AppIcon.appiconset',
    'Sources'
  ];
  for (const relativePath of requiredDirectories) {
    let isDirectory = false;
    try {
      isDirectory = fs.lstatSync(path.join(projectRoot, relativePath)).isDirectory();
    } catch {
      isDirectory = false;
    }
    record(`Directory exists: ${relativePath}`, isDirectory);
  }

  const projectFile = 'MeridianAchi.xcodeproj/project.pbxproj';
  const schemeFile = 'MeridianAchi.xcodeproj/xcshareddata/xcschemes/MeridianAchi.xcscheme';
  const iconManifest = 'Assets.xcassets/AppIcon.appiconset/Contents.json';
  const projectText = readText(projectRoot, projectFile);
  const schemeText = readText(projectRoot, schemeFile);
  const manifestText = readText(projectRoot, iconManifest);
  record('Xcode project file exists', projectText !== null, projectFile);
  record('Shared MeridianAchi scheme exists', schemeText !== null, schemeFile);

  if (schemeText !== null) {
    record('Scheme names the MeridianAchi app target',
      /<Scheme\b/.test(schemeText) &&
      /BlueprintName="MeridianAchi"/.test(schemeText) &&
      /BuildableName="MeridianAchi\.app"/.test(schemeText),
      schemeFile);
  }

  const iconDirectory = path.join(projectRoot, 'Assets.xcassets/AppIcon.appiconset');
  let iconEntries = [];
  if (manifestText !== null) {
    try {
      const manifest = JSON.parse(manifestText);
      iconEntries = Array.isArray(manifest.images) ? manifest.images : [];
      record('AppIcon manifest has named image entries',
        iconEntries.some(image => typeof image?.filename === 'string' && image.filename.length > 0),
        iconManifest);
      for (const image of iconEntries) {
        if (typeof image?.filename !== 'string' || image.filename.length === 0) continue;
        const imagePath = path.resolve(iconDirectory, image.filename);
        const relativeImagePath = path.relative(iconDirectory, imagePath);
        let exists = false;
        if (relativeImagePath && !relativeImagePath.startsWith(`..${path.sep}`) && !path.isAbsolute(relativeImagePath)) {
          try {
            exists = fs.lstatSync(imagePath).isFile();
          } catch {
            exists = false;
          }
        }
        record(`AppIcon image exists: ${image.filename}`, exists, iconManifest);
      }
    } catch {
      record('AppIcon manifest is valid JSON', false, iconManifest);
    }
  } else {
    record('AppIcon manifest exists', false, iconManifest);
  }

  const projectFiles = walk(projectRoot);
  const swiftFiles = projectFiles.filter(file => file.startsWith(`Sources${path.sep}`) && file.endsWith('.swift'));
  const swiftContents = swiftFiles.map(file => readText(projectRoot, file) ?? '');
  record('Sources contains Swift files', swiftFiles.length > 0, 'Sources/');
  record('Sources imports SwiftUI', swiftContents.some(text => /^\s*import\s+SwiftUI\b/m.test(text)), 'Sources/');
  record('Sources imports Swift Charts', swiftContents.some(text => /^\s*import\s+Charts\b/m.test(text)), 'Sources/');

  let webViewReference = false;
  let secretReference = false;
  const teamAssignments = [];
  for (const relativePath of projectFiles) {
    if (!textExtensions.has(path.extname(relativePath))) continue;
    const text = readText(projectRoot, relativePath);
    if (text === null) continue;
    if (/\b(?:WKWebView|UIWebView)\b|\bimport\s+WebKit\b/.test(text)) webViewReference = true;
    if (privateKeyBlock.test(text) || knownSecret.test(text)) secretReference = true;
    for (const match of text.matchAll(secretAssignment)) {
      if (!isPlaceholder(match[1])) secretReference = true;
    }
    for (const match of text.matchAll(/\bDEVELOPMENT_TEAM(?:\[[^\]]+\])?\s*=\s*([^;\r\n]*);/g)) {
      const value = match[1].trim().replace(/^["']|["']$/g, '');
      if (value !== '' && value !== '$(inherited)' && !/^\$\([A-Za-z_][A-Za-z0-9_]*\)$/.test(value)) {
        teamAssignments.push(relativePath);
      }
    }
  }

  record('Project does not reference WebView or WebKit', !webViewReference);
  record('Project does not pin a development team', teamAssignments.length === 0, [...new Set(teamAssignments)].join(', '));
  record('Project text contains no detected keys or private keys', !secretReference);

  for (const check of checks) {
    console.log(`${check.passed ? 'PASS' : 'FAIL'} ${check.name}${check.detail ? ` — ${check.detail}` : ''}`);
  }
  const passed = checks.every(check => check.passed);
  console.log(`Local static checks: ${passed ? 'PASS' : 'FAIL'}`);
  console.log('This offline check does not build, sign, run, or establish release readiness.');
  return passed ? 0 : 1;
}

process.exitCode = main();
