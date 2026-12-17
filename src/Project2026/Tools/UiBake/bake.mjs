// Bakes the sprites listed in manifest.json into PNG files. Usage: node bake.mjs [manifest.json]
// Needs Chrome or Edge; set CHROME to its path if it is not in the usual place.
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const manifestPath = resolve(process.argv[2] ?? resolve(here, 'manifest.json'));
const manifest = JSON.parse(readFileSync(manifestPath, 'utf8'));
const outDir = resolve(dirname(manifestPath), manifest.out);

const chrome = [
  process.env.CHROME,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/usr/bin/google-chrome',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
].find(p => p && existsSync(p));

if (!chrome) {
  console.error('Chrome not found, set CHROME to its path.');
  process.exit(1);
}

const url = pathToFileURL(resolve(here, 'bake.html')).href
  + '#' + encodeURIComponent(JSON.stringify({ pad: manifest.pad, sprites: manifest.sprites }));

const run = spawnSync(chrome, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--force-device-scale-factor=1',
  '--virtual-time-budget=20000', '--dump-dom', url,
], { encoding: 'utf8', maxBuffer: 512 * 1024 * 1024 });

const dom = run.stdout ?? '';
const start = dom.indexOf('BAKED');
const end = dom.indexOf('DEKAB');

if (start < 0 || end < 0) {
  const failed = dom.match(/FAILED [^<]*/);
  console.error(failed ? failed[0] : 'No output from the bake page.\n' + (run.stderr ?? ''));
  process.exit(1);
}

// The JSON sits in a <pre>, so the browser escaped &, < and > on the way out.
const json = dom.slice(start + 5, end).replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');

mkdirSync(outDir, { recursive: true });

for (const { name, png } of JSON.parse(json)) {
  writeFileSync(resolve(outDir, name + '.png'), Buffer.from(png, 'base64'));
  console.log(name + '.png');
}
