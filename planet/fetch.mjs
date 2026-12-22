#!/usr/bin/env node
// Reads your contribution calendar from GitHub and writes planet/data/planet.json.
//
//   GITHUB_TOKEN=... node planet/fetch.mjs <login> [--years 4] [--out planet/data/planet.json]
//
// In GitHub Actions the built-in GITHUB_TOKEN is enough for public contributions.
// Private contributions are counted only if you turned on "Private contributions" on your profile.
import { mkdir, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';
import { buildPlanet, parseCalendar } from './src/data.mjs';

const QUERY = `query($login:String!,$from:DateTime!,$to:DateTime!){
  user(login:$login){
    createdAt
    contributionsCollection(from:$from,to:$to){
      contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount contributionLevel } } }
      commitContributionsByRepository(maxRepositories:3){ repository{ nameWithOwner isPrivate } contributions{ totalCount } }
    }
  }
}`;

export async function graphql(token, variables, fetchImpl = fetch) {
  const res = await fetchImpl('https://api.github.com/graphql', {
    method: 'POST',
    headers: { authorization: `bearer ${token}`, 'content-type': 'application/json', 'user-agent': 'commit-planet' },
    body: JSON.stringify({ query: QUERY, variables }),
  });
  if (!res.ok) throw new Error(`GitHub API answered ${res.status}: ${await res.text()}`);
  const body = await res.json();
  if (body.errors?.length) throw new Error(`GitHub API error: ${body.errors.map((e) => e.message).join('; ')}`);
  if (!body.data?.user) throw new Error(`no GitHub user "${variables.login}"`);
  return body.data.user;
}

/** Fetches the current year and up to `years - 1` earlier ones (never before the account existed). */
export async function fetchPlanet({ login, token, years = 4, now = new Date(), fetchImpl = fetch }) {
  const thisYear = now.getUTCFullYear();
  const out = [];
  let repos = [];
  let firstYear = thisYear - years + 1;
  for (let y = thisYear; y >= firstYear; y--) {
    const from = new Date(Date.UTC(y, 0, 1)).toISOString();
    const to = y === thisYear ? now.toISOString() : new Date(Date.UTC(y, 11, 31, 23, 59, 59)).toISOString();
    const user = await graphql(token, { login, from, to }, fetchImpl);
    firstYear = Math.max(firstYear, new Date(user.createdAt).getUTCFullYear());
    const cc = user.contributionsCollection;
    const year = parseCalendar(cc.contributionCalendar, y);
    if (year.days.length) out.push(year);
    if (y === thisYear) {
      repos = cc.commitContributionsByRepository.map((r) => ({
        name: r.repository.nameWithOwner,
        private: r.repository.isPrivate,
        count: r.contributions.totalCount,
      }));
    }
  }
  return buildPlanet({ login, now, years: out, repos });
}

function arg(name, fallback) {
  const i = process.argv.indexOf(`--${name}`);
  return i > 0 ? process.argv[i + 1] : fallback;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const login = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : process.env.PLANET_USER;
  const token = process.env.GITHUB_TOKEN;
  if (!login) throw new Error('usage: node planet/fetch.mjs <login>   (or set PLANET_USER)');
  if (!token) throw new Error('set GITHUB_TOKEN');
  const out = arg('out', new URL('./data/planet.json', import.meta.url).pathname);
  const planet = await fetchPlanet({ login, token, years: Number(arg('years', 4)) });
  await mkdir(dirname(out), { recursive: true });
  await writeFile(out, JSON.stringify(planet) + '\n');
  console.log(`planet.json: ${planet.stats.total} contributions in ${planet.years.at(-1).year}, today ${planet.today}${planet.stats.asleep ? ', asleep' : ''}`);
}
