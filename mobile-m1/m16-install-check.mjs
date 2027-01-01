#!/usr/bin/env node
import {readFile, stat} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

function localFile(href, directory) {
  if (typeof href !== 'string' || !href.trim()) return null;
  try {
    const base = pathToFileURL(`${path.resolve(directory)}${path.sep}`);
    const url = new URL(href.trim().replaceAll('&amp;', '&'), base);
    if (url.protocol !== 'file:') return null;
    const filename = fileURLToPath(url);
    const relative = path.relative(path.resolve(directory), filename);
    if (!relative || relative === '..' || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative)) return null;
    return filename;
  } catch {
    return null;
  }
}

function attributes(tag) {
  const result = {};
  for (const match of tag.slice(5).matchAll(/([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) {
    result[match[1].toLowerCase()] = match[2] ?? match[3] ?? match[4] ?? '';
  }
  return result;
}

async function isFile(filename) {
  if (!filename) return false;
  try {
    const info = await stat(filename);
    return info.isFile() && info.size > 0;
  } catch {
    return false;
  }
}

export async function checkInstall(indexPath) {
  const failures = [];
  const fail = message => failures.push(message);
  let html;
  try {
    html = await readFile(indexPath, 'utf8');
  } catch (error) {
    return [`Cannot read index HTML: ${error.message}`];
  }

  const links = [...html.matchAll(/<link\b[^>]*>/gi)].map(([tag]) => attributes(tag));
  const manifestLink = links.find(link => (link.rel || '').toLowerCase().split(/\s+/).includes('manifest'));
  const manifestPath = localFile(manifestLink?.href, path.dirname(path.resolve(indexPath)));
  if (!manifestPath) fail('Manifest link must point to a local file within the index directory.');

  let manifest;
  if (manifestPath) {
    try {
      manifest = JSON.parse(await readFile(manifestPath, 'utf8'));
    } catch (error) {
      fail(`Cannot read local manifest JSON: ${error.message}`);
    }
  }
  if (manifest) {
    if (manifest.display !== 'standalone') fail('Manifest display must be "standalone".');
    if (manifest.scope !== './') fail('Manifest scope must be "./".');
    const icon = Array.isArray(manifest.icons) && manifest.icons.find(entry =>
      typeof entry?.sizes === 'string' && entry.sizes.toLowerCase().split(/\s+/).includes('180x180'));
    if (!icon) {
      fail('Manifest must declare a 180x180 icon.');
    } else if (!await isFile(localFile(icon.src, path.dirname(manifestPath)))) {
      fail('The 180x180 manifest icon must point to an existing local file.');
    }
  }

  const appleIcon = links.find(link => (link.rel || '').toLowerCase().split(/\s+/).includes('apple-touch-icon'));
  if (!appleIcon) {
    fail('HTML must declare an Apple touch icon.');
  } else if (!await isFile(localFile(appleIcon.href, path.dirname(path.resolve(indexPath))))) {
    fail('Apple touch icon must point to an existing local file.');
  }

  const scripts = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script\s*>/gi)].map(([, script]) => script);
  const source = scripts.join('\n');
  const visibilityListener = /(?:document|window)\.addEventListener\s*\(\s*(['"])visibilitychange\1\s*,[\s\S]{0,600}?refresh\s*\(/i.test(source);
  if (!visibilityListener || !/document\.visibilityState\s*===?\s*(['"])visible\1/i.test(source)) {
    fail('A visibilitychange listener must refresh when the document becomes visible.');
  }
  if (!/(?:document|window)\.addEventListener\s*\(\s*(['"])pageshow\1\s*,[\s\S]{0,600}?refresh\s*\(/i.test(source)) {
    fail('A pageshow listener must trigger a refresh.');
  }

  const refreshStart = source.search(/(?:async\s+)?function\s+refresh\s*\([^)]*\)\s*\{/i);
  const refreshSource = refreshStart < 0 ? '' : source.slice(refreshStart, refreshStart + 2000);
  const firstAwait = refreshSource.search(/\bawait\b/);
  const beforeAwait = firstAwait < 0 ? refreshSource : refreshSource.slice(0, firstAwait);
  const guard = /if\s*\(\s*([A-Za-z_$][\w$]*)\s*\)\s*return\s*;/.exec(beforeAwait);
  if (!guard || !new RegExp(`\\b${guard?.[1] || '(?!)'}\\s*=\\s*true\\b`).test(beforeAwait)) {
    fail('Refresh must acquire its in-flight guard before the first await.');
  }

  return failures;
}

export async function main(argv = process.argv.slice(2)) {
  if (argv.length !== 1) {
    process.stderr.write('Usage: node mobile-m1/m16-install-check.mjs <path-to-index.html>\n');
    return 2;
  }
  const failures = await checkInstall(path.resolve(argv[0]));
  if (failures.length) {
    for (const failure of failures) process.stderr.write(`FAIL: ${failure}\n`);
    return 1;
  }
  process.stdout.write('PASS: local mobile install and refresh checks\n');
  return 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  process.exitCode = await main();
}
