"""Puts the rendered layers together as one animated SVG.

    python render/svg.py --data data/planet.json --layers out/layers --out out/planet.svg

The pictures are WebP inside the SVG; everything that moves is moved by CSS, because GitHub shows SVG files
as images: styles and animations run there, scripts do not.
"""

import argparse
import base64
import io
import json
import math
import os
import random

import numpy as np
from PIL import Image

BUDGET = 1.5 * 1024 * 1024


def glow(im, strength=0.55, radii=(5, 16, 44)):
    """Light spills over from bright, saturated pixels. It gets its own alpha, so it fades into any page colour."""
    a = np.asarray(im, np.float32) / 255
    rgb, al = a[..., :3], a[..., 3:]
    hi, lo = rgb.max(-1, keepdims=True), rgb.min(-1, keepdims=True)
    hot = np.clip((hi - 0.72) / 0.28, 0, 1) * np.clip((hi - lo) * 2.2, 0, 1) * al
    src = Image.fromarray((np.concatenate([rgb * hot, hot], -1) * 255).astype(np.uint8), "RGBA")
    k = im.width / 960
    small = np.asarray(src.resize((im.width // 4, im.height // 4), Image.BOX), np.float32) / 255
    g = 0
    for r in radii:
        g = g + blur(small, r * k / 4)
    g = np.stack([np.asarray(Image.fromarray(g[..., c]).resize(im.size, Image.BICUBIC)) for c in range(4)], -1).clip(0)
    # the faint end goes down to nothing (no visible rim) and is dithered (no steps)
    g = g * strength
    ga = np.clip(g[..., 3:], 0, 0.85)
    ga = ga * np.clip(ga / 0.03, 0, 1)
    ga = np.where(ga > 0.002, ga + (np.random.default_rng(1).random(ga.shape) - 0.5) / 255, 0).clip(0)
    gc = g[..., :3] / np.maximum(g[..., 3:], 1e-4)
    # the picture over its own glow, plus a little of the glow as light on the picture itself
    out_a = al + ga * (1 - al)
    lit = 1 - (1 - rgb) * (1 - gc * ga * 0.45)
    out = np.where(out_a > 0, (lit * al + gc * ga * (1 - al)) / np.maximum(out_a, 1e-4), 0)
    return Image.fromarray((np.clip(np.concatenate([out, out_a], -1), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def blur(a, sigma):
    """Gaussian blur in floats: 8-bit rounding would turn the faint end of a glow grey."""
    n = int(sigma * 3) + 1
    w = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    w = (w / w.sum()).astype(np.float32)
    for ax in (0, 1):
        p = np.pad(a, [(n, n) if i == ax else (0, 0) for i in range(3)])
        a = sum(w[i] * np.take(p, range(i, i + a.shape[ax]), ax) for i in range(2 * n + 1))
    return a


def webp(im, quality=88):
    b = io.BytesIO()
    im.save(b, "WEBP", quality=quality, alpha_quality=100, method=6)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


def layer(im, scale, quality=88):
    """Crops a full-size layer to what is on it. Returns the SVG attributes (position, size, picture)."""
    box = im.getchannel("A").point(lambda v: 255 if v else 0).getbbox()
    box = [box[0] // 2 * 2, box[1] // 2 * 2, box[2], box[3]]
    x, y, x1, y1 = box
    n = lambda v: f"{v / scale:g}"
    return f'x="{n(x)}" y="{n(y)}" width="{n(x1 - x)}" height="{n(y1 - y)}" href="{webp(im.crop(box), quality)}"'


def soft_oval(im):
    """Fades the blink picture out towards its edge, so it lies on the open face without a seam."""
    w, h = im.size
    y, x = np.mgrid[0:h, 0:w]
    d = np.maximum(np.abs(x / w * 2 - 1), np.abs(y / h * 2 - 1))
    a = np.asarray(im, np.float32).copy()
    a[..., 3] *= np.clip((1 - d) / 0.12, 0, 1)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def orbit(name, pts, near=1.0):
    """One lap as key frames: place, size (nearer is bigger) and, for the two copies, whether it is in front."""
    n = len(pts)
    both, front, back = [], [], []
    for i in range(n + 1):
        x, y, s = pts[i % n]
        both.append(f"{i / n * 100:.4g}%{{transform:translate({x:.1f}px,{y:.1f}px) scale({s**1.6:.3f})}}")
    flips = [i for i in range(n) if (pts[i][2] > near) != (pts[i - 1][2] > near)]
    marks = [(0, pts[0][2] > near)] + [(i, pts[i][2] > near) for i in flips if i] + [(n, pts[0][2] > near)]
    for i, f in marks:
        front.append(f"{i / n * 100:.4g}%{{opacity:{int(f)}}}")
        back.append(f"{i / n * 100:.4g}%{{opacity:{int(not f)}}}")
    return f"@keyframes {name}{{{''.join(both)}}}@keyframes {name}f{{{''.join(front)}}}@keyframes {name}b{{{''.join(back)}}}"


WING = "M0,0C2,-9 12,-14 15,-8C17,-3 9,1 0,1C8,1 12,6 9,10C6,13 1,8 0,1Z"


def build(planet, lay, art):
    s, W, H = planet["stats"], lay["width"], lay["height"]
    r = random.Random(planet["years"][-1]["year"])
    asleep = s["asleep"]
    css, back, front = [], [], []

    def travel(name, sprite, dur, delay, scale=1.0):
        img = f'<use href="#{sprite}" transform="scale({scale:g})"/>'
        for where, out in (("b", back), ("f", front)):
            out.append(
                f'<g style="animation:{name} {dur}s linear -{delay:.1f}s infinite,{name}{where} {dur}s step-end -{delay:.1f}s infinite">{img}</g>'
            )

    for i, (n, dur, sc) in enumerate([(5, 40, 1.0), (4, 56, 0.8), (3, 72, 0.62)]):
        css.append(orbit(f"r{i}", lay["rings"][i]))
        for k in range(n):
            travel(f"r{i}", "cube", dur, (k + 0.35 * i + 0.12 * r.random()) / n * dur, sc)
    for i in range(min(3, len(planet["repos"]))):
        css.append(orbit(f"s{i}", lay["orbits"][i]))
        travel(f"s{i}", "sat", 64 + 14 * i, (0.12 + i * 0.36) * (64 + 14 * i), 1.15 - 0.1 * i)
    cx, cy = lay["crown"]
    cr = lay["crownR"]
    flies = []
    for i in range(min(8, s["streaks5"])):
        rx, ry, dur = cr * (0.85 + 0.16 * (i % 3)), cr * (0.3 + 0.1 * (i % 2)), 17
        ph = i / max(1, min(8, s["streaks5"])) * math.tau
        pts = [
            (cx + math.cos(a + ph) * rx, cy + math.sin(a + ph) * ry * 0.7 + math.sin(2 * a + i) * cr * 0.22, 1)
            for a in (k / 24 * math.tau for k in range(24))
        ]
        css.append(
            f"@keyframes b{i}{{"
            + "".join(
                f"{k / 24 * 100:.4g}%{{transform:translate({pts[k % 24][0]:.1f}px,{pts[k % 24][1]:.1f}px) rotate({(pts[(k + 1) % 24][1] - pts[k % 24][1]) * 1.2:.0f}deg)}}"
                for k in range(25)
            )
            + "}"
        )
        flies.append(
            f'<g style="animation:b{i} {dur:.1f}s linear infinite"><circle r="17" fill="url(#moth)"/><g transform="scale(1.35)"><g class="wing" style="animation-duration:{0.32 + 0.05 * (i % 3):.2f}s"><path d="{WING}"/><path d="{WING}" transform="scale(-1,1)"/></g><rect x="-.8" y="-4" width="1.6" height="11" rx=".8" fill="#46515c"/></g></g>'
        )
    fire = []
    for _ in range(min(16, math.ceil(s["last7"] / 3))):
        a, d = r.random() * math.tau, cr * (0.35 + 0.95 * r.random())
        fire.append(
            f'<circle class="ff" cx="{cx + math.cos(a) * d:.1f}" cy="{cy + math.sin(a) * d * 0.62:.1f}" r="{1.3 + r.random():.1f}" style="animation-duration:{4 + r.random() * 4:.1f}s;animation-delay:-{r.random() * 8:.1f}s"/>'
        )
    stars, (px, py) = [], lay["centre"]
    while len(stars) < 22:
        x, y = 16 + r.random() * (W - 32), 16 + r.random() * (H - 32)
        if math.hypot((x - px) / 1.25, y - py) < 235 or math.hypot(x - cx, y - cy) < cr * 1.5:
            continue
        stars.append(
            f'<path class="tw" d="M0,-6L1,-1 6,0 1,1 0,6 -1,1 -6,0 -1,-1Z" transform="translate({x:.0f},{y:.0f}) scale({0.35 + r.random() * 0.75:.2f})" style="animation-delay:-{r.random() * 6:.1f}s"/>'
        )
    ox, oy = lay["tail"]
    bx, by = lay["tree"]
    tx, ty = lay["today"]
    x0, y0, x1, y1 = lay["blink"]
    zx, zy = x1 + 70, y0 - 60
    blink = (
        ""
        if asleep
        else f'<image class="blink" x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" href="{art["blink"]}"/>'
    )
    zzz = (
        "".join(
            f'<g transform="translate({zx},{zy})"><path class="z" d="M0,0h13l-13,16h13" style="animation-delay:-{k * 1.6:.1f}s"/></g>'
            for k in range(3)
        )
        if asleep
        else ""
    )
    beat = 7 if asleep else 5
    style = f"""
.breath{{animation:breath {beat}s ease-in-out infinite;transform-origin:{px}px {py + 190:.0f}px}}@keyframes breath{{50%{{transform:scale({"1.006,1.014" if asleep else "1.003,1.007"})}}}}
.tail{{animation:tail {9 if asleep else 4.6}s ease-in-out infinite;transform-origin:{ox}px {oy}px}}@keyframes tail{{0%,100%{{transform:rotate({"-1deg" if asleep else "-4deg"})}}50%{{transform:rotate({"1deg" if asleep else "5deg"})}}}}
.tree{{animation:sway 7s ease-in-out infinite;transform-origin:{bx}px {by}px}}@keyframes sway{{0%,100%{{transform:rotate(-1.1deg)}}50%{{transform:rotate(1.3deg) skewX(-.6deg)}}}}
.blink{{opacity:0;animation:blink 6.5s step-end infinite}}@keyframes blink{{0%{{opacity:0}}46%{{opacity:1}}48.2%{{opacity:0}}92%{{opacity:1}}93.6%{{opacity:0}}95.4%{{opacity:1}}97.2%{{opacity:0}}}}
.wing{{fill:#fff;stroke:#6fdcb0;stroke-width:.8;animation:flap .34s ease-in-out infinite alternate}}@keyframes flap{{from{{transform:scaleX(1)}}to{{transform:scaleX(.22)}}}}
.ff{{fill:#ffd866;animation:drift 6s ease-in-out infinite}}@keyframes drift{{0%,100%{{transform:translate(0,0);opacity:.1}}50%{{transform:translate(5px,-10px);opacity:1}}}}
.tw{{fill:#9fb4c8;opacity:.15;animation:tw 6s ease-in-out infinite}}@keyframes tw{{50%{{opacity:.95}}}}
.now{{animation:now 2.6s ease-in-out infinite}}@keyframes now{{0%,100%{{opacity:.25}}50%{{opacity:.9}}}}
.air{{animation:air 8s ease-in-out infinite}}@keyframes air{{0%,100%{{opacity:.55}}50%{{opacity:.9}}}}
.z{{fill:none;stroke:#7fe7b8;stroke-width:3;stroke-linecap:round;stroke-linejoin:round;opacity:0;animation:z 4.8s linear infinite}}@keyframes z{{0%{{transform:scale(.5);opacity:0}}25%{{opacity:1}}100%{{transform:translate(46px,-84px) scale(1.7);opacity:0}}}}
{"".join(css)}
@media(prefers-reduced-motion:reduce){{*{{animation-play-state:paused!important}}}}"""
    sprite = lambda n: (
        f'<image id="{n}" x="-{lay["sprite"][n]}" y="-{lay["sprite"][n]}" width="{2 * lay["sprite"][n]}" height="{2 * lay["sprite"][n]}" href="{art[n]}"/>'
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><style>{style}</style>
<defs>{sprite("cube")}{sprite("sat")}<radialGradient id="air"><stop offset=".55" stop-color="#3df5a5" stop-opacity=".6"/><stop offset=".72" stop-color="#2bd3c0" stop-opacity=".2"/><stop offset="1" stop-color="#2bd3c0" stop-opacity="0"/></radialGradient>
<radialGradient id="moth"><stop offset="0" stop-color="#d9fff0" stop-opacity=".55"/><stop offset="1" stop-color="#d9fff0" stop-opacity="0"/></radialGradient></defs>
{"".join(stars)}
<ellipse class="air" cx="{px}" cy="{py + 4}" rx="{lay["air"][0]}" ry="{lay["air"][1]}" fill="url(#air)"/>
<image class="tail" {art["tail"]}/>
{"".join(back)}
<g class="breath"><image {art["base"]}/>{blink}<circle class="now" cx="{tx}" cy="{ty}" r="30" fill="url(#moth)"/>
<image class="tree" {art["tree"]}/></g>
{"".join(front)}{"".join(fire)}{"".join(flies)}{zzz}
</svg>
'''


def main():
    ap = argparse.ArgumentParser()
    for n in ("data", "layers", "out"):
        ap.add_argument("--" + n, required=True)
    a = ap.parse_args()
    with open(a.data) as fh:
        planet = json.load(fh)
    with open(os.path.join(a.layers, "layout.json")) as fh:
        lay = json.load(fh)
    im = lambda n: Image.open(os.path.join(a.layers, n + ".png")).convert("RGBA")
    base = im("base")
    k = base.width / lay["width"]
    art = dict(
        base=layer(glow(base), k, 90),
        tree=layer(glow(im("tree"), 0.5), k),
        tail=layer(im("tail"), k, 84),
        cube=webp(glow(im("cube"), 0.4)),
        sat=webp(im("sat")),
    )
    if not planet["stats"]["asleep"]:
        art["blink"] = webp(soft_oval(im("blink")), 90)
    svg = build(planet, lay, art)
    with open(a.out, "w") as fh:
        fh.write(svg)
    print(f"{os.path.basename(a.out)} {len(svg) / 1024:.0f} KB")
    if len(svg) > BUDGET:
        raise SystemExit(f"over the {BUDGET / 1048576} MB budget")


if __name__ == "__main__":
    main()
