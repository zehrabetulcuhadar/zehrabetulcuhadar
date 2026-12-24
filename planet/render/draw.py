"""Models the planet from planet.json and renders it layer by layer (Blender as a Python module, no window).

    python render/draw.py --data data/planet.json --out out/layers

The result is one transparent PNG per layer plus layout.json; svg.py puts them together.
"""

import argparse
import json
import math
import os
import time

import bpy
import numpy as np
import parts
from build import B, reset
from mathutils import Matrix, Vector
from shape import (
    CAM,
    EYES,
    FOV,
    RINGS,
    SATELLITES,
    SQ,
    TARGET,
    TAU,
    H,
    W,
    headify,
    orbit_path,
    project,
    recent_days,
    ring_point,
    sprite_box,
)

ALL = ["body", "ring", "eyes", "lids", "tree", "tail", "cube", "sat"]


def look(pos, target):
    d = Vector(B(target) - B(pos))
    return Matrix.Translation(Vector(B(pos))) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()


def setup(scale, samples):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_denoising = True
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.max_bounces = 5
    c.diffuse_bounces = 2
    c.glossy_bounces = 2
    c.transparent_max_bounces = 8
    c.sample_clamp_indirect = 4.0
    s.cycles_curves.shape = "RIBBONS"
    s.render.resolution_x, s.render.resolution_y = int(W * scale), int(H * scale)
    s.render.film_transparent = True
    s.render.image_settings.color_mode = "RGBA"
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "Khronos PBR Neutral"
    s.view_settings.exposure = 0.35
    cam = bpy.data.cameras.new("cam")
    cam.sensor_fit = "VERTICAL"
    cam.angle = math.radians(FOV)
    ob = bpy.data.objects.new("cam", cam)
    ob.matrix_world = look(CAM, TARGET)
    s.collection.objects.link(ob)
    s.camera = ob
    w = bpy.data.worlds.new("w")
    s.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.34, 0.46, 0.62, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.42
    for name, pos, col, power, size in [
        ("key", (-4.2, 5.2, 5.0), (1.0, 0.93, 0.82), 520, 2.6),
        ("fill", (4.5, 1.2, 6.0), (0.62, 0.8, 1.0), 120, 5.0),
        ("rim", (4.2, 2.8, -4.6), (0.4, 1.0, 0.75), 900, 2.4),
        ("rim2", (-4.6, -0.6, -4.0), (0.35, 0.8, 1.0), 700, 2.4),
        ("under", (0, -5, 3), (0.2, 0.8, 0.5), 70, 4.0),
    ]:
        l = bpy.data.lights.new(name, "AREA")
        l.energy = power
        l.color = col
        l.shape = "DISK"
        l.size = size
        o = bpy.data.objects.new(name, l)
        o.matrix_world = look(np.array(pos), np.zeros(3))
        o.visible_glossy = name not in ("fill", "under")
        s.collection.objects.link(o)


def shoot(path, seen, shadow=(), crop=None, cut=(), full=False):
    """seen: layers the camera sees. shadow: layers it does not see, but that still cast shadows and bounce light.
    cut: layers that only cut their shape out of the picture (grass in front of the trunk).
    crop: draw only this box (in SVG pixels); full keeps the picture at full size around it."""
    s = bpy.context.scene
    for name in ALL:
        c = bpy.data.collections.get(name)
        if not c:
            continue
        on = name in seen or name in shadow or name in cut
        for o in c.objects:
            o.hide_render = not on
            o.visible_camera = name in seen or name in cut
            o.is_holdout = name in cut
    r = s.render
    r.use_border = bool(crop)
    r.use_crop_to_border = bool(crop) and not full
    if crop:
        x0, y0, x1, y1 = crop
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H
    r.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"  {os.path.basename(path)} {time.time() - t:.0f} s", flush=True)


def layout(blink, foot, height, tail, today):
    """Where things are in the finished picture, for everything the SVG adds and moves."""
    ang = -np.arange(48) / 48 * TAU
    D = np.linalg.norm(CAM)
    path = lambda pts: [[round(float(x), 2), round(float(y), 2), round(float(D / z), 3)] for x, y, z in project(pts)]
    P = lambda v: [round(float(c), 2) for c in project(v)[0][:2]]
    return dict(
        width=W,
        height=H,
        blink=blink,
        tree=P(foot),
        crown=P(foot + np.array([0, height * 0.72, 0])),
        crownR=round(float(height * 100), 1),
        tail=P(tail),
        today=P(today),
        air=[round(float(1.62 * H / 2 / math.tan(math.radians(FOV / 2)) / D * f), 1) for f in SQ[:2]],
        centre=P(np.zeros(3)),
        rings=[path(ring_point(R, ang)) for R in RINGS],
        orbits=[orbit_path(R, tx, tz, ang, D) for R, tx, tz in SATELLITES],
        sprite=dict(cube=24, sat=44),
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=float, default=2)
    ap.add_argument("--samples", type=int, default=56)
    ap.add_argument("--quality", type=float, default=1.0)
    ap.add_argument("--only", default="", help="layers to draw again: base,tree,tail,blink,cube,sat")
    a = ap.parse_args(argv)
    with open(a.data) as fh:
        planet = json.load(fh)
    os.makedirs(a.out, exist_ok=True)
    asleep = bool(planet["stats"]["asleep"])
    t0 = time.time()
    rng = np.random.default_rng(5)
    q = a.quality
    reset()
    setup(a.scale, a.samples)
    parts.make_body(q)
    parts.make_fur(rng, int(420000 * q))
    parts.make_ears(rng, int(42000 * q))
    parts.make_face(rng, asleep)
    today = parts.make_collar(recent_days(planet))
    parts.make_ground(rng, int(160000 * q), int(260 * q))
    parts.make_ring()
    tail = parts.make_tail(rng, int(42000 * q))
    base, hgt = parts.make_tree(rng, planet)
    parts.make_sprites()
    print(f"modelled in {time.time() - t0:.0f} s", flush=True)
    want = [w for w in a.only.split(",") if w]
    do = lambda n: not want or n in want
    f = lambda n: os.path.join(os.path.abspath(a.out), n + ".png")
    lid = "lids" if asleep else "eyes"
    ex = [project(headify(E[None]))[0] for E in EYES]
    m = 50
    box = [min(e[0] for e in ex) - m, min(e[1] for e in ex) - m, max(e[0] for e in ex) + m, max(e[1] for e in ex) + m]
    box = [round(v) for v in box]
    if do("base"):
        shoot(f("base"), ["body", "ring", lid], ["tree", "tail"])
    if do("tree"):
        x, y = project(base)[0][:2]
        r = hgt * 190
        shoot(
            f("tree"),
            ["tree"],
            cut=["body"],
            crop=[round(x - r), max(0, round(y - r * 1.6)), round(x + r), round(y + 24)],
            full=True,
        )
    if do("tail"):
        shoot(f("tail"), ["tail"], crop=[W // 2, H // 3, W, H], full=True)
    if do("blink") and not asleep:
        shoot(f("blink"), ["body", "ring", "lids"], ["tree"], box)
    if do("cube"):
        shoot(f("cube"), ["cube"], (), sprite_box(24))
    if do("sat"):
        shoot(f("sat"), ["sat"], (), sprite_box(44))
    lay = layout(box, base, hgt, tail, today)
    with open(os.path.join(a.out, "layout.json"), "w") as fh:
        json.dump(lay, fh)
    print(f"total {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
