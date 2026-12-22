#!/usr/bin/env node
// Writes the planet block into the profile README (between <!-- PLANET:START --> and <!-- PLANET:END -->).
//   node planet/readme.mjs [--readme README.md] [--repo owner/name] [--branch main] [--link url]
import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { renderBlock, replaceBlock } from './src/data.mjs';

function arg(name, fallback) { const i = process.argv.indexOf(`--${name}`); return i > 0 ? process.argv[i + 1] : fallback; }

export async function updateReadme({ readme, planetFile, webpFile, repo, branch = 'main', link }) {
  const planet = JSON.parse(await readFile(planetFile, 'utf8'));
  const version = createHash('sha256').update(await readFile(webpFile)).digest('hex').slice(0, 10);
  const raw = `https://raw.githubusercontent.com/${repo}/${branch}/planet/out`;
  const block = renderBlock(planet, { image: `${raw}/planet.webp`, poster: `${raw}/planet.png`, version, link: link ?? `https://github.com/${repo}/tree/${branch}/planet` });
  const before = await readFile(readme, 'utf8');
  const after = replaceBlock(before, block);
  if (after !== before) await writeFile(readme, after);
  return after !== before;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const here = new URL('.', import.meta.url).pathname;
  const repo = arg('repo', process.env.GITHUB_REPOSITORY);
  if (!repo) throw new Error('set --repo owner/name (GITHUB_REPOSITORY in Actions)');
  const changed = await updateReadme({
    readme: resolve(arg('readme', resolve(here, '../README.md'))),
    planetFile: resolve(here, 'data/planet.json'),
    webpFile: resolve(here, 'out/planet.webp'),
    repo, branch: arg('branch', 'main'), link: arg('link'),
  });
  console.log(changed ? 'README planet block updated' : 'README planet block already up to date');
}
