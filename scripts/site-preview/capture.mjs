// Takes fresh screenshots of the personal site and frames them as a preview card
// for the profile README: a desktop window + a phone, one card for GitHub's dark theme
// and one for its light theme, in the colours of the site (night sky, white lines). Run by .github/workflows/site-preview.yml.
//
//   node scripts/site-preview/capture.mjs [siteUrl] [outDir]
//
// The site picks night or day from prefers-color-scheme (and localStorage "sky"),
// so the dark card shows the night sky and the light card shows the day sky.
import { chromium, devices } from 'playwright';
import { mkdir, writeFile } from 'node:fs/promises';

const SITE = (process.argv[2] || 'https://zehrabetulcuhadar.github.io').replace(/\/$/, '');
const OUT = process.argv[3] || 'site-preview';
const PATHS = ['/en/', '/']; // English home first (the README is English), main home as fallback
const HOST = new URL(SITE).host;
const SETTLE_MS = 5000; // let fonts, the sky and the intro finish drawing

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });

async function shoot(theme, kind) {
  const base =
    kind === 'phone'
      ? { ...devices['iPhone 13'] }
      : { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 };
  const ctx = await browser.newContext({ ...base, colorScheme: theme, reducedMotion: 'reduce', locale: 'en-US' });
  const sky = theme === 'dark' ? 'night' : 'day';
  await ctx.addInitScript(([sky]) => {
    try {
      localStorage.setItem('sky', sky);
      localStorage.setItem('theme', sky);
    } catch {}
  }, [sky]);
  const page = await ctx.newPage();
  let ok = false;
  for (const p of PATHS) {
    const res = await page.goto(SITE + p, { waitUntil: 'load', timeout: 60000 }).catch(() => null);
    if (res && res.ok()) {
      ok = true;
      break;
    }
  }
  if (!ok) throw new Error(`site did not answer: ${SITE}`);
  await page.waitForLoadState('networkidle', { timeout: 20000 }).catch(() => {});
  await page.evaluate(() => document.fonts && document.fonts.ready).catch(() => {});
  await page.waitForTimeout(SETTLE_MS);
  const buf = await page.screenshot({ type: 'jpeg', quality: 90 });
  await ctx.close();
  return 'data:image/jpeg;base64,' + buf.toString('base64');
}

// Faint fixed star field for the dark card (same every run, so the card only changes when the site does)
function stars(n, w, h) {
  let s = 7, out = '';
  const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < n; i++) {
    const x = (r() * w).toFixed(1), y = (r() * h).toFixed(1), rad = (0.4 + r() * 0.9).toFixed(2), o = (0.15 + r() * 0.45).toFixed(2);
    out += `<circle cx="${x}" cy="${y}" r="${rad}" fill="#fff" opacity="${o}"/>`;
  }
  return out;
}

function card(theme, desk, phone) {
  const dark = theme === 'dark';
  const W = 1280, H = 720;
  return `<!doctype html><html><head><meta charset="utf-8"><style>
  *{box-sizing:border-box;margin:0}
  html,body{background:transparent;width:${W}px;height:${H}px;overflow:hidden}
  .card{position:relative;width:${W}px;height:${H}px;border-radius:28px;overflow:hidden;
    background:${dark
      ? 'linear-gradient(180deg,#000 0%,#02040b 55%,#070c1c 100%)'
      : 'linear-gradient(180deg,#f7f9fd 0%,#eaeff8 55%,#dfe6f3 100%)'};
    box-shadow:inset 0 0 0 1px ${dark ? 'rgba(255,255,255,.08)' : 'rgba(20,30,60,.08)'}}
  .glow{position:absolute;inset:0;background:${dark
      ? 'radial-gradient(40% 50% at 78% 70%,rgba(185,198,255,.10),transparent 70%)'
      : 'radial-gradient(40% 50% at 78% 70%,rgba(120,150,220,.18),transparent 70%)'}}
  svg.st{position:absolute;inset:0}
  .win{position:absolute;left:64px;top:56px;width:920px;border-radius:14px;overflow:hidden;
    background:${dark ? '#0b0e17' : '#fff'};
    box-shadow:0 0 0 1px ${dark ? 'rgba(255,255,255,.10)' : 'rgba(20,30,60,.10)'},
      0 30px 70px ${dark ? 'rgba(0,0,0,.55)' : 'rgba(30,45,80,.16)'}}
  .bar{height:36px;display:flex;align-items:center;padding:0 14px;gap:7px;position:relative;
    background:${dark ? '#11141c' : '#f3f5f9'};border-bottom:1px solid ${dark ? 'rgba(255,255,255,.06)' : 'rgba(20,30,60,.08)'}}
  .dot{width:10px;height:10px;border-radius:50%;background:${dark ? 'rgba(255,255,255,.16)' : 'rgba(20,30,60,.16)'}}
  .url{position:absolute;left:50%;transform:translateX(-50%);height:22px;padding:0 14px;border-radius:11px;
    display:flex;align-items:center;gap:7px;font:12.5px/1 "DejaVu Sans Mono",ui-monospace,Menlo,monospace;letter-spacing:.02em;
    color:${dark ? 'rgba(238,240,245,.72)' : 'rgba(20,30,50,.70)'};background:${dark ? 'rgba(255,255,255,.06)' : 'rgba(20,30,60,.05)'}}
  .url svg{width:10px;height:10px}
  .win img{display:block;width:920px;height:575px;object-fit:cover;object-position:top}
  .phone{position:absolute;right:76px;top:118px;width:252px;padding:9px;border-radius:44px;
    background:${dark ? '#05070d' : '#1a1d24'};
    box-shadow:0 0 0 1px ${dark ? 'rgba(255,255,255,.14)' : 'rgba(0,0,0,.25)'},0 34px 80px ${dark ? 'rgba(0,0,0,.65)' : 'rgba(30,45,80,.28)'}}
  .phone img{display:block;width:234px;height:507px;border-radius:35px;object-fit:cover;object-position:top}
  </style></head><body><div class="card">
  <div class="glow"></div>
  ${dark ? `<svg class="st" width="${W}" height="${H}">${stars(140, W, H)}</svg>` : ''}
  <div class="win"><div class="bar"><i class="dot"></i><i class="dot"></i><i class="dot"></i>
    <div class="url"><svg viewBox="0 0 10 10"><rect x="1.5" y="4.5" width="7" height="5" rx="1" fill="currentColor"/><path d="M3 4.5V3.2a2 2 0 0 1 4 0v1.3" stroke="currentColor" fill="none" stroke-width="1.2"/></svg>${HOST}</div></div>
    <img src="${desk}"></div>
  <div class="phone"><img src="${phone}"></div>
  </div></body></html>`;
}

await mkdir(OUT, { recursive: true });
for (const theme of ['dark', 'light']) {
  const desk = await shoot(theme, 'desktop');
  const phone = await shoot(theme, 'phone');
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5 });
  const page = await ctx.newPage();
  await page.setContent(card(theme, desk, phone), { waitUntil: 'load' });
  await writeFile(`${OUT}/preview-${theme}.png`, await page.screenshot({ type: 'png', omitBackground: true }));
  await ctx.close();
  console.log(`wrote ${OUT}/preview-${theme}.png`);
}
await browser.close();
