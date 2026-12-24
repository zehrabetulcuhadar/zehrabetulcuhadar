"""The parts of the planet: head, fur, ears, face, collar, grass, rings, tail and tree.

Everything is made from code and one random generator with a fixed seed: the same data always gives the same planet.
"""

import math

import bpy
import numpy as np
from build import B, grid_faces, hairs, material, mesh, place, rounded_cube, strands, tube
from mathutils import Matrix, Vector
from shape import (
    BAND,
    EAR_AX,
    EYE_R,
    EYES,
    NOSE,
    RINGS,
    TAU,
    TODAY_LON,
    WEEKS,
    box_r,
    headify,
    lin,
    ll,
    mix,
    noise,
    normals_of,
    project,
    ring_point,
    sm,
    spline,
    surface,
    unit,
)

LEVELS = ["#20312b", "#0f5a31", "#12853f", "#2fb950", "#56e86f"]  # no commits, then the four levels of GitHub


def random_dirs(rng, n):
    return unit(rng.normal(size=(n, 3)))


def make_body(quality):
    """The head: a cube of quads pushed out to the surface, so there are no poles."""
    n = int(420 * quality)
    s = np.tan(np.linspace(-1, 1, n) * math.pi / 4)
    a, b = np.meshgrid(s, s)
    o = np.ones_like(a)
    pts, faces = [], []
    for k, f in enumerate([(a, b, o), (-a, b, -o), (o, b, -a), (-o, b, a), (a, o, -b), (a, -o, b)]):
        pts.append(unit(np.stack(f, -1).reshape(-1, 3)))
        faces.append(grid_faces(n, n) + k * n * n)
    v = np.concatenate(pts)
    S = surface(v)
    m = material("body", attr="col", rough=0.82, bump=0.5, bump_scale=38, emit=1.0, emit_attr="glow")
    mesh("body", headify(v, S["e"]), np.concatenate(faces), "body", m, S["col"], {"glow": S["water"] * 0.55})


def make_fur(rng, n):
    m = material("fur", attr="col", rough=0.55, sheen=0.2)
    v = random_dirs(rng, n)
    v = v[v[:, 2] > -0.55]
    S = surface(v)
    keep = (S["fur"] > rng.random(len(v))) & (S["ear"] < 0.6)
    a = np.arccos(np.clip((v * ll(-0.05, 0.0)).sum(-1), -1, 1))
    keep &= ~((np.abs(v[:, 0]) < 0.1) & (np.abs(S["lat"] + 0.035) < 0.055) & (v[:, 2] > 0))
    v = v[keep]
    e = S["e"][keep]
    col = S["col"][keep]
    a = a[keep]
    nr = normals_of(v)
    flow = unit(v - NOSE * (v @ NOSE)[:, None] + 1e-6) + np.array([0, -0.25, 0]) + 0.22 * rng.normal(size=v.shape)
    flow = flow - nr * (flow * nr).sum(-1, keepdims=True)
    L = (0.026 + 0.022 * sm(0.12, 0.5, a)) * (0.7 + 0.6 * rng.random(len(v)))
    col = np.clip(col * (1.15 + 0.75 * rng.random((len(v), 1))), 0, 1)
    hairs(
        "fur",
        strands(rng, headify(v, e), unit(nr * 0.55 + flow * 0.8), L, flow * 0.5 - nr * 0.15),
        np.array([0.0016, 0.0015, 0.0013, 0.0009, 0.0002]),
        "body",
        m,
        col,
    )


def make_ears(rng, n):
    m = material("ear", attr="col", rough=0.8, bump=0.3)
    mf = bpy.data.materials["fur"]
    for s, ax in zip((-1, 1), EAR_AX):
        e = unit(ax)
        side = unit(np.cross(e, [0, 0, 1.0]))
        side = side * np.sign(side[0])
        fwd = unit(np.cross(side, e))
        fwd = fwd * np.sign(fwd[2])
        nu, nv = 160, 90
        th = np.linspace(0, TAU, nu, endpoint=False)
        h = np.linspace(0, 1, nv) ** 0.9

        def shape(th, h, s=s, e=e, side=side, fwd=fwd):
            """Point on the ear at angle th around it and height h; is it on the inside; how far off the middle."""
            wd = 0.41 * np.clip(1 - h**1.4, 0, 1) ** 0.8
            dp = 0.17 * np.clip(1 - h**1.6, 0, 1) ** 0.7
            x = np.cos(th)
            q = np.abs(x)
            front = np.sin(th) > 0
            rim = 0.5 * np.sqrt(np.clip(1 - ((q - 0.86) / 0.14) ** 2, 0, 1))
            dish = -0.62 * np.clip(1 - (q / 0.74) ** 2, 0, 1) ** 0.8
            z = np.where(front, np.where(q > 0.74, rim, dish), np.sin(th))
            lift = 0.64 * h
            p = (
                headify(e[None])[0] * 0.8
                + e * (lift[..., None] + 0.02)
                + side * (wd * x)[..., None]
                + fwd * (dp * z - 0.05 * h**2)[..., None]
            )
            p = p + side * s * (0.05 * h**2)[..., None]
            inner = front & (q < 0.8)
            return p, inner, q

        T, Hh = np.meshgrid(th, h)
        p, inner, q = shape(T, Hh)
        base = np.broadcast_to(lin("#343a42"), p.shape).copy()
        base = mix(base, lin("#b07a80"), inner * sm(0.82, 0.6, q))
        base = mix(base, lin("#2a1f24"), inner * sm(0.5, 0, q) * sm(0.75, 0.1, Hh) * 0.75)
        mesh(
            "ear",
            p.reshape(-1, 3),
            grid_faces(nu, nv, True)[:, ::-1] if s > 0 else grid_faces(nu, nv, True),
            "body",
            m,
            base.reshape(-1, 3),
        )
        # fur on the outside and the rim, pale tufts inside
        tt, hh = rng.random(n) * TAU, rng.random(n) ** 1.15 * 0.985
        P, inn, qq = shape(tt, hh)
        d = 1e-3
        dt = shape(tt + d, hh)[0] - P
        dh = shape(tt, np.minimum(hh + d, 1))[0] - P
        nr = np.cross(dt, dh)
        nr = unit(nr + 1e-12)
        cen = headify(e[None])[0] * 0.8 + e * (0.64 * hh[:, None])
        nr = nr * np.sign((nr * (P - cen)).sum(-1, keepdims=True))
        nr[inn] = nr[inn] * np.sign((nr[inn] @ fwd))[:, None]
        k = ~inn | (rng.random(n) < 0.25)
        P, nr, inn2 = P[k], nr[k], inn[k]
        up = unit(dh[k] + 1e-9) + 0.2 * rng.normal(size=P.shape)
        L = np.where(inn2, 0.03, 0.042) * (0.6 + 0.7 * rng.random(len(P)))
        col = np.where(inn2[:, None], lin("#b98a90"), lin("#4b525c")) * (0.7 + 0.8 * rng.random((len(P), 1)))
        hairs(
            "earfur",
            strands(rng, P, unit(nr * 0.5 + up * 0.8), L, up * 0.4),
            np.array([0.0017, 0.0016, 0.0013, 0.0009, 0.0002]),
            "body",
            mf,
            np.clip(col, 0, 1),
        )
        nt = n // 40
        tt = rng.uniform(0.18, 0.82, nt) * math.pi
        hh = rng.uniform(0.0, 0.22, nt)
        P = shape(tt, hh)[0]
        up = e + 0.45 * side * rng.normal(size=(nt, 1)) + fwd * rng.uniform(0.25, 0.75, (nt, 1))
        hairs(
            "tuft",
            strands(
                rng, P, unit(up), rng.uniform(0.1, 0.2, nt), fwd * 0.15 + side * 0.25 * rng.normal(size=(nt, 1)), 7
            ),
            np.linspace(0.0024, 0.0003, 7),
            "body",
            mf,
            lin("#aeb6bf") * (0.6 + 0.5 * rng.random((nt, 1))),
        )


def make_face(rng, asleep):
    """Eyes in two sets: 'eyes' (open) and 'lids' (closed), so the blink is only a matter of visibility."""
    eye = material("eye", attr="col", rough=0.12, coat=1.0, emit=0.55)
    white = material("spark", "#ffffff", emit=3.2)
    lid = material("lid", "#4a515b", rough=0.8)
    line = material("lash", "#0a0c0f", rough=0.5)
    glowline = material("sleepline", "#5ff0b4", emit=2.2)
    fur = bpy.data.materials["fur"]
    for s, E in zip((-1, 1), EYES):
        z = unit(normals_of(E[None])[0] * 0.8 + np.array([0, 0, 0.45]))
        x = unit(np.cross([0, 1, 0], z))
        y = np.cross(z, x)
        c = headify(E[None], np.array([0.93]))[0]
        nr, na = 150, 220
        r = np.linspace(0, 1, nr)
        a = np.arange(na) / na * TAU
        R, A = np.meshgrid(a, r)
        ang, rad = R, A
        rx, ry, dz = EYE_R * 1.0, EYE_R * 1.12, 0.1
        P = (
            c
            + x * (rx * rad * np.cos(ang))[..., None]
            + y * (ry * rad * np.sin(ang))[..., None]
            + z * (dz * np.sqrt(np.clip(1 - rad**2, 0, 1)))[..., None]
        )
        u, w = rad * np.cos(ang), rad * np.sin(ang)
        fib = 0.5 + 0.5 * np.sin(ang * 46 + 3 * np.sin(ang * 7))
        pup = np.hypot(u / 0.5, w / 0.62)
        col = mix(np.broadcast_to(lin("#1fae92"), P.shape).copy(), lin("#a9ffe0"), sm(0.4, -0.9, w) * 0.9)
        col = mix(col, lin("#eafff7"), sm(1.45, 1.0, pup) * fib * 0.45)
        col = mix(col, lin("#0b5a50"), sm(0.72, 0.95, rad) * 0.85)
        col = mix(col, lin("#04110f"), sm(0.93, 0.985, rad))
        col = mix(col, lin("#020807"), sm(1.04, 0.96, pup))
        col = mix(col, lin("#0d4b48"), sm(0.98, 0.3, pup) * sm(0.1, -0.6, w) * 0.55)
        mesh("eye", P.reshape(-1, 3), grid_faces(na, nr, True), "eyes", eye, col.reshape(-1, 3))
        for du, dw, sz in [(-0.3, 0.38, 0.062), (0.24, -0.3, 0.032), (0.33, 0.22, 0.017)]:
            q = c + x * du * rx + y * dw * ry + z * (dz * math.sqrt(max(0, 1 - du * du - dw * dw)) + 0.003)
            t = np.linspace(0, TAU, 40, endpoint=False)
            disc = np.concatenate([q[None], q + (x * np.cos(t)[:, None] + y * np.sin(t)[:, None] * 1.12) * sz * 0.95])
            f = np.array([[0, 1 + i, 1 + (i + 1) % 40] for i in range(40)])
            mesh("spark", disc, f, "eyes", white)
        # eyeliner: a soft dark ring that thickens at the outer upper corner
        t = np.linspace(0, TAU, 90)
        ring = c + x * (rx * 1.02 * np.cos(t))[:, None] + y * (ry * 1.02 * np.sin(t))[:, None] + z * 0.012
        tube("liner", ring, 0.011 + 0.011 * np.clip(np.sin(t) * 0.8 + s * np.cos(t) * 0.5, 0, 1), "body", line, 10)
        # closed: a furry lid and one curved line, dark in a blink and glowing while asleep
        P2 = (
            c
            + x * (rx * 1.04 * rad * np.cos(ang))[..., None]
            + y * (ry * 1.04 * rad * np.sin(ang))[..., None]
            + z * ((dz + 0.012) * np.sqrt(np.clip(1 - rad**2, 0, 1)))[..., None]
        )
        mesh("lid", P2.reshape(-1, 3), grid_faces(na, nr, True), "lids", lid)
        k = 5200
        rr, aa = np.sqrt(rng.random(k)) * 1.02, rng.random(k) * TAU
        hz = np.sqrt(np.clip(1 - rr**2, 0, 1))
        root = (
            c
            + x * (rx * rr * np.cos(aa))[:, None]
            + y * (ry * rr * np.sin(aa))[:, None]
            + z * ((dz + 0.01) * hz)[:, None]
        )
        nrm = unit(z + (x * np.cos(aa)[:, None] + y * np.sin(aa)[:, None]) * (rr * 0.6)[:, None])
        dn = -y * 0.6 + x * s * 0.3 + 0.2 * rng.normal(size=(k, 3))
        hairs(
            "lidfur",
            strands(rng, root, unit(nrm * 0.5 + dn), 0.03 * (0.7 + 0.6 * rng.random(k)), dn * 0.3),
            np.array([0.0016, 0.0015, 0.0013, 0.0009, 0.0002]),
            "lids",
            fur,
            np.clip(lin("#3c434c") * (1.15 + 0.75 * rng.random((k, 1))), 0, 1),
        )
        t = np.linspace(-1, 1, 40)
        arc = (
            c
            + x * (rx * 0.86 * t)[:, None]
            + y * (ry * (-0.42 + 0.34 * t**2))[:, None]
            + z * ((dz + 0.03) * np.sqrt(np.clip(1 - (t * 0.86) ** 2 - 0.1, 0, 1)) + 0.012)[:, None]
        )
        tube(
            "lidline",
            arc,
            0.013 * np.sqrt(np.clip(1.02 - t**2, 0, 1)) + 0.003,
            "lids",
            glowline if asleep else line,
            10,
        )
    # nose, mouth, whiskers
    c = headify(NOSE[None], np.array([1.045]))[0]
    nu, nv = 60, 40
    A, L = np.meshgrid(np.arange(nu) / nu * TAU, np.linspace(-math.pi / 2, math.pi / 2, nv))
    X, Y, Z = np.cos(L) * np.cos(A), np.cos(L) * np.sin(A), np.sin(L)
    wide = 0.058 * (1 + 0.3 * Y)
    mesh(
        "nose",
        (c + np.stack([X * wide, Y * 0.036, Z * 0.034], -1)).reshape(-1, 3),
        grid_faces(nu, nv, True),
        "body",
        material("nose", "#f58aa8", rough=0.3, coat=0.6, sss=0.3),
    )
    for s in (-1, 1):
        t = np.linspace(0, 1, 40)
        la = -0.018 - 0.058 * np.sin(t * math.pi * 0.92) ** 0.8
        lo = s * 0.118 * t
        v = ll(la, lo)
        tube("mouth", headify(v, surface(v)["e"] + 0.012), 0.0075 * np.sqrt(1.05 - t), "body", line, 8)
    wh = material("whisker", "#eef4f8", rough=0.3, emit=0.35)
    P = []
    for s in (-1, 1):
        for k, (la, up) in enumerate([(-0.0, 0.2), (-0.045, 0.03), (-0.09, -0.13)]):
            root = headify(ll([la], [s * 0.2]), np.array([1.03]))[0]
            t = np.linspace(0, 1, 16)[:, None]
            P.append(root + np.array([s * 0.62, up, 0.16]) * t + np.array([s * 0.02, -0.1 - 0.02 * k, -0.2]) * t**2)
    hairs("whiskers", np.array(P), np.linspace(0.0052, 0.0008, 16), "body", wh, np.ones((6, 3)))


def make_collar(days):
    """A cube per day of the last 53 weeks, taller and brighter on busy days. Today is white and sits at the front;
    the weeks before it run back around the neck. Returns where today is."""
    mats = [material("day0", LEVELS[0], rough=0.35, coat=0.4)] + [
        material(f"day{i}", LEVELS[i], rough=0.3, coat=0.5, emit=[0, 0.3, 0.55, 0.8, 1.1][i]) for i in range(1, 5)
    ]
    cubes = [rounded_cube(f"cube{i}", m) for i, m in enumerate(mats)]
    now = rounded_cube("cubeToday", material("today", "#ffffff", rough=0.3, emit=1.6))
    for dow, week_back, lv, is_today in days:
        lon = TODAY_LON - week_back / WEEKS * TAU
        lat = BAND + (3 - dow) * 0.071
        v = ll(lat, lon)
        h = [0.02, 0.065, 0.1, 0.14, 0.18][lv]
        p = headify(v[None], np.array([0.985]))[0]
        nr = normals_of(v[None])[0]
        w = 0.094 * (box_r(v[None])[0])
        place(
            "day",
            now if is_today else cubes[lv],
            p + nr * h / 2,
            nr,
            (w, 0.061, h if not is_today else max(h, 0.09)),
            "body",
        )
        if is_today:
            at = p + nr * 0.09
    return at


def make_ground(rng, n_grass, n_bush):
    """Grass on every island, bushes and small trees in groves."""
    g = material("grass", attr="col", rough=0.6)
    v = random_dirs(rng, n_grass)
    v[: n_grass // 3] = unit(np.array([0, 1.0, 0.08]) + rng.normal(size=(n_grass // 3, 3)) * 0.24)
    v = v[v[:, 2] > -0.6]
    S = surface(v)
    k = (S["isl"] > 0.6) & (S["water"] < 0.1)
    v, e, pole = v[k], S["e"][k], S["pole"][k]
    nr = normals_of(v)
    d = 0.35 * rng.normal(size=v.shape)
    L = np.where(pole > 0.5, 0.055, 0.03) * (0.55 + 0.8 * rng.random(len(v)))
    tone = rng.random((len(v), 1)) * 0.6 + 0.4 * (0.5 + 0.5 * noise(v * 9)[:, None])
    col = lin("#2c7a2f") * (1 - tone) + lin("#a5e35c") * tone
    hairs(
        "grass",
        strands(rng, headify(v, e), unit(nr + d), L, d * 0.5),
        np.array([0.0034, 0.003, 0.0024, 0.0015, 0.0003]),
        "body",
        g,
        col,
    )
    # bushes: little clouds of leaf-green lumps, grown in groves
    leaf = [
        material(f"bush{i}", c, rough=0.75, bump=1.0, bump_scale=26)
        for i, c in enumerate(["#2f7d33", "#3f9a3d", "#58b047"])
    ]
    lumps = []
    for i in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
        ob = bpy.context.object
        me = ob.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co *= (1 + 0.16 * noise(co * 3 + i * 9) + 0.1 * noise(co * 8 + i))[:, None]
        me.vertices.foreach_set("co", co.ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.materials.append(leaf[i])
        bpy.data.objects.remove(ob)
        lumps.append(me)
    v = random_dirs(rng, 60000)
    v = v[v[:, 2] > -0.5]
    S = surface(v)
    grove = noise(v * 4.5 + 60)
    k = np.flatnonzero((S["isl"] > 0.9) & (S["water"] < 0.01) & (S["pole"] < 0.1) & (grove > 0.12))[:n_bush]
    nr = normals_of(v[k])
    for d, e, no in zip(v[k], S["e"][k], nr):
        s = rng.uniform(0.016, 0.04)
        place(
            "bush",
            lumps[rng.integers(3)],
            headify(d[None], np.array([e]))[0] + no * s * 0.8,
            no,
            (s, s, s * rng.uniform(0.9, 1.4)),
            "body",
            rng.normal(size=3),
        )
    # a few flowers on top
    f = [material("petal0", "#ffffff", emit=0.4), material("petal1", "#ff9ec4", emit=0.4)]
    v = unit(np.array([0, 1.0, 0.22]) + rng.normal(size=(46, 3)) * 0.2)
    S = surface(v)
    for d, e, p in zip(v, S["e"], S["pole"]):
        if p > 0.8:
            s = rng.uniform(0.006, 0.011)
            lm = lumps[0].copy()
            lm.materials[0] = f[rng.integers(2)]
            place(
                "flower",
                lm,
                headify(d[None], np.array([e]))[0] + d * 0.05,
                d,
                (s, s, s * 0.7),
                "body",
                rng.normal(size=3),
            )


def make_ring():
    """Thin data rings. The cubes that travel along them are animated in the SVG."""
    a = np.linspace(0, TAU, 400)
    for name, R, r, col, em in [
        ("ring1", RINGS[0], 0.0085, "#6df2a8", 1.9),
        ("ring2", RINGS[1], 0.0045, "#3fdc80", 1.1),
        ("ring3", RINGS[2], 0.003, "#2fae63", 0.8),
    ]:
        m = material(name, col, emit=em)
        tube(name, ring_point(R, a), r, "ring", m, 8)
        for k in range(7 if name != "ring3" else 4):
            t = k / 7 * TAU + R * 3
            c = np.linspace(0, TAU, 24)
            rr = 0.03 if name == "ring1" else 0.02
            q = ring_point(
                np.hypot(R * np.cos(t) + rr * np.cos(c), R * np.sin(t) + rr * np.sin(c)),
                np.arctan2(R * np.sin(t) + rr * np.sin(c), R * np.cos(t) + rr * np.cos(c)),
            )
            tube("dot", q, 0.006, "ring", m, 8)


def make_tail(rng, n):
    """A striped tail with a pale tip, curling up behind the ring. Returns where it starts."""
    fur = bpy.data.materials["fur"]
    m = material("tail", attr="col", rough=0.8, bump=0.3)
    p = spline(
        [
            (0.3, -0.62, -0.7),
            (0.75, -0.98, -0.86),
            (1.22, -0.98, -0.8),
            (1.52, -0.62, -0.72),
            (1.5, -0.2, -0.7),
            (1.3, 0.02, -0.7),
            (1.17, -0.08, -0.68),
        ],
        160,
    )
    u = np.linspace(0, 1, 160)
    r = (0.15 - 0.05 * u) * np.sqrt(np.clip((1.012 - u) / 0.1, 0, 1))
    _, N, M, t = tube("tail", p, r, "tail", m, 40, lambda q: np.broadcast_to(lin("#3a414a"), q.shape))
    i = rng.integers(0, 158, n)
    a = rng.random(n) * TAU
    nr = N[i] * np.cos(a)[:, None] + M[i] * np.sin(a)[:, None]
    root = p[i] + nr * r[i][:, None]
    stripe = 0.5 + 0.5 * np.sin(u[i] * 46)
    d = t[i] + 0.22 * rng.normal(size=(n, 3))
    tip = sm(0.84, 0.9, u[i])
    col = mix(lin("#3a424c") * (1 + 0.8 * rng.random((n, 1))), lin("#7a8592"), stripe * 0.55)
    col = mix(col, lin("#cfd6dd"), tip * 0.85)
    hairs(
        "tailfur",
        strands(rng, root, unit(nr * 0.6 + d * 0.8), 0.06 * (0.6 + 0.7 * rng.random(n)), d * 0.35),
        np.array([0.0021, 0.002, 0.0016, 0.001, 0.0003]),
        "tail",
        fur,
        np.clip(col, 0, 1),
    )
    return p[0]


def make_tree(rng, planet):
    """A leafy twig for every active day of the year, so a quiet year is a sapling and a busy one a full crown.
    Returns the foot of the trunk and the height."""
    y = planet["years"][-1]
    start = np.datetime64(f"{y['year']}-01-01")
    act = [(i, d) for i, d in enumerate(y["days"]) if d[0] > 0]
    n = len(act)
    size = 0.68 + 0.32 * min(1, (n / 150) ** 0.6)
    bark = material("bark", "#8a6142", rough=0.85, bump=1.0, bump_scale=22)
    leaf = [
        material(f"leaf{i}", c, rough=0.45, emit=e)
        for i, (c, e) in enumerate(
            [("#2f9e44", 0.12), ("#2f9e44", 0.16), ("#3fbf55", 0.28), ("#5fe070", 0.6), ("#8dff9a", 1.3)]
        )
    ]
    base = headify(np.array([[0.0, 1.0, 0.04]]) / np.linalg.norm([0, 1, 0.04]), np.array([1.02]))[0]
    hgt = 0.76 * size
    trunk = (
        base
        + spline([(0, -0.03, 0), (0.03, 0.22, 0.02), (-0.03, 0.5, -0.01), (0.03, 0.8, 0.02), (0, 1.0, 0)], 60) * hgt
    )
    tube(
        "trunk",
        trunk,
        0.062 * size * (1 - 0.8 * np.linspace(0, 1, 60)) * (1 + 0.9 * np.exp(-np.linspace(0, 1, 60) * 16)),
        "tree",
        bark,
        16,
    )
    for k in range(6):
        a = k / 6 * TAU + 0.3
        tube(
            "root",
            base
            + spline(
                [
                    (0, 0.05, 0),
                    (0.07 * math.cos(a), 0.01, 0.07 * math.sin(a)),
                    (0.16 * math.cos(a), -0.035, 0.16 * math.sin(a)),
                ],
                14,
            )
            * size,
            np.linspace(0.026, 0.005, 14) * size,
            "tree",
            bark,
            8,
        )
    months = {}
    for i, d in act:
        months.setdefault(int(str(start + np.timedelta64(i, "D"))[5:7]), []).append(d)
    # quiet years still get a crown shape: twigs are shared out over at least five branches
    twigs = [d for m in sorted(months) for d in months[m]]
    nb = max(5, min(12, len(months) + 3))
    twigs += [[0, 0]] * (nb - len(twigs))  # and in January every branch still has its buds
    per = [twigs[k::nb] for k in range(nb)]
    L = [[] for _ in range(5)]
    big = max(1, max(len(p) for p in per))
    for b, ds in enumerate(per):
        u = 0.36 + 0.6 * b / (nb - 1)
        org = trunk[int(u * 59)]
        az = b * 2.39996 + 0.5
        el = 0.3 + 0.75 * b / (nb - 1)
        ln = hgt * (0.7 - 0.24 * b / (nb - 1)) * (0.8 + 0.2 * len(ds) / big)
        dr = np.array([math.cos(az) * math.cos(el), math.sin(el), math.sin(az) * math.cos(el)])
        br = org + spline([(0, 0, 0), dr * 0.5 + [0, 0.03, 0], dr + [0, 0.16, 0]], 30) * ln
        tube("branch", br, np.linspace(0.024, 0.006, 30) * size, "tree", bark, 8)
        for j, d in enumerate(ds):
            f = 0.35 + 0.65 * (j + 0.7) / len(ds)
            o = br[min(29, int(f * 29))]
            a = j * 2.4 + b
            td = unit(dr * 0.7 + np.array([math.cos(a), 0.55, math.sin(a)]) * 0.8)
            tl = hgt * rng.uniform(0.14, 0.24)
            tw = o + spline([(0, 0, 0), td * 0.55, td + [0, 0.12, 0]], 12) * tl
            tube("twig", tw, np.linspace(0.007, 0.0025, 12) * size**0.5, "tree", bark, 6)
            for _ in range(int((22 + 7 * d[1]) * (1 if n > 60 else 1.7))):
                g = rng.random() ** 0.7
                pos = tw[int(g * 11)] + rng.normal(size=3) * 0.026
                nrm = unit(rng.normal(size=3) * 0.7 + np.array([0, 0.7, 0.5]))
                L[d[1] if rng.random() < 0.55 else max(1, d[1] - 1)].append(
                    (pos, nrm, unit(td + rng.normal(size=3) * 0.8), rng.uniform(0.75, 1.25))
                )
    # leaves as one mesh per brightness: a pointed, slightly folded blade
    prof = np.array(
        [
            [0, 0, 0],
            [0.32, 0.3, 0.07],
            [0.36, 0.55, 0.08],
            [0.2, 0.82, 0.05],
            [0, 1.08, -0.03],
            [-0.2, 0.82, 0.05],
            [-0.36, 0.55, 0.08],
            [-0.32, 0.3, 0.07],
            [0, 0.3, 0],
            [0, 0.55, 0],
            [0, 0.82, 0],
        ]
    )
    tri = np.array(
        [
            [0, 1, 8],
            [1, 2, 9],
            [1, 9, 8],
            [2, 3, 10],
            [2, 10, 9],
            [3, 4, 10],
            [0, 8, 7],
            [7, 8, 9],
            [7, 9, 6],
            [6, 9, 10],
            [6, 10, 5],
            [5, 10, 4],
        ]
    )
    for lv, items in enumerate(L):
        if not items:
            continue
        P, F = [], []
        for k, (pos, nz, ty, s) in enumerate(items):
            tx = unit(np.cross(ty, nz))
            nz = np.cross(tx, ty)
            P.append(pos + (prof[:, :1] * tx + prof[:, 1:2] * ty + prof[:, 2:] * nz) * 0.043 * s * (0.8 + 0.2 / size))
            F.append(tri + k * len(prof))
        mesh(f"leaves{lv}", np.concatenate(P), np.concatenate(F), "tree", leaf[lv])
    return base, hgt * fit_tree(base)


def fit_tree(base, top=30):
    """However much was committed, the crown stays inside the picture: too tall a tree is scaled down from its foot."""
    obs = bpy.data.collections["tree"].objects
    pts = []
    for o in obs:
        co = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", co)
        pts.append(co.reshape(-1, 3)[:, [0, 2, 1]] * [1, 1, -1])
    pts = np.concatenate(pts)
    k = 1.0
    while project(base + (pts - base) * k)[:, 1].min() < top:
        k *= 0.98
    foot = Vector(B(base))
    m = Matrix.Translation(foot) @ Matrix.Scale(k, 4) @ Matrix.Translation(-foot)
    for o in obs:
        o.matrix_world = m
    return k


def make_sprites():
    """A satellite and a data cube, each rendered on its own and moved by the SVG."""
    c = rounded_cube("ringcube", material("ringcube", "#3fd46a", rough=0.3, coat=0.5, emit=0.35), 0.13)
    place("cube", c, (0, 0, 0), (0.75, 0.7, 1), (0.1, 0.1, 0.1), "cube")
    body = material("sat", "#d9dee4", rough=0.3, metal=0.8)
    gold = material("gold", "#e0b054", rough=0.35, metal=0.8)
    pan = material("panel", "#1c3f86", rough=0.25, coat=0.8, emit=0.18)
    fr = material("frame", "#b8c4d2", rough=0.4, metal=0.6)
    n = unit(np.array([0.25, 0.5, 1.0]))
    rt = unit(np.cross([0.28, 1, 0], n))
    up = np.cross(n, rt)
    P = lambda x, y, z: rt * x + up * y + n * z
    box = lambda m, c, s, b=0.1: place("box", rounded_cube("b", m, b), c, n, s, "sat", up)
    tube("can", np.array([P(0, -0.055, 0), P(0, 0.055, 0)]), 0.04, "sat", body, 32)
    tube("belt", np.array([P(0, -0.02, 0), P(0, 0.02, 0)]), 0.043, "sat", gold, 32)
    for s in (-1, 1):
        tube("arm", np.array([P(s * 0.03, 0, 0), P(s * 0.08, 0, 0)]), 0.006, "sat", fr, 10)
        box(fr, P(s * 0.155, 0, -0.004), (0.156, 0.088, 0.006), 0.02)
        for i in range(4):
            for j in range(2):
                box(pan, P(s * (0.155 + (i - 1.5) * 0.037), (j - 0.5) * 0.04, 0.002), (0.034, 0.037, 0.006), 0.03)
    t = np.linspace(0, 1, 14)
    A, R = np.meshgrid(np.arange(40) / 40 * TAU, t)
    q = (
        P(0, 0.1, 0.0)
        + (rt * (np.cos(A) * R * 0.042)[..., None] + n * (np.sin(A) * R * 0.042)[..., None])
        + up * (R**2 * 0.02)[..., None]
    )
    mesh("dish", q.reshape(-1, 3), grid_faces(40, 14, True), "sat", body)
    tube("mast", np.array([P(0, 0.05, 0), P(0, 0.135, 0)]), 0.004, "sat", fr, 8)
