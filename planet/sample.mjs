#!/usr/bin/env node
// Writes a made-up planet.json so the scene and the recording can be tried without a token.
//   node planet/sample.mjs [--asleep] [--out file]
import { writeFile, mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';
import { buildPlanet, daysInYear } from './src/data.mjs';

export function sampleYear(year, upTo, seed = year * 7919) {
  let s = seed | 0;
  const r = () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const n = Math.min(upTo ?? daysInYear(year), daysInYear(year)), days = [];
  let run = 0;
  for (let i = 0; i < n; i++) {
    const dow = new Date(Date.UTC(year, 0, 1 + i)).getUTCDay(), we = dow === 0 || dow === 6;
    let p = 0.7 * (we ? 0.45 : 1); if (run > 0) p += 0.18;
    const c = r() < p ? Math.ceil(r() ** 2 * (we ? 6 : 13)) : 0; run = c ? run + 1 : 0;
    days.push([c, c <= 0 ? 0 : c < 3 ? 1 : c < 6 ? 2 : c < 10 ? 3 : 4]);
  }
  return { year, total: days.reduce((a, [c]) => a + c, 0), days };
}

export function samplePlanet({ now = new Date(), asleep = false } = {}) {
  const y = now.getUTCFullYear();
  const upTo = Math.round((Date.UTC(y, now.getUTCMonth(), now.getUTCDate()) - Date.UTC(y, 0, 1)) / 864e5) + 1;
  const cur = sampleYear(y, upTo);
  if (asleep) for (let i = Math.max(0, cur.days.length - 4); i < cur.days.length; i++) cur.days[i] = [0, 0];
  cur.total = cur.days.reduce((a, [c]) => a + c, 0);
  const years = [sampleYear(y - 3), sampleYear(y - 2), sampleYear(y - 1), cur];
  return buildPlanet({ login: 'octo-sample', now, years, repos: [{ name: 'sample/one', count: 120 }, { name: 'sample/two', count: 80 }, { name: 'x', count: 9, private: true }] });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const i = process.argv.indexOf('--out');
  const out = i > 0 ? process.argv[i + 1] : new URL('./data/planet.json', import.meta.url).pathname;
  await mkdir(dirname(out), { recursive: true });
  await writeFile(out, JSON.stringify(samplePlanet({ asleep: process.argv.includes('--asleep') })) + '\n');
  console.log(`sample planet written to ${out}`);
}
