import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, writeFile, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { updateReadme } from '../readme.mjs';
import { samplePlanet } from '../sample.mjs';

test('updateReadme fills the block, versions the image by its content and changes nothing on a second run', async () => {
  const d = await mkdtemp(join(tmpdir(), 'planet-readme-'));
  const readme = join(d, 'README.md'), planetFile = join(d, 'planet.json'), webpFile = join(d, 'planet.webp');
  await writeFile(readme, '# Me\n\n<!-- PLANET:START -->\n<!-- PLANET:END -->\n\nbye\n');
  await writeFile(planetFile, JSON.stringify(samplePlanet({ now: new Date('2026-03-01T04:00:00Z') })));
  await writeFile(webpFile, 'frames-1');
  const o = { readme, planetFile, webpFile, repo: 'me/me' };
  assert.equal(await updateReadme(o), true);
  const text = await readFile(readme, 'utf8');
  assert.match(text, /raw\.githubusercontent\.com\/me\/me\/main\/planet\/out\/planet\.webp\?v=[0-9a-f]{10}/);
  assert.match(text, /alt="My commit planet for 2026/);
  assert.equal(await updateReadme(o), false);
  await writeFile(webpFile, 'frames-2');
  assert.equal(await updateReadme(o), true, 'a new recording gets a new ?v=');
});

test('a still picture goes in as a plain image, without the reduced-motion source', async () => {
  const d = await mkdtemp(join(tmpdir(), 'planet-readme-'));
  const readme = join(d, 'README.md'), planetFile = join(d, 'planet.json'), imageFile = join(d, 'planet.png');
  await writeFile(readme, '<!-- PLANET:START -->\n<!-- PLANET:END -->\n');
  await writeFile(planetFile, JSON.stringify(samplePlanet({ now: new Date('2026-03-01T04:00:00Z') })));
  await writeFile(imageFile, 'pixels');
  await updateReadme({ readme, planetFile, imageFile, repo: 'me/me', images: 'https://raw.githubusercontent.com/me/me/planet', link: 'https://example.com/planet/' });
  const text = await readFile(readme, 'utf8');
  assert.match(text, /<a href="https:\/\/example\.com\/planet\/"><img src="https:\/\/raw\.githubusercontent\.com\/me\/me\/planet\/planet\.png\?v=[0-9a-f]{10}"/);
  assert.doesNotMatch(text, /<picture>/);
});
