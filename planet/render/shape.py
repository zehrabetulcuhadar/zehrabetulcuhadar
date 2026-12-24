"""The shape of the planet and the camera that looks at it: plain numbers, no Blender, so it can be tested alone.

Coordinates are x right, y up, z towards the viewer. A "direction" is a unit vector from the planet's centre.
"""

import math

import numpy as np

TAU = math.tau
W, H = 960, 660  # size of the picture in SVG pixels
CAM, TARGET, FOV = np.array([1.2, 1.3, 7.0]), np.array([0.13, 0.3, 0.0]), 31.0  # where the picture is taken from
BAND = -0.47  # latitude of the collar, just under the chin
WEEKS = 53
TODAY_LON = 0.5  # today's cube sits a little to the right of the chin
SQ = np.array([1.08, 0.95, 1.0])  # the head is a little wider than tall
BOXP = 2.6  # and a little square: superellipse exponent
FACE_LAT, EYE_LAT, EYE_LON, EYE_R = 0.1, 0.2, 0.43, 0.2
RINGS = (1.53, 1.67, 1.79)  # radius of the three data rings
# radius and two tilts of the satellite orbits; low in front, so they never cross the face
SATELLITES = (
    (2.25, 0.36, -0.2),
    (2.4, 0.24, 0.16),
    (2.1, 0.42, 0.05),
)

# --------------------------------------------------------------------------------------- small helpers


def lin(hexs):
    """Hex colour -> linear RGB."""
    c = np.array([int(hexs[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def sm(a, b, x):
    """Smooth step from 0 at a to 1 at b."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def ll(lat, lon):
    """Latitude and longitude (radians) -> direction; (0, 0) looks at the viewer."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    return np.stack([np.cos(lat) * np.sin(lon), np.sin(lat) * np.ones_like(lon), np.cos(lat) * np.cos(lon)], -1)


def mix(c, d, k):
    return c + (np.asarray(d) - c) * np.asarray(k)[..., None]


def spline(points, n):
    """Catmull-Rom through the points, n samples."""
    P = np.asarray(points, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    u = np.linspace(0, len(P) - 3, n)
    i = np.minimum(u.astype(int), len(P) - 4)
    f = (u - i)[:, None]
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3)


_P = np.random.default_rng(7).permutation(256)
_P = np.concatenate([_P, _P])
_G = unit(np.random.default_rng(8).normal(size=(256, 3)))


def noise(p):
    """Gradient noise, about -1..1."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    i &= 255
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _P[_P[_P[i[..., 0] + dx & 255] + (i[..., 1] + dy & 255)] + (i[..., 2] + dz & 255)]
                g = _G[h]
                d = (g * (f - np.array([dx, dy, dz]))).sum(-1)
                w = (
                    (u[..., 0] if dx else 1 - u[..., 0])
                    * (u[..., 1] if dy else 1 - u[..., 1])
                    * (u[..., 2] if dz else 1 - u[..., 2])
                )
                out = out + d * w
    return out * 1.6


def fbm(p, octaves=5, gain=0.5):
    s, a = 0, 1.0
    for _ in range(octaves):
        s = s + a * noise(p)
        p = p * 2.03 + 11.3
        a *= gain
    return s


# ------------------------------------------------------------------------ the head and what lies on it

EYES = ll([EYE_LAT, EYE_LAT], [-EYE_LON, EYE_LON])
BLUSH = ll([-0.02, -0.02], [-0.66, 0.66])
FACE = ll(FACE_LAT, 0.0)
NOSE = ll(0.035, 0.0)
EAR_AX = [np.array([s * math.sin(0.68), math.cos(0.68), 0.06]) for s in (-1, 1)]
ISLES = [
    (0.62, 0.98, 0.30),
    (0.16, 1.3, 0.24),
    (0.66, -1.02, 0.34),
    (0.12, -1.36, 0.22),
    (-1.02, 0.55, 0.34),
    (-1.0, -0.75, 0.3),
    (0.5, 2.2, 0.5),
    (0.2, -2.4, 0.5),
    (-0.95, 2.4, 0.4),
]
RIVERS = [
    [
        (1.16, 0.5),
        (0.98, 0.5),
        (0.84, 0.66),
        (0.7, 0.6),
        (0.56, 0.74),
        (0.42, 0.72),
        (0.28, 0.9),
        (0.1, 0.93),
        (-0.08, 1.06),
    ],
    [(0.28, 0.9), (0.24, 1.06), (0.12, 1.12)],
    [(1.16, -0.55), (1.0, -0.52), (0.88, -0.62), (0.76, -0.56), (0.66, -0.66)],
    [(-0.8, 0.35), (-0.92, 0.28), (-1.05, 0.38), (-1.2, 0.3)],
    [(0.5, -1.12), (0.34, -1.02), (0.2, -1.12), (0.0, -1.08)],
]
LAKES = [(0.6, -0.68, 0.085), (-0.02, 1.1, 0.06)]


def box_r(v):
    return (np.abs(v) ** BOXP).sum(-1) ** (-1 / BOXP)


def headify(v, e=1.0):
    """Direction (unit vectors) -> point on the rounded-square head, pushed out by the factor e."""
    return v * SQ * (box_r(v) * e)[..., None]


def normals_of(v, h=0.004):
    """Surface normal of the smooth head (bumps ignored), good enough for strands and objects."""
    t1 = unit(np.cross(v, np.where(np.abs(v[..., 1:2]) < 0.9, [[0.0, 1.0, 0.0]], [[1.0, 0.0, 0.0]])))
    t2 = np.cross(v, t1)
    p = lambda d: headify(unit(d))
    n = np.cross(p(v + t1 * h) - p(v - t1 * h), p(v + t2 * h) - p(v - t2 * h))
    n = unit(n)
    return n * np.sign((n * v).sum(-1, keepdims=True))


def river_depth(v):
    """How far inside a river (0..1.x) each direction is; rivers widen downstream."""
    out = np.zeros(len(v), np.float32)
    for r in RIVERS:
        n = 26 * len(r)
        p = spline(r, n)
        d = ll(p[:, 0], p[:, 1]).astype(np.float32)
        wd = (np.linspace(0.011, 0.024, n) if len(r) > 3 else np.linspace(0.015, 0.006, n)).astype(np.float32)
        near = np.flatnonzero((v @ unit(d.mean(0))) > 0.55)
        for k in range(0, len(near), 100000):
            j = near[k : k + 100000]
            a = np.sqrt(np.maximum(0, 2 - 2 * (v[j].astype(np.float32) @ d.T)))
            out[j] = np.maximum(out[j], (1.9 - a / wd).max(1))
    return np.clip(out, 0, 1.9)


def surface(v):
    """Everything the planet knows about a direction: height, colour and what grows there."""
    lat = np.arcsin(np.clip(v[..., 1], -1, 1))
    warp = np.stack([noise(v * 3 + 5), noise(v * 3 + 17), noise(v * 3 + 31)], -1) * 0.22
    q = v + warp
    big, mid, fine = fbm(q * 1.7 + 40.5, 4), fbm(v * 6 + 3, 4), fbm(v * 22 + 9, 3)
    fd = (v * FACE).sum(-1)
    face_ang = np.arccos(np.clip(fd, -1, 1))
    clear = sm(0.62, 0.86, face_ang + 0.1 * noise(v * 5 + 2))  # 0 on the face, 1 away from it
    band = 1 - sm(0.27, 0.33, np.abs(lat - BAND))
    pole = sm(1.0, 1.12, lat + 0.1 * noise(v * 6 + 8) + 0.04 * noise(v * 17))
    ear = np.max([sm(0.42, 0.3, np.arccos(np.clip((v * unit(a)).sum(-1), -1, 1))) for a in EAR_AX], 0)
    open_land = clear * (1 - band) * (1 - ear)
    # islands: plateaus with a ragged coast and a small cliff
    big = np.full(v.shape[:-1], -1.0)
    for la, lo, r in ISLES:
        big = np.maximum(big, 1 - np.arccos(np.clip((v * ll(la, lo)).sum(-1), -1, 1)) / r)
    big = big + 0.3 * mid + 0.12 * fine
    isl = np.maximum(sm(0.0, 0.07, big) * open_land, pole)
    # rivers and lakes
    wob = unit(v + 0.02 * np.stack([noise(v * 14 + 5), noise(v * 14 + 17), noise(v * 14 + 31)], -1))
    rd = river_depth(wob)
    for la, lo, r in LAKES:
        rd = np.maximum(rd, np.clip(1.9 - 1.4 * np.arccos(np.clip((wob * ll(la, lo)).sum(-1), -1, 1)) / r, 0, 1.9))
    dry = (1 - band) * (1 - ear)
    river = sm(0.75, 1.05, rd) * dry
    bank = sm(0.0, 0.7, rd) * dry * (1 - river)
    water = river
    isl = isl * (1 - water)
    rock = (1 - isl) * (1 - water)
    # height
    e = 1 + 0.012 * mid * (1 - 0.75 * (1 - clear)) + 0.004 * fine * clear
    crack = sm(0.05, 0.0, np.abs(fbm(v * 4.2 + 22, 3))) * rock * clear * (1 - band)
    e = e + 0.026 * isl + 0.006 * isl * mid - 0.02 * water - 0.012 * crack
    e = np.where(band > 0, e * (1 - band) + 0.985 * band, e)
    # muzzle: two soft cheeks under the nose; brow above the eyes
    for s in (-1, 1):
        a = np.arccos(np.clip((v * ll(-0.055, s * 0.105)).sum(-1), -1, 1))
        e = e + 0.034 * np.exp(-((a / 0.105) ** 2))
    sock = 0
    for E in EYES:
        a = np.arccos(np.clip((v * E).sum(-1), -1, 1))
        e = e - 0.055 * sm(EYE_R * 1.12, EYE_R * 0.75, a) + 0.014 * np.exp(-(((a - EYE_R * 1.22) / 0.05) ** 2))
        sock = np.maximum(sock, sm(EYE_R * 1.13, EYE_R * 1.0, a))
    # colour
    c = mix(np.broadcast_to(lin("#333942"), v.shape).copy(), lin("#5a636f"), sm(-0.5, 0.7, mid + 0.5 * fine))
    c = mix(c, lin("#474f5a"), (1 - clear) * 0.8)
    c = mix(c, lin("#0f1216"), crack * 0.8)
    grass = mix(np.broadcast_to(lin("#2f7a35"), v.shape).copy(), lin("#7cc653"), sm(-0.5, 0.6, mid + 0.4 * fine))
    c = mix(
        c,
        lin("#7a5b3f"),
        np.maximum(sm(-0.12, 0.0, big) * open_land, sm(0.9, 1.02, lat) * open_land) * (1 - isl) * 0.75,
    )
    c = mix(c, grass, isl)
    c = mix(c, lin("#8a7a55"), bank * 0.6)
    c = mix(
        c,
        mix(
            np.broadcast_to(lin("#0f86a8"), v.shape).copy(),
            lin("#7ff3f5"),
            np.clip(sm(1.1, 1.9, rd) * 0.8 + 0.5 * sm(0.1, 0.6, fine), 0, 1),
        ),
        water,
    )
    c = mix(c, lin("#171c20"), band)
    muzz = np.exp(-((np.arccos(np.clip((v * ll(-0.03, 0.0)).sum(-1), -1, 1)) / 0.2) ** 4))
    c = mix(c, lin("#aab3bd"), muzz * 0.62)
    for b in BLUSH:
        a = np.arccos(np.clip((v * b).sum(-1), -1, 1))
        c = mix(c, lin("#ef7f9b"), 0.75 * np.exp(-((a / 0.1) ** 3)))
    c = mix(c, lin("#0b0e12"), sock)
    fur = np.clip(rock * (1 - band) * (1 - sock) * (1 - bank) * (1 - 0.8 * crack), 0, 1)
    return dict(e=e, col=c, water=water, isl=isl, band=band, fur=fur, ear=ear, pole=pole, lat=lat, clear=clear)


# ----------------------------------------------------------------------------- camera, paths and dates


def project(p):
    """Our coordinates -> pixels of the SVG, plus the distance to the camera."""
    p = np.atleast_2d(p)
    f = unit(TARGET - CAM)
    r = unit(np.cross(f, [0, 1.0, 0]))
    u = np.cross(r, f)
    q = p - CAM
    z = q @ f
    k = H / 2 / math.tan(math.radians(FOV / 2))
    return np.stack([W / 2 + (q @ r) / z * k, H / 2 - (q @ u) / z * k, z], -1)


def sprite_box(r):
    x, y, _ = project(np.zeros(3))[0]
    return [round(x) - r, round(y) - r, round(x) + r, round(y) + r]


def ring_point(R, a):
    """Point at angle a on the tilted plane of the rings."""
    p = np.stack([np.cos(a) * R, 0 * a, np.sin(a) * R], -1)
    tx, tz = 0.2, 0.1
    y, z = p[..., 1] * math.cos(tx) - p[..., 2] * math.sin(tx), p[..., 1] * math.sin(tx) + p[..., 2] * math.cos(tx)
    x, y = p[..., 0] * math.cos(tz) - y * math.sin(tz), p[..., 0] * math.sin(tz) + y * math.cos(tz)
    return np.stack([x, y - 0.5, z], -1)


def orbit_path(R, tx, tz, ang, D, half=42):
    """A satellite's way around the planet, flattened until the satellite stays whole inside the picture."""
    while True:
        a, c = np.cos(ang) * R, np.sin(ang) * R
        y, z = -c * math.sin(tx), c * math.cos(tx)
        x, y = a * math.cos(tz) - y * math.sin(tz), a * math.sin(tz) + y * math.cos(tz)
        q = project(np.stack([x, y, z], -1))
        s = D / q[:, 2]
        r = half * s**1.6
        if (
            (q[:, 0] - r).min() > 4
            and (q[:, 0] + r).max() < W - 4
            and (q[:, 1] - r).min() > 4
            and (q[:, 1] + r).max() < H - 4
        ):
            return [[round(float(u), 2), round(float(v), 2), round(float(k), 3)] for (u, v, _), k in zip(q, s)]
        tx *= 0.97
        tz *= 0.97
        R *= 0.997


def recent_days(planet):
    """The last 53 weeks across the year's end: (weekday, weeks back, level, today?)."""
    out = []
    days = {}
    for y in planet["years"]:
        s = np.datetime64(f"{y['year']}-01-01")
        for i, d in enumerate(y["days"]):
            days[s + np.timedelta64(i, "D")] = d
    today = np.datetime64(planet["today"][:10])
    dow = lambda d: (int((d - np.datetime64("1970-01-04")).astype(int))) % 7
    for wb in range(WEEKS - 1, -1, -1):
        for wd in range(7):
            b = wb * 7 + dow(today) - wd  # below zero: the rest of this week, still empty
            out.append((wd, wb, days.get(today - np.timedelta64(b, "D"), [0, 0])[1] if b >= 0 else 0, b == 0))
    return out
