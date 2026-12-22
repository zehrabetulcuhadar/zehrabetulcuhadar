# Commit planet

Turns this year's GitHub contributions into a little cat-headed planet and puts a 6-second loop of it in the profile README.

- **The collar** around the planet is this year's contribution graph: one block per day, taller and brighter on busy days, in GitHub's own five levels.
- **The tree** on top grows a branch for every month and a leaf for every active day. Busy days late in the year blossom.
- **Butterflies**: one for every streak of five or more days.
- **Fireflies** glow brighter the more you contributed in the last seven days.
- **Satellites**: one for each of your top three repositories this year.
- **Sleep**: after three full days without a contribution the cat closes its eyes and snores.

The cat is an original design, not GitHub's logo.

## How it runs

A GitHub Action (`.github/workflows/planet.yml`, kept here as `planet.yml`) runs every night:

1. `fetch.mjs` reads the contribution calendar from the GitHub GraphQL API and writes `data/planet.json`.
2. `record.mjs` opens `scene/index.html` in headless Chromium (SwiftShader, no GPU), steps the clock through one loop and encodes `out/planet.webp` with ffmpeg. `out/planet.png` is the first frame, shown to people who prefer reduced motion. Every motion repeats exactly after 6 seconds, so the loop has no seam.
3. `readme.mjs` writes the picture between `<!-- PLANET:START -->` and `<!-- PLANET:END -->`. The image URL carries a hash of the file, so GitHub's image cache shows the new planet.

## Try it locally

```bash
cd planet
npm ci
npx playwright install chromium   # once
node sample.mjs                   # made-up data, no token needed (add --asleep to see it sleep)
node record.mjs                   # out/planet.webp + out/planet.png (needs ffmpeg)
npm test                          # data and README tests
npm run test:scene                # renders the scene: no seam, no errors, sleeps when it should
```

To see it move in a browser, serve the `planet` folder (for example `npx serve .`) and open `/scene/index.html`.

With a token, `GITHUB_TOKEN=... node fetch.mjs <your-login>` reads your real calendar.
