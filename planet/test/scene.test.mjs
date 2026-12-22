// Renders the real scene in headless Chromium (SwiftShader, no GPU). Slow: about half a minute.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { writeFile, rm, mkdir } from 'node:fs/promises';
import { samplePlanet } from '../sample.mjs';
import { openScene } from '../record.mjs';

const dir = new URL('../data/test/', import.meta.url).pathname;

test('the loop has no seam, the scene has no errors, and the cat sleeps after quiet days', { timeout: 300_000 }, async () => {
  await mkdir(dir, { recursive: true });
  const now = new Date('2026-06-15T04:00:00Z');
  await writeFile(dir + 'awake.json', JSON.stringify(samplePlanet({ now })));
  await writeFile(dir + 'asleep.json', JSON.stringify(samplePlanet({ now, asleep: true })));
  try {
    const awake = await openScene({ data: 'data/test/awake.json', seconds: 6, width: 320, height: 200 });
    const first = await awake.shot(0), middle = await awake.shot(3), last = await awake.shot(6);
    const sleepFlag = await awake.page.evaluate(() => window.planetScene.asleep);
    await awake.close();
    assert.deepEqual(awake.errors, []);
    assert.ok(first.equals(last), 'frame at 0 s and at 6 s must be identical');
    assert.ok(!first.equals(middle), 'the planet must move during the loop');
    assert.equal(sleepFlag, false);

    const asleep = await openScene({ data: 'data/test/asleep.json', seconds: 6, width: 320, height: 200 });
    const zzz = await asleep.page.evaluate(() => window.planetScene.asleep);
    const sleepy = await asleep.shot(0);
    await asleep.close();
    assert.deepEqual(asleep.errors, []);
    assert.equal(zzz, true);
    assert.ok(!sleepy.equals(first), 'asleep looks different from awake');
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
