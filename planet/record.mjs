#!/usr/bin/env node
// Records the planet as a seamless loop for the README: out/planet.webp (animated) and out/planet.png (first frame).
//   node planet/record.mjs [--data data/planet.json] [--seconds 6] [--fps 15] [--width 800] [--height 500]
// Needs Chromium from Playwright (npx playwright install chromium) and ffmpeg. No GPU needed: SwiftShader draws it.
import { createServer } from 'node:http';
import { readFile, mkdir, writeFile, rm, stat, copyFile } from 'node:fs/promises';
import { join, extname, normalize, resolve } from 'node:path';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { chromium } from 'playwright';

const ROOT = resolve(new URL('.', import.meta.url).pathname);
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json' };
const BUDGET = 2.5 * 1024 * 1024; // GitHub shows large images, but a README should stay light

function arg(name, fallback) { const i = process.argv.indexOf(`--${name}`); return i > 0 ? process.argv[i + 1] : fallback; }

/** Serves the planet folder on a free local port (modules do not load from file:// URLs). */
export function serve(root = ROOT) {
  const server = createServer(async (req, res) => {
    const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^([/\\])+/, '');
    const file = join(root, path);
    if (!file.startsWith(root)) { res.writeHead(403).end(); return; }
    try { const body = await readFile(file); res.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream' }).end(body); }
    catch { res.writeHead(404).end(); }
  });
  return new Promise((ok) => server.listen(0, '127.0.0.1', () => ok({ server, url: `http://127.0.0.1:${server.address().port}` })));
}

export async function openScene({ data = 'data/planet.json', seconds = 6, width = 800, height = 500 } = {}) {
  const { server, url } = await serve();
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  await page.goto(`${url}/scene/index.html?loop=${seconds}&data=${encodeURIComponent('../' + data)}`);
  await page.waitForFunction(() => document.documentElement.dataset.ready || document.documentElement.dataset.error, null, { timeout: 120_000 });
  const failed = await page.evaluate(() => document.documentElement.dataset.error);
  if (failed) throw new Error(`scene failed: ${failed}`);
  const shot = async (t) => {
    const dataUrl = await page.evaluate((t) => { window.planetScene.frame(t); return document.getElementById('planet').toDataURL('image/png'); }, t);
    return Buffer.from(dataUrl.split(',')[1], 'base64');
  };
  const close = async () => { await browser.close(); server.close(); };
  return { page, shot, errors, close };
}

export async function record({ data, seconds = 6, fps = 15, width = 800, height = 500, out = join(ROOT, 'out') } = {}) {
  const scene = await openScene({ data, seconds, width, height });
  const dir = join(tmpdir(), `planet-frames-${process.pid}`);
  await rm(dir, { recursive: true, force: true }); await mkdir(dir, { recursive: true }); await mkdir(out, { recursive: true });
  const frames = Math.round(seconds * fps);
  try {
    for (let i = 0; i < frames; i++) await writeFile(join(dir, `f${String(i).padStart(3, '0')}.png`), await scene.shot((i / frames) * seconds));
    if (scene.errors.length) throw new Error(`page errors: ${scene.errors.join(' | ')}`);
  } finally { await scene.close(); }
  const webp = join(out, 'planet.webp');
  let size = Infinity;
  for (const q of [75, 62, 50, 40]) {
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(fps), '-i', join(dir, 'f%03d.png'), '-c:v', 'libwebp_anim', '-q:v', String(q), '-compression_level', '6', '-loop', '0', webp]);
    size = (await stat(webp)).size;
    if (size <= BUDGET) break;
  }
  if (size > BUDGET) throw new Error(`planet.webp is ${(size / 1048576).toFixed(2)} MB, over the ${BUDGET / 1048576} MB budget`);
  await copyFile(join(dir, 'f000.png'), join(out, 'planet.png'));
  await rm(dir, { recursive: true, force: true });
  return { webp, png: join(out, 'planet.png'), size, frames };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const r = await record({ data: arg('data', 'data/planet.json'), seconds: Number(arg('seconds', 6)), fps: Number(arg('fps', 15)), width: Number(arg('width', 800)), height: Number(arg('height', 500)) });
  console.log(`recorded ${r.frames} frames: planet.webp ${(r.size / 1024).toFixed(0)} KB`);
}
