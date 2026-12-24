# Commit planet

Turns GitHub contributions into a furry, cat-headed planet and puts it in the profile README: one transparent SVG that breathes, blinks and wags its tail.

- **The collar** is the contribution graph of the last 53 weeks: one cube per day, taller and brighter on busy days, in GitHub's own levels. Today is the white cube at the front.
- **The tree** on top grows a leafy twig for every active day of this year. In January it is a sapling with a few buds.
- **Butterflies**: one for every streak of five or more days this year, up to eight.
- **Fireflies**: more of them, the more you contributed in the last seven days.
- **Satellites**: one for each of your top three repositories this year.
- **Sleep**: after three full days without a contribution the cat closes its eyes and snores.

The cat is an original design, not GitHub's logo.

## How it runs

A GitHub Action (`.github/workflows/planet.yml`) runs every night:

1. `fetch.mjs` reads the contribution calendar from the GitHub GraphQL API and writes `data/planet.json`.
2. `render/draw.py` models the planet in [Blender](https://www.blender.org/) and renders it with Cycles on the CPU. Blender runs as a Python package (`bpy`), so there is nothing to install by hand and no window. Everything is built from code: no downloaded models, textures or fonts. The picture comes out in layers (body, tree, tail, closed eyes, one cube, one satellite) with `layout.json`, which says where things are.
3. `render/svg.py` adds a soft glow and packs the layers as WebP into one `out/planet.svg`. All motion is CSS: GitHub shows SVG files as images, where animations run and scripts do not. With reduced motion everything stands still.
4. The workflow pushes `planet.svg` to the `planet` branch, replacing it every night (one commit, no history), so the pictures never pile up in the history of `main`.
5. `readme.mjs` writes the picture between `<!-- PLANET:START -->` and `<!-- PLANET:END -->`. The image URL carries a hash of the file, so GitHub's image cache shows the new planet.

| File | What is in it |
| --- | --- |
| `src/data.mjs` | the calendar as numbers, streaks, the README block |
| `render/shape.py` | the shape of the head, islands and rivers, the camera, the orbits (plain numpy) |
| `render/build.py` | meshes, hair and materials in Blender |
| `render/parts.py` | fur, ears, face, collar, grass, rings, tail, tree |
| `render/draw.py` | light, layers, rendering |
| `render/svg.py` | glow, packing, animation |

## Try it locally

You need Node 20 or newer and Python 3.13 (Blender's package needs exactly this one; it takes about 1 GB).

```bash
cd planet
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
node sample.mjs                   # made-up data, no token needed (add --asleep to see it sleep)
npm run draw                      # out/planet.svg, about three minutes on four cores
npm test
```

For a quick draft: `python render/draw.py --data data/planet.json --out out/layers --scale 1 --samples 24 --quality 0.6`, then `render/svg.py` as in `package.json`.

With a token, `GITHUB_TOKEN=... node fetch.mjs <your-login>` reads your real calendar.
