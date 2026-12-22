import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseCalendar, yearStats, buildPlanet, renderBlock, replaceBlock, describe, dayOfYear, START, END } from '../src/data.mjs';
import { fetchPlanet } from '../fetch.mjs';

const cal = (pairs) => ({ weeks: [{ contributionDays: pairs.map(([date, contributionCount, contributionLevel]) => ({ date, contributionCount, contributionLevel })) }] });

test('dayOfYear counts from 1 January', () => {
  assert.equal(dayOfYear('2026-01-01'), 0);
  assert.equal(dayOfYear('2026-12-31'), 364);
  assert.equal(dayOfYear('2024-12-31'), 365);
});

test('parseCalendar keeps only the asked year, maps levels and fills gaps', () => {
  const y = parseCalendar(cal([['2025-12-31', 9, 'FOURTH_QUARTILE'], ['2026-01-01', 2, 'FIRST_QUARTILE'], ['2026-01-03', 5, 'SECOND_QUARTILE']]), 2026);
  assert.deepEqual(y.days, [[2, 1], [0, 0], [5, 2]]);
  assert.equal(y.total, 7);
});

test('yearStats: streaks, last 7 days and sleep', () => {
  const d = (cs) => cs.map((c) => [c, c ? 1 : 0]);
  const s = yearStats(d([1, 1, 1, 1, 1, 0, 2, 2, 0]));
  assert.equal(s.longestStreak, 5);
  assert.equal(s.streaks5, 1);
  assert.equal(s.activeDays, 7);
  assert.equal(s.currentStreak, 2, "today empty: yesterday's run still counts");
  assert.equal(yearStats(d([1, 2, 0])).currentStreak, 2);
  assert.equal(yearStats(d([1, 2, 3])).currentStreak, 3);
  assert.equal(yearStats(d([5, 0, 0, 0])).asleep, false, 'three empty days with today is not yet asleep');
  assert.equal(yearStats(d([5, 0, 0, 0, 0])).asleep, true);
  assert.equal(yearStats(d([1, 1, 1, 1, 1, 1, 1, 1, 1])).last7, 7);
});

test('buildPlanet: today is the last returned day, private repo names are dropped', () => {
  const p = buildPlanet({
    login: 'me', now: new Date('2026-01-03T04:00:00Z'),
    years: [{ year: 2026, total: 3, days: [[1, 1], [0, 0], [2, 1]] }, { year: 2025, total: 0, days: [[0, 0]] }],
    repos: [{ name: 'me/a', count: 3 }, { name: 'corp/secret', count: 1, private: true }],
  });
  assert.equal(p.today, '2026-01-03');
  assert.deepEqual(p.years.map((y) => y.year), [2025, 2026]);
  assert.deepEqual(p.repos, [{ name: 'me/a', count: 3 }, { name: null, count: 1 }]);
  assert.match(describe(p), /3 contributions on 2 days/);
});

test('renderBlock + replaceBlock: block is replaced in place and stays idempotent', () => {
  const p = buildPlanet({ login: 'me', now: new Date('2026-01-02T00:00:00Z'), years: [{ year: 2026, total: 1, days: [[1, 1], [0, 0]] }] });
  const block = renderBlock(p, { image: 'https://x/p.webp', poster: 'https://x/p.png', version: 'abc', link: 'https://site' });
  assert.ok(block.startsWith(START) && block.endsWith(END));
  assert.match(block, /p\.webp\?v=abc/);
  const readme = `# hi\n\n${START}\nold\n${END}\n\nend\n`;
  const once = replaceBlock(readme, block);
  assert.equal(replaceBlock(once, block), once);
  assert.ok(once.includes('end') && !once.includes('old'));
  assert.ok(replaceBlock('# hi\n\n## Next\n', block, '## Next').indexOf(START) < replaceBlock('# hi\n\n## Next\n', block, '## Next').indexOf('## Next'));
});

test('fetchPlanet asks one year at a time and stops at the account creation year', async () => {
  const asked = [];
  const fakeFetch = async (_url, init) => {
    const { variables } = JSON.parse(init.body);
    asked.push(variables.from.slice(0, 4));
    const y = variables.from.slice(0, 4);
    return { ok: true, json: async () => ({ data: { user: { createdAt: '2025-06-01T00:00:00Z', contributionsCollection: {
      contributionCalendar: cal([[`${y}-01-01`, 3, 'SECOND_QUARTILE'], [`${y}-01-02`, 0, 'NONE']]),
      commitContributionsByRepository: [{ repository: { nameWithOwner: 'me/a', isPrivate: false }, contributions: { totalCount: 3 } }],
    } } } }) };
  };
  const p = await fetchPlanet({ login: 'me', token: 't', years: 4, now: new Date('2026-01-02T04:00:00Z'), fetchImpl: fakeFetch });
  assert.deepEqual(asked, ['2026', '2025']);
  assert.deepEqual(p.years.map((y) => y.year), [2025, 2026]);
  assert.equal(p.repos[0].name, 'me/a');
});

test('fetchPlanet reports API errors clearly', async () => {
  const fakeFetch = async () => ({ ok: true, json: async () => ({ errors: [{ message: 'Bad credentials' }] }) });
  await assert.rejects(fetchPlanet({ login: 'me', token: 't', fetchImpl: fakeFetch }), /Bad credentials/);
});
