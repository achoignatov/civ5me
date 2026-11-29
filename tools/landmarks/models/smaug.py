"""Smaug's Lair: the landmark of the city-state of Smaug's Lair (an IMPROVEMENT, docs/LANDMARKS.md). 2026-11-25.

The user: "a huge pile of golden coins, some of the coin piles covering adjacent tiles; on the top a sleeping dragon;
dragon scales on its model, coins and treasures on the pile; big and impressive". First the detailed model; subtle
animations later.

Look: The Hobbit (Smaug "a vast red-golden dragon", asleep on the hoard of Erebor, the belly crusted with gems) and the
film The Desolation of Smaug (Weta: a wyvern, the wings his forelimbs with a thumb and fingers; hard tortoise-like
scales on the back, smaller snake-like scales on the belly; cracked, scarred scales).

In-game units (improvement Scale 0.25, the writer's x4), origin = the city's tile centre, ground z = 0, -Y = south =
towards the game camera. THE FIRST LANDMARK THAT USES THE NEIGHBOURING TILES: the hoard spills into the six hexes
round it (lobes fading into their ground, loose coins on it), so its envelope is about 2.3 hexes wide.

Techniques (new, bake.py): PAINTED RELIEF (treasure.py): the gold is a painted heap of coins mapped from above, the
hide a painted sheet of scales in BODY COORDINATES (b.param_uv: u along the body in rows of scales, v round it), both
with a height map baked as relief lighting (bump -> object-space normals, compared with the unbumped ones) and darker
hollows; real coins, treasure, horns, spikes, wings on top.

Parts: static = the spills outside the city's own hex; ONE skinned model of six meshes, all on the still bone for
now (animation later): the main pile, the treasure, loose coins, Smaug's body (neck, body, tail), his head (horns,
teeth), his limbs (wings, legs, claws, dorsal spikes).
"""
import math
import random

from mathutils import Matrix, Vector

import blib
import treasure
from blib import material, hexcol as h, blob, lathe, cyl
from moria_v4 import fbm, tube, smooth, _spline as spline
from erebor import hex_dist
from treebeard import ellipsoid, ring_grid, keyed, g, resample, frames, thick_sheet, Local

BAKE = True
BAKE_PX = 2048
HEX = 33.6

ROWS, NV = 8, 32                     # the scale sheet: rows per tile along the body, scales round it
LIMB_V = (0.04, 0.36)                # limbs use the spine-to-flank part of the sheet (no belly plates)

# --------------------------------------------------------------------------- the hoard
# piles: (x, y, rx, ry, height); the first is the main heap on the city's own hex, the rest spill into the neighbours
PILES = [(0.0, 9.0, 40.0, 37.0, 22.0), (-11.0, 11.0, 17.0, 14.0, 7.0), (13.0, 11.0, 16.0, 14.0, 6.0),
         (2.0, -16.0, 20.0, 13.0, 5.5), (-4.0, 20.0, 15.0, 12.0, 6.0), (0.0, 6.0, 66.0, 62.0, 3.2),     # the heap; a low floor of gold under all (-15.0, 15.0, 14.0, 12.0, 7.0), (17.0, 17.0, 13.0, 12.0, 6.0),
         # flows of gold out of the heap into the neighbouring hexes: chains of overlapping lobes, lower outwards
         (-30.0, 6.0, 20.0, 17.0, 9.0), (-48.0, 2.0, 18.0, 15.0, 6.5), (-62.0, 9.0, 12.0, 10.0, 3.5),
         (-20.0, 32.0, 17.0, 14.0, 8.0), (-33.0, 48.0, 15.0, 13.0, 5.5),
         (20.0, 33.0, 18.0, 15.0, 9.0), (32.0, 50.0, 17.0, 14.0, 6.5), (44.0, 62.0, 10.0, 9.0, 3.0),
         (34.0, 4.0, 18.0, 16.0, 8.0), (52.0, -2.0, 17.0, 15.0, 6.0), (63.0, 10.0, 10.0, 9.0, 3.0),
         (18.0, -34.0, 15.0, 11.0, 4.5), (28.0, -48.0, 10.0, 8.0, 2.5),
         (-20.0, -33.0, 15.0, 12.0, 5.0), (-30.0, -47.0, 11.0, 9.0, 3.0)]
REACH = 76.0                          # nothing beyond this (in-game units from the centre, hexagon measure)


def _dome(x, y, p):
    cx, cy, rx, ry, hh = p
    a = math.atan2(y - cy, x - cx)
    wob = 1.0 + 0.22 * fbm(math.cos(a) * 1.3 + cx * 0.05, math.sin(a) * 1.3 + cy * 0.05, 3, 53)   # ragged outlines
    r2 = (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) / (wob * wob)
    return hh * max(0.0, 1.0 - r2) ** 1.5


def height(x, y):
    hs = [_dome(x, y, p) for p in PILES]
    m = max(hs)
    H = m + 0.18 * (sum(hs) - m)
    H += (0.9 * fbm(x * 0.09, y * 0.09, 4, 51) + 0.35 * fbm(x * 0.35, y * 0.35, 2, 52)) * min(1.0, H / 3.0)
    return H - 0.35


def hex_measure(x, y):
    return max(abs(x * math.cos(math.radians(60 * k)) + y * math.sin(math.radians(60 * k))) for k in range(3))


def in_own_hex(x, y):
    return hex_dist(x, y) > 0.0


# --------------------------------------------------------------------------- Smaug's spine (from the head to the tail)
# v4 (2026-11-26): on the city's own tile. The Hobbit, ch. 12: "a vast red-golden dragon, fast asleep ... under all
# his limbs and his huge coiled tail ... Smaug lay, with wings folded like an immeasurable bat, turned partly on one
# side, so that the hobbit could see his underparts and his long pale belly crusted with gems and fragments of gold".
# The neck curls down the front-left of the heap to the head resting on the gold; the body lies over the summit,
# ROLLED towards the camera so the belly shows; the tail coils round the east side and the front, its tip by his snout.
SPINE_XY = [(-12.0, -21.0), (-20.0, -16.0), (-24.0, -7.0), (-20.0, 1.0), (-12.0, 4.0), (-1.0, 5.0), (10.0, 4.0),
            (18.0, 0.0), (24.0, -7.0), (25.0, -17.0), (19.0, -25.0), (11.0, -29.0), (5.0, -31.0)]
# (fraction of the length from the head, half-width, half-height)
SECT = [(0.0, 3.4, 3.5), (15.0, 4.2, 4.3), (30.0, 6.2, 5.8), (38.0, 8.4, 7.4), (50.0, 9.0, 7.8), (62.0, 7.6, 6.8),
        (70.0, 5.6, 5.0), (84.0, 3.2, 3.0), (94.0, 1.7, 1.6), (100.0, 0.4, 0.4)]
# v9 (2026-11-29, the user: "he must be sleeping on his belly"): ROLL 0, he lies on his belly; each part of him
# leans with the slope of the gold under it (SLOPE_ROLL), as a body resting on a heap does.
ROLL = 0.0                           # degrees the trunk is turned on its side (v4-v8: 75, the belly to the camera)
SLOPE_ROLL = 0.2                     # the most (radians) he leans with the heap's sideways slope
SINK = 0.5                           # how deep he lies in the coins (fraction of his height below the spine)
_SPINE = {}


def roll_at(sn):
    return math.radians(ROLL) * smooth((sn - 24.0) / 12.0) * smooth((76.0 - sn) / 12.0)


def spine():
    """[(point, tangent, side, up, s)] along the spine every ~0.42 units, the head end first; s in percent of the
    length. side/up are ROLLED about the tangent (roll_at): the belly (-up) turns towards side, i.e. towards the
    camera where he lies over the summit."""
    if _SPINE:
        return _SPINE['pts']
    P = [Vector((x, y, 0.0)) for x, y in SPINE_XY]
    P = resample([tuple(p) for p in P], 0.3)
    L = [0.0]
    for a, b_ in zip(P, P[1:]):
        L.append(L[-1] + (b_ - a).length)
    total = L[-1]
    k = SECT[-1][0] / total
    out = []
    step = 0.42
    s, i = 0.0, 0
    while s <= total:
        while i < len(L) - 2 and L[i + 1] < s:
            i += 1
        t = (s - L[i]) / max(1e-6, L[i + 1] - L[i])
        p = P[i].lerp(P[i + 1], t)
        sn = s * k
        rw, rh = keyed(SECT, sn)
        p.z = max(height(p.x, p.y), 0.0) + rh * SINK
        out.append((p, sn))
        s += step
    pts = []
    tans, slopes = [], []
    for j, (p, sn) in enumerate(out):
        a, c = out[max(0, j - 2)][0], out[min(len(out) - 1, j + 2)][0]
        t = (c - a).normalized()
        side = t.cross(Vector((0.0, 0.0, 1.0))).normalized()
        rw, rh = keyed(SECT, sn)
        e = max(1.5, rw * 0.8)                          # the heap's sideways slope under his belly
        ql, qr = p + side * e, p - side * e
        slopes.append((max(height(ql.x, ql.y), 0.0) - max(height(qr.x, qr.y), 0.0)) / (2 * e))
        tans.append((t, side))
    K = 8                                               # smoothed along him (a body, not every coin)
    for j, (p, sn) in enumerate(out):
        t, side = tans[j]
        win = slopes[max(0, j - K):j + K + 1]
        f = max(-SLOPE_ROLL, min(SLOPE_ROLL, math.atan(sum(win) / len(win)))) + roll_at(sn)
        up = side.cross(t).normalized()
        side, up = side * math.cos(f) + up * math.sin(f), up * math.cos(f) - side * math.sin(f)
        pts.append((p, t, side, up, sn))
    _SPINE['pts'] = pts
    _SPINE['length'] = total
    return pts


def at_s(sn):
    pts = spine()
    best = min(pts, key=lambda q: abs(q[4] - sn))
    return best


def section(th, sn):
    """(lateral, vertical) of the body's cross-section at angle th (0 = the spine's top, pi/2 = his left = +side,
    pi = the belly): rounder above, the belly flat on the gold and the flanks sagging out a little over it (a heavy
    body lying down), a ridge along the spine."""
    rw, rh = keyed(SECT, sn)
    c, s_ = math.cos(th), math.sin(th)
    z = rh * (abs(c) ** 0.85) * (1 if c >= 0 else -0.62)
    y = rw * math.copysign(abs(s_) ** 0.85, s_) * (1.0 + 0.11 * math.sin(math.pi * max(0.0, -c)))
    ridge = 0.12 * rh * math.exp(-(th if th < math.pi else 2 * math.pi - th) ** 2 / 0.03)
    return y, z + ridge


# the muscles under the hide where the wings and the hind legs join him: (s, th, sigma s, sigma th, height)
BULGES = [(29.5, 1.42, 3.8, 0.5, 2.3),                # the left wing's shoulder (front of the chest, his left)
          (31.0, 2 * math.pi - 1.2, 3.8, 0.5, 2.0),   # the right wing's shoulder
          (61.0, 1.8, 4.2, 0.5, 1.9),                 # the thighs
          (61.0, 2 * math.pi - 1.8, 4.2, 0.5, 1.9)]


def bulge(th, sn):
    d = 0.0
    for s0, t0, ss, st, hh in BULGES:
        da = (th - t0 + math.pi) % (2 * math.pi) - math.pi
        d += hh * g(sn - s0, ss) * g(da, st)
    return d


def surf(sn, th, out=0.0):
    """The point of his hide at (s, th) (bulges included) moved `out` along the outward direction, and that
    direction."""
    p, t, side, up, s2 = at_s(sn)
    y, z = section(th, s2)
    rd = side * y + up * z
    n = rd.normalized()
    return p + rd + n * (bulge(th, s2) + out), n


_RT = {}
_SPA = {}


def _spine_arr():
    if not _SPA:
        import numpy as np
        _SPA['P'] = np.array([tuple(q[0]) for q in spine()])
    return _SPA['P']


def nearest(q):
    import numpy as np
    P = _spine_arr()
    i = int(np.argmin(((P - np.array(tuple(q))) ** 2).sum(1)))
    return spine()[i]


def surface_r(sn, phi):
    """The body's radius (bulges included) at polar angle phi round the spine (0 = up, pi/2 = +side)."""
    import numpy as np
    key = round(sn * 2.0) / 2.0
    tab = _RT.get(key)
    if tab is None:
        ths = np.linspace(0.0, 2 * math.pi, 241)[:-1]
        ys, zs = zip(*[section(th, key) for th in ths])
        ys, zs = np.array(ys), np.array(zs)
        r = np.hypot(ys, zs) + np.array([bulge(th, key) for th in ths])
        ph = np.arctan2(ys, zs) % (2 * math.pi)
        o = np.argsort(ph)
        tab = _RT[key] = (ph[o], r[o])
    return float(np.interp(phi % (2 * math.pi), tab[0], tab[1], period=2 * math.pi))


def body_local(q):
    """(spine point, t, side, up, s, phi, distance outside the hide) of a point q."""
    p, t, side, up, sn = nearest(q)
    d = Vector(q) - p
    y, z = d.dot(side), d.dot(up)
    phi = math.atan2(y, z)
    return p, t, side, up, sn, phi, math.hypot(y, z) - surface_r(sn, phi)


def push_out(q, clear=0.0):
    """q moved out of his body (radially from the spine) to `clear` above the hide, if it was closer."""
    q = Vector(q)
    p, t, side, up, sn, phi, dist = body_local(q)
    if sn < 4.0 or sn > 96.0 or dist >= clear:
        return q
    rs = surface_r(sn, phi) + clear
    return p + t * (q - p).dot(t) + (side * math.sin(phi) + up * math.cos(phi)) * rs


def loft_param(b, mat, rows, frames_, nv_scales=NV, closed_top=None, v0=0.0, v1=1.0):
    """A lofted tube (rows of ring points, the ring starting at the top and going round) with body coordinates for
    the painted scales: u grows by one scale row per (perimeter / nv) of length, v = angle / 2pi."""
    n = len(rows[0])
    verts = [tuple(p) for row in rows for p in row]
    faces, uvs = [], []
    us = [0.0]
    for i in range(1, len(rows)):
        per = sum((Vector(rows[i][j]) - Vector(rows[i][(j + 1) % n])).length for j in range(n))
        ds = (Vector(frames_[i]) - Vector(frames_[i - 1])).length
        us.append(us[-1] + ds / max(1e-3, per / (nv_scales * (v1 - v0))) / ROWS)
    # winding: outwards
    c0, r0 = Vector(frames_[0]), rows
    test = (Vector(r0[1][1]) - Vector(r0[0][0])).cross(Vector(r0[0][1]) - Vector(r0[0][0]))
    out = (Vector(r0[0][0]) - c0)
    flip = test.dot(out) > 0
    base = len(b.faces)
    for i in range(len(rows) - 1):
        for j in range(n):
            a, b_ = i * n + j, i * n + (j + 1) % n
            f = (a, b_, b_ + n, a + n)
            va, vb = v0 + (v1 - v0) * j / n, v0 + (v1 - v0) * (j + 1) / n
            uv = [(us[i], va), (us[i], vb), (us[i + 1], vb), (us[i + 1], va)]
            if flip:
                f, uv = f[::-1], uv[::-1]
            faces.append(f)
            uvs.append(uv)
    b.add(verts, faces, mat, smooth=True)
    bb = b.b if isinstance(b, Local) else b                 # the builder itself (not a placing proxy)
    if not hasattr(bb, 'param_uv'):
        bb.param_uv = {}
    for k, uv in enumerate(uvs):
        bb.param_uv[base + k] = uv
    return us


def ptube(b, mat, pts, radii, n=12):
    """A tube with body coordinates (painted scales that follow it; closed ends with small caps)."""
    P = [Vector(p) for p in pts]
    F = frames(P)
    rows = []
    for p, (t, a, c), r in zip(P, F, radii):
        rows.append([tuple(p + r * (math.cos(2 * math.pi * j / n) * c + math.sin(2 * math.pi * j / n) * a))
                     for j in range(n)])
    loft_param(b, mat, rows, [tuple(p) for p in P], v0=LIMB_V[0], v1=LIMB_V[1])
    for end, d in ((P[-1], (P[-1] - P[-2]).normalized()), (P[0], (P[0] - P[1]).normalized())):
        r = radii[-1] if end is P[-1] else radii[0]
        tube(b, 'scalecap', [tuple(end - d * 0.01), tuple(end + d * r * 0.6)], [r, r * 0.3], n=n, tip=True)


def psphere(b, mat, c, radii, n=14, rings=9):
    """An ellipsoid with body coordinates (a loft of rings along its z axis)."""
    C = Vector(c)
    rows, cents = [], []
    for i in range(1, rings):
        a = math.pi * i / rings - math.pi / 2
        z = math.sin(a) * radii[2]
        k = math.cos(a)
        rows.append([tuple(C + Vector((radii[0] * k * math.cos(2 * math.pi * j / n),
                                       radii[1] * k * math.sin(2 * math.pi * j / n), z))) for j in range(n)])
        cents.append(tuple(C + Vector((0, 0, z))))
    loft_param(b, mat, rows, cents, v0=LIMB_V[0], v1=LIMB_V[1])
    for row, zc, sgn in ((rows[-1], C.z + radii[2], 1), (rows[0], C.z - radii[2], -1)):
        verts = [tuple(p) for p in row] + [(C.x, C.y, zc)]
        faces = [(j, (j + 1) % n, n) if sgn > 0 else ((j + 1) % n, j, n) for j in range(n)]
        b.add(verts, faces, mat, smooth=True)


# --------------------------------------------------------------------------- materials
def gold_palette():
    hh, alb = _tex('coins', lambda: treasure.coin_heap(7, px=2048, period=10.0))
    material('gold', h('c9993a'), h('b5862e'), spec=0.85, refl=170)
    blib.PALETTE['gold'].update(heightimg=dict(key='coins', height=hh, albedo=alb, map='top', period=10.0, bump=0.12,
                                               cavity=0.5), scale=0.2, ao=True)


def scale_palette():
    hh, alb = _tex('scales', lambda: treasure.dragon_scales(11, rows=ROWS, nv=NV))
    material('scales', h('7a2414'), h('6a1e10'), spec=0.5, refl=70)
    blib.PALETTE['scales'].update(heightimg=dict(key='scales', height=hh, albedo=alb, map='param', bump=0.09,
                                                 cavity=0.55))
    material('horn', h('3e3329'), h('2e261f'), spec=0.45, refl=50)
    blib.PALETTE['horn'].update(scale=3.0, vcracks=(4.0, 0.35), cavity=0.8)
    material('claw', h('2b241e'), h('221c17'), spec=0.7, refl=110)
    blib.PALETTE['claw'].update(scale=4.0, cavity=0.6)
    material('teeth', h('d8cdb0'), h('c4b896'), spec=0.6, refl=60)
    blib.PALETTE['teeth'].update(scale=6.0, cavity=0.5)
    material('membrane', h('4d1a10'), h('3b140c'), spec=0.35, refl=30)
    blib.PALETTE['membrane'].update(scale=1.4, vcracks=(1.6, 0.4), cavity=0.7,
                                    speckle=[(0.6, 0.25, h('5e2414')), (2.0, 0.1, h('2a0d08'))])
    material('scalecap', h('5e1a0e'), h('521609'), spec=0.5, refl=70)     # tube ends (no body coordinates)
    blib.PALETTE['scalecap'].update(scale=3.0, cavity=0.6)
    material('nostril', h('1e0d08'))
    blib.PALETTE['nostril'].update(solid=True)


def treasure_palette():
    gold_palette()
    material('goldp', h('d9ac48'), h('c99a38'), spec=0.95, refl=220)        # polished gold: cups, crowns
    blib.PALETTE['goldp'].update(scale=3.0, cavity=0.7)
    material('goldd', h('a87a2a'), h('94691f'), spec=0.85, refl=170)       # darker, worked gold
    blib.PALETTE['goldd'].update(scale=4.0, cavity=0.8)
    material('silver', h('bcc0c4'), h('a9adb2'), spec=0.95, refl=210)
    blib.PALETTE['silver'].update(scale=3.0, cavity=0.6)
    material('steel', h('9aa0a8'), h('878d95'), spec=0.9, refl=190)
    blib.PALETTE['steel'].update(scale=6.0, vcracks=(3.0, 0.15), cavity=0.5)
    material('wood', h('4c3626'), h('3e2c1f'))
    blib.PALETTE['wood'].update(scale=2.0, vcracks=(2.5, 0.4), cavity=0.7)
    material('iron', h('35363a'), h('2b2c30'), spec=0.5, refl=60)
    blib.PALETTE['iron'].update(scale=4.0, cavity=0.7)
    material('leather', h('4a3121'), h('3d2819'))
    blib.PALETTE['leather'].update(scale=5.0, cavity=0.6)
    for nm, c in (('gemR', '9a1022'), ('gemG', '157a3c'), ('gemB', '1c3c9c'), ('gemP', '6a2a8a')):
        material(nm, h(c), spec=1.0, refl=255, ao=False)
        blib.PALETTE[nm].update(solid=True)
    material('arken', h('eef4ff'), spec=1.0, refl=255, ao=False)           # the Arkenstone
    blib.PALETTE['arken'].update(solid=True)


def coin_palette():
    for nm, c1, c2 in (('coin1', 'd8aa48', 'c99a3c'), ('coin2', 'c39234', 'b0822a'), ('coin3', 'e6bd5c', 'd6ad4e')):
        material(nm, h(c1), h(c2), spec=0.95, refl=210)
        blib.PALETTE[nm].update(scale=8.0, cavity=0.5)
    material('coinS', h('c2c4c6'), h('b0b2b4'), spec=0.95, refl=200)
    blib.PALETTE['coinS'].update(scale=8.0, cavity=0.5)


_TEX = {}


def _tex(key, make):
    if key not in _TEX:
        _TEX[key] = make()
    return _TEX[key]


# --------------------------------------------------------------------------- the gold (static = spills; mesh = main heap)
GRID = dict(x0=-REACH - 6, x1=REACH + 6, y0=-REACH / 0.866 - 4, y1=REACH / 0.866 + 4)


def _terrain(b, keep, step=1.15):
    nx = int((GRID['x1'] - GRID['x0']) / step)
    ny = int((GRID['y1'] - GRID['y0']) / step)
    blib.SKIRT_MAT[0] = 'gold'
    blib.terrain(b, height, GRID['x0'], GRID['x1'], GRID['y0'], GRID['y1'], nx, ny, lambda x, y, z, s: 'gold',
                 keep=keep, smooth=True, skirt=-1.0)


def scatter_coins(b, rng, n, region):
    """Loose coins: lying on the pile (tilted with it, half sunk), sliding down its edges and on the bare ground."""
    placed = 0
    while placed < n:
        x, y = rng.uniform(-REACH, REACH), rng.uniform(-REACH / 0.866, REACH / 0.866)
        if hex_measure(x, y) > REACH - 2 or not region(x, y):
            continue
        z = height(x, y)
        if z < -0.2 and rng.random() < 0.6:
            continue
        if z > 1.0 and rng.random() < 0.5:
            continue
        r = rng.uniform(0.5, 0.78)
        zz = max(z, 0.0)
        e = 0.6
        gx = (height(x + e, y) - height(x - e, y)) / (2 * e) if z > 0 else 0.0
        gy = (height(x, y + e) - height(x, y - e)) / (2 * e) if z > 0 else 0.0
        nrm = Vector((-gx, -gy, 1.0)).normalized()
        tilt = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0.0))
        nrm = (nrm + tilt * (0.6 if rng.random() < 0.8 else 2.5)).normalized()
        R = nrm.to_track_quat('Z', 'X').to_matrix().to_4x4() @ Matrix.Rotation(rng.uniform(0, 6.3), 4, 'Z')
        M = Matrix.Translation((x, y, zz - 0.06)) @ R
        m = 'coinS' if rng.random() < 0.06 else rng.choice(('coin1', 'coin2', 'coin3'))
        if not (DRAGON and under_left_wing(x, y, 0.9)):      # (after every draw: the others stay where they were)
            lathe(b, m, [(0.0, 0.0), (r, 0.0), (r, 0.1), (r * 0.82, 0.13), (0.0, 0.13)], 7, M=M, smooth=True)
        placed += 1


STATIC_PX = 2048
DRAGON = True                        # v4: Smaug on the heap (his own static models: STATIC_PARTS)


def build(b, eye=False):
    """v3: THE WHOLE HOARD AS ONE STATIC MESH (the proven path; the skinned model drew nothing in two in-game tests):
    the central heap and the spills into the six neighbours are one height field, one coin texture, no seam; loose
    coins; treasure on the heap."""
    treasure_palette()
    coin_palette()
    b.tiny_px = 10
    b.ao_distance = 6.0
    b.emboss = dict(k=1.2)
    _terrain(b, lambda x, y: height(x, y) > -0.05 and hex_measure(x, y) < REACH, step=STEP)
    scatter_coins(b, random.Random(301), N_COINS, lambda x, y: True)
    build_treasure(b, n=N_TREASURE)


STEP, N_COINS, N_TREASURE = 0.92, 120, 26


def build_pile(b):
    """Mesh 1: the main heap on the city's own hex (its own texture: the coins at twice the density)."""
    gold_palette()
    coin_palette()
    b.tiny_px = 0
    b.ao_distance = 6.0
    b.emboss = dict(k=1.2)
    _terrain(b, lambda x, y: in_own_hex(x, y) and height(x, y) > -0.05, step=0.68)
    scatter_coins(b, random.Random(302), 330, lambda x, y: True)


def build_coins(b):
    """Mesh 6: loose coins everywhere (their own small texture)."""
    coin_palette()
    b.tiny_px = 0
    b.ao_distance = 1.0
    scatter_coins(b, random.Random(303), 640, lambda x, y: True)


# --------------------------------------------------------------------------- treasure (mesh 2)
def place(x, y, sink=0.3, tilt=0.25, rng=None, yaw=None):
    """A matrix standing a prop on the pile at (x, y): leaning with the slope, a little random, partly buried."""
    z = max(height(x, y), 0.0)
    e = 0.8
    gx = (height(x + e, y) - height(x - e, y)) / (2 * e)
    gy = (height(x, y + e) - height(x, y - e)) / (2 * e)
    nrm = Vector((-gx, -gy, 1.0)).normalized()
    nrm = (nrm + Vector((rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), 0.0))).normalized()
    R = nrm.to_track_quat('Z', 'X').to_matrix().to_4x4() @ \
        Matrix.Rotation(yaw if yaw is not None else rng.uniform(0, 6.3), 4, 'Z')
    return Matrix.Translation((x, y, z - sink)) @ R


def goblet(b, mat, M, s=1.0):
    lathe(b, mat, [(0.0, 0.0), (0.9 * s, 0.0), (0.9 * s, 0.12 * s), (0.3 * s, 0.3 * s), (0.16 * s, 0.6 * s),
                   (0.28 * s, 0.8 * s), (0.16 * s, 1.0 * s), (0.2 * s, 1.15 * s), (0.75 * s, 1.5 * s),
                   (0.95 * s, 2.2 * s), (0.88 * s, 2.25 * s), (0.7 * s, 1.7 * s), (0.0, 1.6 * s)], 16, M=M)
    for k in range(4):                                       # gems round the cup
        a = 2 * math.pi * k / 4
        ellipsoid(b, ('gemR', 'gemG', 'gemB', 'gemP')[k], tuple(M @ Vector((0.86 * s * math.cos(a),
                                                                             0.86 * s * math.sin(a), 1.75 * s))),
                  (0.13 * s, 0.13 * s, 0.13 * s), n=6, rings=4)


def crown(b, M, s=1.0, rng=None):
    for zc in (0.08, 0.38):                                   # the band: two rolled rims and a plate between
        ring_pts = [tuple(M @ Vector((1.0 * s * math.cos(a), 1.0 * s * math.sin(a), zc * s)))
                    for a in [2 * math.pi * i / 24 for i in range(25)]]
        tube(b, 'goldp', ring_pts, [0.09 * s] * 25, n=6, tip=False)
    band = [[tuple(M @ Vector((1.0 * s * math.cos(a), 1.0 * s * math.sin(a), z * s)))
             for a in [2 * math.pi * i / 24 for i in range(24)]] for z in (0.08, 0.38)]
    thick_sheet(b, 'goldp', band, 0.05 * s)
    for k in range(8):
        a = 2 * math.pi * k / 8
        p = Vector((1.03 * s * math.cos(a), 1.03 * s * math.sin(a), 0.4 * s))
        tube(b, 'goldp', [tuple(M @ p), tuple(M @ (p + Vector((0, 0, 0.45 * s)))),
                          tuple(M @ (p + Vector((0, 0, 0.7 * s))))], [0.12 * s, 0.07 * s, 0.03 * s], n=5, tip=True)
        ellipsoid(b, ('gemR', 'gemG', 'gemB')[k % 3], tuple(M @ Vector((1.1 * s * math.cos(a + 0.39),
                                                                           1.1 * s * math.sin(a + 0.39), 0.22 * s))),
                  (0.1 * s, 0.1 * s, 0.1 * s), n=6, rings=4)


def sword(b, M, s=1.0, gem='gemR'):
    """Stuck point-down in the gold: blade (fuller), crossguard, grip, pommel."""
    blade = [(0.0, 0.0, -3.5 * s), (0.0, 0.0, 3.0 * s)]
    v = []
    for z, w in ((-3.5 * s, 0.0), (-3.0 * s, 0.22 * s), (2.9 * s, 0.26 * s)):
        v += [(-w, 0.0, z), (0.0, -0.05 * s, z), (w, 0.0, z), (0.0, 0.05 * s, z)]
    f = []
    for i in range(2):
        for j in range(4):
            a, c = i * 4 + j, i * 4 + (j + 1) % 4
            f.append((a, c, c + 4, a + 4))
    f.append((8, 9, 10, 11))
    b.add(v, f, 'steel', smooth=False, M=M)
    blib.box(Local(b, M), 'goldd', 0.0, 0.0, 3.0 * s, 1.6 * s, 0.22 * s, 0.22 * s)
    cyl(b, 'leather', 0.0, 0.0, 3.2 * s, 0.11 * s, 1.0 * s, n=8, M=M)
    ellipsoid(b, gem, tuple(M @ Vector((0.0, 0.0, 4.35 * s))), (0.2 * s, 0.2 * s, 0.2 * s), n=8, rings=5)


def shield(b, M, s=1.0, mat='goldd', boss='goldp'):
    lathe(b, mat, [(0.0, -0.1 * s), (1.75 * s, -0.12 * s), (1.75 * s, 0.0), (1.6 * s, 0.05 * s), (0.0, 0.25 * s)], 24,
          M=M)
    lathe(b, boss, [(0.0, 0.2 * s), (0.5 * s, 0.22 * s), (0.4 * s, 0.35 * s), (0.0, 0.55 * s)], 12, M=M)
    for k in range(12):                                     # rivets on the rim
        a = 2 * math.pi * k / 12
        ellipsoid(b, boss, tuple(M @ Vector((1.5 * s * math.cos(a), 1.5 * s * math.sin(a), 0.1 * s))),
                  (0.09 * s, 0.09 * s, 0.06 * s), n=5, rings=3)


def helm(b, M, s=1.0):
    lathe(b, 'goldd', [(1.0 * s, 0.0), (1.05 * s, 0.05 * s), (1.0 * s, 0.7 * s), (0.8 * s, 1.15 * s),
                       (0.4 * s, 1.4 * s), (0.0, 1.45 * s)], 18, M=M)
    blib.box(Local(b, M), 'goldp', 0.0, -1.0 * s, 0.2 * s, 0.2 * s, 0.12 * s, 1.1 * s)          # nasal
    ellipsoid(b, 'gemB', tuple(M @ Vector((0.0, -0.95 * s, 1.0 * s))), (0.14 * s, 0.08 * s, 0.14 * s), n=6, rings=4)


def chest(b, M, s=1.0, rng=None):
    L = Local(b, M)
    blib.box(L, 'wood', 0.0, 0.0, 0.0, 3.0 * s, 2.0 * s, 1.6 * s)
    for x in (-1.2, 0.0, 1.2):                              # iron bands
        blib.box(L, 'iron', x * s, 0.0, -0.02, 0.18 * s, 2.06 * s, 1.66 * s)
    # the open lid, leaning back
    Ml = M @ Matrix.Translation((0.0, 1.0 * s, 1.6 * s)) @ Matrix.Rotation(math.radians(-105), 4, 'X')
    blib.box(Local(b, Ml), 'wood', 0.0, -1.0 * s, 0.0, 3.0 * s, 2.0 * s, 0.25 * s, bottom=True)
    lathe(b, 'gold', [(0.0, 1.5 * s), (1.4 * s, 1.5 * s), (0.9 * s, 1.68 * s), (0.0, 1.75 * s)], 14,
          M=M @ Matrix.Diagonal((1.0, 0.65, 1.0, 1.0)))   # heaped with coins
    for k in range(5):
        ellipsoid(b, ('gemR', 'gemG', 'gemB', 'gemP', 'gemR')[k],
                  tuple(M @ Vector((rng.uniform(-1.0, 1.0) * s, rng.uniform(-0.5, 0.5) * s, 1.75 * s))),
                  (0.18 * s, 0.18 * s, 0.15 * s), n=6, rings=4)


def gem_cluster(b, rng, M, s=1.0):
    for k in range(rng.randint(3, 6)):
        m = rng.choice(('gemR', 'gemG', 'gemB', 'gemP'))
        p = M @ Vector((rng.uniform(-0.6, 0.6) * s, rng.uniform(-0.6, 0.6) * s, rng.uniform(0.0, 0.3) * s))
        r = rng.uniform(0.2, 0.42) * s
        ellipsoid(b, m, tuple(p), (r, r, r * 1.2), n=6, rings=3)


def plate(b, M, s=1.0, mat='silver'):
    lathe(b, mat, [(0.0, 0.0), (1.2 * s, 0.0), (1.4 * s, 0.18 * s), (1.32 * s, 0.2 * s), (1.1 * s, 0.06 * s),
                   (0.0, 0.06 * s)], 20, M=M)


def candlestick(b, M, s=1.0):
    lathe(b, 'goldp', [(0.0, 0.0), (0.6 * s, 0.0), (0.55 * s, 0.15 * s), (0.15 * s, 0.4 * s), (0.12 * s, 2.0 * s),
                       (0.25 * s, 2.2 * s), (0.35 * s, 2.4 * s), (0.0, 2.4 * s)], 12, M=M)


def necklace(b, rng, x0, y0, n=14):
    """A string of gold beads with a pendant gem, lying on the pile."""
    a = rng.uniform(0, 6.3)
    pts = []
    for k in range(n):
        t = k / (n - 1)
        x = x0 + 1.6 * math.cos(a + t * 3.6)
        y = y0 + 1.1 * math.sin(a + t * 3.6) + 0.6 * t
        pts.append((x, y, max(height(x, y), 0.0) + 0.05))
    for p in pts:
        ellipsoid(b, 'goldp', p, (0.11, 0.11, 0.11), n=6, rings=3)
    mid = pts[n // 2]
    ellipsoid(b, rng.choice(('gemR', 'gemG', 'gemB')), (mid[0], mid[1], mid[2] + 0.05), (0.3, 0.22, 0.12), n=8,
              rings=4)


def clear_of_dragon(x, y, margin=1.5):
    M = head_frame()
    for xh in range(-4, 24, 2):
        c = M @ Vector((xh, 0.0, 0.0))
        if math.hypot(x - c.x, y - c.y) < 6.5 + margin:
            return False
    for p, t, side, up, sn in spine()[::3]:
        rw, rh = keyed(SECT, sn)
        if math.hypot(x - p.x, y - p.y) < rw + margin:
            return False
    return True


class _Null:
    def add(self, *a, **k):
        pass


_NULL = _Null()


def build_treasure(b, n=95):
    if n == 95:                                              # as its own mesh (the dragon version)
        treasure_palette()
        b.tiny_px = 10
        b.ao_distance = 3.0
        b.emboss = dict(k=1.2)
    rng = random.Random(1937)
    spots = []
    tries = 0
    while len(spots) < n and tries < 20000:
        tries += 1
        x, y = rng.uniform(-62, 62), rng.uniform(-62, 62)
        if hex_measure(x, y) > REACH - 6 or height(x, y) < 1.2 or (DRAGON and not clear_of_dragon(x, y, 2.5)):
            continue
        if any(math.hypot(x - a, y - c) < 4.2 for a, c, _ in spots):
            continue
        spots.append((x, y, rng.random()))
    kinds = ['goblet'] * 16 + ['sword'] * 10 + ['shield'] * 10 + ['crown'] * 7 + ['helm'] * 7 + ['chest'] * 6 + \
        ['gems'] * 14 + ['plate'] * 8 + ['candle'] * 5 + ['necklace'] * 9 + ['goblet2'] * 3
    rng.shuffle(kinds)
    real = b
    for (x, y, _), kind in zip(spots, kinds):
        # under the left wing: built into nothing (the same random draws, so the other pieces stay where they were)
        b = _NULL if DRAGON and under_left_wing(x, y, 2.5) else real
        s = rng.uniform(0.9, 1.25)
        if kind == 'goblet':
            goblet(b, rng.choice(('goldp', 'goldp', 'silver')), place(x, y, 0.5, 0.45, rng), s)
        elif kind == 'goblet2':                              # tipped over
            goblet(b, 'goldp', place(x, y, 0.2, 0.2, rng) @ Matrix.Translation((0, 0, 0.9)) @
                   Matrix.Rotation(math.radians(80), 4, 'X'), s)
        elif kind == 'sword':
            M = place(x, y, 0.0, 0.0, rng) @ Matrix.Rotation(math.radians(rng.uniform(8, 30)), 4, 'X')
            sword(b, M, s * 1.1, rng.choice(('gemR', 'gemB', 'gemG')))
        elif kind == 'shield':
            M = place(x, y, 0.4, 0.2, rng) @ Matrix.Rotation(math.radians(rng.uniform(25, 75)), 4, 'X')
            shield(b, M, s, rng.choice(('goldd', 'silver', 'goldd')))
        elif kind == 'crown':
            crown(b, place(x, y, 0.15, 0.35, rng), s, rng)
        elif kind == 'helm':
            helm(b, place(x, y, 0.4, 0.5, rng), s)
        elif kind == 'chest':
            chest(b, place(x, y, 0.5, 0.12, rng, yaw=rng.uniform(-0.7, 0.7)), s, rng)
        elif kind == 'gems':
            gem_cluster(b, rng, place(x, y, 0.15, 0.2, rng), s)
        elif kind == 'plate':
            M = place(x, y, 0.3, 0.2, rng) @ Matrix.Rotation(math.radians(rng.uniform(0, 70)), 4, 'X')
            plate(b, M, s, rng.choice(('silver', 'goldp')))
        elif kind == 'candle':
            candlestick(b, place(x, y, 0.3, 0.6, rng), s)
        elif kind == 'necklace':
            necklace(b, rng, x, y)
    b = real
    # the Arkenstone, the Heart of the Mountain, half buried below the dragon's head
    x, y = 4.0, -27.0
    M = place(x, y, 0.2, 0.1, rng)
    ellipsoid(b, 'arken', tuple(M @ Vector((0.0, 0.0, 0.7))), (0.75, 0.75, 0.9), n=8, rings=5)


# --------------------------------------------------------------------------- Smaug: the body (mesh 4)
def build_body(b):
    scale_palette()
    b.tiny_px = 0
    b.ao_distance = 6.0
    b.emboss = dict(k=1.3)
    pts = spine()
    rows, centres = [], []
    n = 60
    for (p, t, side, up, sn) in pts:
        row = []
        for j in range(n):
            th = 2 * math.pi * j / n
            y, z = section(th, sn)
            rd = side * y + up * z
            row.append(tuple(p + rd + rd.normalized() * bulge(th, sn)))
        rows.append(row)
        centres.append(tuple(p))
    loft_param(b, 'scales', rows, centres)
    # the tail's tip: closed, with a fan of three blades (the film's)
    p, t, side, up, sn = pts[-1]
    tube(b, 'scalecap', [tuple(p), tuple(p + t * 1.2)], [0.4, 0.05], n=8, tip=True)
    for k, (a, ln) in enumerate(((0.0, 3.2), (0.7, 2.4), (-0.7, 2.4))):
        d = (t + up * 0.35 + side * a).normalized()
        base = p - t * 1.5 * k
        tube(b, 'horn', [tuple(base), tuple(base + d * ln * 0.5 + up * 0.2), tuple(base + d * ln)],
             [0.45, 0.25, 0.02], n=7, tip=True)


# --------------------------------------------------------------------------- Smaug: the head (mesh 5)
HEAD = [(-1.5, 3.9, 4.1, -3.9), (1.2, 5.3, 4.9, -4.5), (4.6, 6.0, 5.4, -4.4), (8.0, 5.3, 4.8, -3.7),
        (11.5, 4.1, 3.5, -3.1), (16.0, 3.2, 2.7, -2.5), (20.6, 2.5, 2.0, -2.0), (23.2, 2.0, 1.5, -1.6),
        (24.4, 1.1, 0.7, -1.0)]
HEAD_LEN = 24.4


def head_frame():
    """The head's matrix: origin at the back of the skull (the neck's end), X along the snout, Z up: resting on the
    gold, chin down, turned towards the camera."""
    p, t, side, up, sn = spine()[0]
    fwd = Vector((-t.x, -t.y - 0.35, 0.0)).normalized()     # the neck's continuation, turned a little to the camera
    base = p - (-t) * 0.0
    z = max(height(base.x + fwd.x * 10, base.y + fwd.y * 10), 0.0)
    pitch = math.atan2((z + 2.4) - base.z, 10.0) * 0.6
    X = Vector((fwd.x * math.cos(pitch), fwd.y * math.cos(pitch), math.sin(pitch)))
    Y = Vector((0, 0, 1)).cross(X).normalized()
    Z = X.cross(Y).normalized()
    R = Matrix((X, Y, Z)).transposed().to_4x4()
    return Matrix.Translation(base) @ R @ Matrix.Rotation(math.radians(-14.0), 4, 'X') @ Matrix.Scale(HEAD_S, 4)


HEAD_S = 0.82                        # the head's scale (the profile below is authored for a bigger dragon)


def head_point(th, x):
    hw, top, bot = keyed([(k[0], k[1], k[2], k[3]) for k in HEAD], x)
    c, s_ = math.cos(th), math.sin(th)
    y = hw * math.copysign(abs(s_) ** 0.62, s_)
    z = (top if c >= 0 else -bot) * math.copysign(abs(c) ** 0.7, c)
    ay = abs(s_)
    d = 0.0
    up_side = c > 0
    # brow ridges over the eyes, the eyes shut (lid bulge and crease), nostrils, the mouth's line, cheek ridge
    for sgn in (1, -1):
        a = (th if sgn > 0 else 2 * math.pi - th) % (2 * math.pi)
        d += 1.6 * g(x - 6.8, 1.6) * g(a - 0.72, 0.22) + 0.8 * g(x - 3.0, 2.2) * g(a - 0.62, 0.2)   # brow, to the horns
        d -= 0.7 * g(x - 7.8, 1.6) * g(a - 1.1, 0.3)                            # the socket round the eye
        d += 0.75 * g(x - 7.8, 0.9) * g(a - 1.12, 0.2)                          # the lid
        d -= 0.45 * g(x - 7.8, 1.0) * g(a - 1.14, 0.03)                         # the closed eye's line
        d += 0.45 * g(x - 10.5, 6.0) * g(a - 0.55, 0.06)                        # a ridge from the brow to the nose
        d += 0.5 * g(x - 21.9, 0.8) * g(a - 0.45, 0.2) - 0.6 * g(x - 22.1, 0.4) * g(a - 0.45, 0.09)   # nostril
        d -= 0.45 * g(a - 1.72, 0.06) * smooth((x - 3.0) / 1.5) * smooth((20.6 - x) / 0.5)              # mouth line
        d += 0.7 * g(x - 2.5, 2.0) * g(a - 2.1, 0.3)                            # jaw muscle
        d += 0.25 * g(x - 13.0, 5.0) * g(a - 0.3, 0.12) * (0.5 + 0.5 * math.sin(x * 2.2))   # snout ridges
    d += 0.25 * fbm(x * 0.6, math.cos(th) * 2.0 + math.sin(th) * 1.3, 2, 61)
    return y, z, d, c, s_


def head_surface(th, x):
    """A point on the head's displaced surface (head space) and its outward direction."""
    y, z, d, c, s_ = head_point(th, x)
    nn = Vector((0.0, y, z))
    nn = nn.normalized() if nn.length > 1e-6 else Vector((0, 0, 1))
    return Vector((x, y, z)) + nn * d, nn


EYE_X = (5.7, 10.0)                  # the eye's corners along the head (head space)


def closed_eye(L, sgn):
    """His eye, shut in sleep: an almond slit slanting up to the back, sealed by a heavy upper lid rolled over the
    eyeball and a thinner lower lid; the dark seam where they meet; folds of hide over and under the socket."""
    def ang(x, off=0.0):                                     # the slit: higher (nearer the brow) towards the back
        a = 1.13 + 0.05 * (x - 7.85) / 2.15 + off
        return a if sgn > 0 else 2 * math.pi - a
    x0, x1 = EYE_X
    N = 24
    xs = [x0 + (x1 - x0) * i / N for i in range(N + 1)]
    bulge = [math.sin(math.pi * i / N) for i in range(N + 1)]
    # the eyeball under the lids: a low almond mound, mostly inside the head
    c, nn = head_surface(ang(7.85), 7.85)
    ax = (head_surface(ang(x1), x1)[0] - head_surface(ang(x0), x0)[0])          # along the slit
    ax = (ax - nn * ax.dot(nn)).normalized()
    R = Matrix((ax, nn.cross(ax), nn)).transposed().to_4x4()                   # x along the slit, z out of the head
    ellipsoid(L, 'lid', tuple(c - nn * 0.62), (2.05, 0.95, 1.0), n=16, rings=8, R=R)
    mound = [0.36 * bb ** 0.8 for bb in bulge]                # the lids' top over the head's surface
    # the upper lid, heavy, rolled down over the eye; the lower lid, thinner, rising to meet it
    for off, lift, r in ((-0.05, 1.0, 0.3), (0.05, 0.85, 0.2)):
        Q = []
        for x, bb, m in zip(xs, bulge, mound):
            p, n_ = head_surface(ang(x, off * bb ** 0.5), x)
            Q.append(tuple(p + n_ * (m * lift + 0.02)))
        tube(L, 'lid', Q, [0.04 + r * bb ** 0.7 for bb in bulge], n=10, tip=True)
    # the seam: the dark slit where they meet, in the groove between them
    P = [head_surface(ang(x), x) for x in xs]
    tube(L, 'nostril', [tuple(p + n_ * (m * 0.95 + 0.04)) for (p, n_), m in zip(P, mound)],
         [0.03 + 0.06 * bb for bb in bulge], n=6, tip=True)
    # a fold of hide arching over the socket under the brow, a softer one below the eye
    for off, lift, r, span in ((-0.19, 0.2, 0.12, (6.0, 9.7)), (0.18, 0.12, 0.08, (6.4, 9.4))):
        Q, rr = [], []
        for i in range(17):
            f = i / 16
            x = span[0] + (span[1] - span[0]) * f
            p, n_ = head_surface(ang(x, off), x)
            Q.append(tuple(p + n_ * (lift * math.sin(math.pi * f) + 0.01)))
            rr.append(0.02 + r * math.sin(math.pi * f) ** 0.8)
        tube(L, 'lid', Q, rr, n=6, tip=True)


def build_head(b):
    scale_palette()
    material('lid', h('561a0e'), h('48150b'), spec=0.5, refl=60)        # the eyelids: finer, folded hide
    blib.PALETTE['lid'].update(scale=8.0, vcracks=(6.0, 0.3), cavity=0.9,
                               speckle=[(6.0, 0.2, h('6e2614')), (3.0, 0.15, h('2e0e08'))])
    b.tiny_px = 0
    b.ao_distance = 3.0
    b.emboss = dict(k=1.3)
    M = head_frame()
    L = Local(b, M)
    rows, centres = [], []
    n = 72
    xs = [HEAD[0][0] + (HEAD_LEN - HEAD[0][0]) * i / 139 for i in range(140)]
    for x in xs:
        row = []
        for j in range(n):
            th = 2 * math.pi * j / n
            y, z, d, c, s_ = head_point(th, x)
            nn = Vector((0.0, y, z))
            nn = nn.normalized() if nn.length > 1e-6 else Vector((0, 0, 1))
            row.append(tuple(Vector((x, y, z)) + nn * d))
        rows.append(row)
        centres.append((x, 0.0, 0.0))
    # the param loft in head space, then placed by M
    loft_param(L, 'scales', rows, centres, nv_scales=NV)
    for sgn in (1, -1):
        closed_eye(L, sgn)
    tube(L, 'scales', [(HEAD_LEN - 0.2, 0.0, -0.1), (HEAD_LEN + 0.4, 0.0, -0.2)], [0.9, 0.2], n=12, tip=True)
    for sgn in (1, -1):                                       # the nostrils: dark slits in the nose's bulbs
        a = 0.45
        y, z, d, c, s_ = head_point(sgn * a if sgn > 0 else 2 * math.pi - a, 22.1)
        ellipsoid(L, 'nostril', (22.15, y * 0.98, z * 0.98), (0.55, 0.22, 0.28), n=8, rings=4,
                  R=Matrix.Rotation(sgn * 0.5, 4, 'X'))
    for sgn in (1, -1):
        # the great horns sweeping back, a lesser pair below them, spikes along the jaw
        hp = [(1.5, sgn * 2.8, 3.6), (-3.0, sgn * 4.8, 6.0), (-9.0, sgn * 6.6, 7.6), (-14.5, sgn * 7.8, 7.4),
              (-18.0, sgn * 8.3, 5.8)]
        P = resample(hp, 0.35)
        tube(L, 'horn', [tuple(p) for p in P], [1.6 * (1 - 0.92 * (i / (len(P) - 1)) ** 0.9) + 0.05
                                                for i in range(len(P))], n=12, tip=True)
        for i in range(0, len(P) - 3, 3):                   # growth rings on the horns
            q = P[i]
            nxt = P[i + 1] - q
            r = 1.6 * (1 - 0.92 * (i / (len(P) - 1)) ** 0.9) + 0.12
            tube(L, 'horn', [tuple(q - nxt.normalized() * 0.08), tuple(q + nxt.normalized() * 0.08)], [r, r], n=12,
                 tip=False)
        for k in range(7):                                  # the crest: spikes radiating back round the skull
            a = math.radians(18 + 22 * k)                     # from beside the top down to the jaw's corner
            base = Vector((0.6 - 0.25 * k, sgn * 4.4 * math.sin(a), 4.4 * math.cos(a)))
            out = Vector((-1.0, sgn * math.sin(a) * 0.9, math.cos(a) * 0.9)).normalized()
            ln = 4.8 - 0.35 * abs(k - 2)
            tipv = base + out * ln
            tube(L, 'horn', [tuple(base), tuple(base + out * ln * 0.55 + Vector((-0.3, 0, 0.15))), tuple(tipv)],
                 [0.55, 0.3, 0.03], n=7, tip=True)
        hp2 = [(0.5, sgn * 4.0, 1.4), (-4.0, sgn * 6.4, 2.2), (-8.5, sgn * 7.6, 1.6)]
        P = resample(hp2, 0.35)
        tube(L, 'horn', [tuple(p) for p in P], [0.9 * (1 - 0.9 * i / (len(P) - 1)) + 0.04 for i in range(len(P))], n=9,
             tip=True)
        for k in range(6):                                  # cheek and jaw spikes, pointing back and out
            x = 6.0 - 1.4 * k
            base = Vector((x, sgn * (keyed([(q[0], q[1]) for q in HEAD], x)[0] * 0.95), -2.6 + 0.2 * k))
            tipv = base + Vector((-2.2 - 0.3 * k, sgn * (1.4 + 0.2 * k), -0.6))
            tube(L, 'horn', [tuple(base), tuple((base + tipv) / 2 + Vector((0, 0, 0.2))), tuple(tipv)],
                 [0.45, 0.25, 0.03], n=7, tip=True)
        for k in range(11):                                 # the upper teeth over the lip, a fang near the front
            x = 9.8 + 1.27 * k
            hw = keyed([(q[0], q[1]) for q in HEAD], x)[0]
            fang = k == 8
            ln = 1.6 if fang else 0.55 + 0.25 * math.sin(k * 2.1)
            base = Vector((x, sgn * hw * 0.93, -0.35))
            tube(L, 'teeth', [tuple(base), tuple(base + Vector((0.15, sgn * 0.05, -ln)))],
                 [0.32 if fang else 0.2, 0.02], n=6, tip=True)
        for k in range(7):                                  # ridge spikes along the top of the snout
            x = 10.4 + 1.8 * k
            top = keyed([(q[0], q[2]) for q in HEAD], x)[0]
            base = Vector((x, sgn * 1.1, top * 0.92))
            tube(L, 'horn', [tuple(base), tuple(base + Vector((-0.5, sgn * 0.2, 0.55 - 0.04 * k)))], [0.25, 0.02], n=6,
                 tip=True)


# --------------------------------------------------------------------------- Smaug: legs, spikes, right wing (mesh 6)
# v9 (2026-11-29, the user: "the wings ... don't blend very well with the rest of the model. I would like them to have
# more bat-like features ... and be properly attached to the dragon body"): each wing is now ONE SKIN. The membrane
# panels (propatagium in front of the arm, the panels between the fingers, the plagiopatagium from the last finger
# back to his flank) share their edge vertices exactly, the bones are RIDGES raised out of that skin (the membrane
# runs over them like a bat's, no tubes laid on top, no ball joints), the arm grows out of a shoulder muscle that is
# part of his hide (BULGES) and the membrane's root lies along his flank, hugging the body (push_out) before it
# leaves it. Long thin fingers with knuckles, no claws on them; the free thumb with its hooked claw at the wrist.
def claw(b, base, direction, length, r):
    d = Vector(direction).normalized()
    down = Vector((0, 0, -1))
    pts = [base, base + d * length * 0.5 + down * length * 0.1, base + d * length * 0.8 + down * length * 0.45]
    tube(b, 'claw', [tuple(p) for p in pts], [r, r * 0.6, 0.02], n=7, tip=True)


def gz(x, y):
    return max(height(x, y), 0.0)


def _arclen(P):
    L = [0.0]
    for a, c in zip(P, P[1:]):
        L.append(L[-1] + (c - a).length)
    return L


def _at(P, L, s):
    """The point at fraction s (0..1) of the length along the polyline P (cumulative lengths L)."""
    d = max(0.0, min(1.0, s)) * L[-1]
    i = 0
    while i < len(L) - 2 and L[i + 1] < d:
        i += 1
    return P[i].lerp(P[i + 1], (d - L[i]) / max(1e-6, L[i + 1] - L[i]))


def _even(P, n):
    """n + 1 points evenly along the polyline P."""
    P = [Vector(q) for q in P]
    L = _arclen(P)
    return [_at(P, L, i / n) for i in range(n + 1)]


def _idx_at(E, x):
    """Linear interpolation in the sample list E at fraction x of its length (by index)."""
    f = max(0.0, min(1.0, x)) * (len(E) - 1)
    i = min(int(f), len(E) - 2)
    return E[i].lerp(E[i + 1], f - i)


def knuckled(n, r0, r1, joints=(), bump=0.2, width=0.035, ex=0.9):
    """Radii along a bone of n + 1 samples: r0 tapering to r1 (ex > 1: stays thick longer), swelling at the
    joints (fractions)."""
    return [r0 + (r1 - r0) * (i / n) ** ex + sum(bump * r0 * g(i / n - j, width) for j in joints)
            for i in range(n + 1)]


class Skin:
    """A wing's membrane as ONE mesh: panels between edge-sample lists that share their edge vertices exactly
    (merged by position), bones raised as ridges out of the skin along the vertex normals, a hem down round the free
    edges. ref(q) = the outward direction there (off the gold, out of his body): orients every panel the same way."""

    def __init__(self, ref, clear):
        self.ref, self.clear = ref, clear
        self.key, self.P, self.F, self.bones, self.veins = {}, [], [], [], []

    def vid(self, q):
        k = (round(q.x, 3), round(q.y, 3), round(q.z, 3))
        i = self.key.get(k)
        if i is None:
            i = self.key[k] = len(self.P)
            self.P.append(Vector(q))
        return i

    def point_fn(self, EA, EB, scallop, seed, slack=0.35, fold=1.0, pleat=0.0, clear=None):
        """The membrane between two edges at row i, fraction f across: lerped between them (the trailing edge
        scalloped in towards the start), sagging off the bones, lying in loose folds, its free edge lifting a little;
        never inside his body nor under the coins."""
        rng = random.Random(seed)
        ph = [rng.uniform(0, 6.3) for _ in range(4)]
        m = len(EA) - 1
        clear = self.clear if clear is None else clear

        def point(i, f):
            r = i / m
            re = r * (1.0 - scallop * max(0.0, math.sin(math.pi * f)) ** 1.3)
            a, c = _idx_at(EA, re), _idx_at(EB, re)
            q = a.lerp(c, f)
            span = (a - c).length
            sf = math.sin(math.pi * f)
            z = q.z - span * slack * sf
            w = max(0.0, sf) ** 0.6 * smooth(re / 0.25)
            k = min(1.0, span / 8.0)
            fo = fold * ((0.75 * k + 0.2) * (0.5 + 0.5 * math.sin(2 * math.pi * ((1.6 + 1.6 * k) * f + 0.5 * re)
                                                                   + ph[0])) ** 2 +
                         0.22 * (0.5 + 0.5 * math.sin(2 * math.pi * ((4.5 + 3 * k) * f - 1.3 * re) + ph[1])) +
                         0.1 * (0.5 + 0.5 * math.sin(2 * math.pi * (11 * f + 2.5 * re) + ph[2])))
            curl = 0.45 * smooth((re - 0.8) / 0.2) * sf * (0.5 + 0.5 * math.sin(9 * f + ph[2]))
            q = Vector((q.x, q.y, z + w * fo * 0.6 + curl))
            if pleat:
                q = q + self.ref(q) * (pleat * span * 0.5 * sf * smooth(re / 0.3))
            if body_local(q)[6] > -0.9:     # deep inside him (by the shoulder) it stays hidden there: pushing
                q = push_out(q, clear)        # every row there onto one patch of hide crumpled the skin
            q.z = max(q.z, gz(q.x, q.y) + clear)
            return q
        return point

    def panel(self, EA, EB, nc, point, veins=0, seed=0):
        m = len(EA) - 1
        assert len(EB) == m + 1, (len(EA), len(EB))
        fs = [0.5 - 0.5 * math.cos(math.pi * j / nc) for j in range(nc + 1)]       # fine next to the bones
        G = [[EA[i] if j == 0 else EB[i] if j == nc else point(i, fs[j]) for j in range(nc + 1)] for i in range(m + 1)]
        ids = [[self.vid(q) for q in row] for row in G]
        faces = []
        for i in range(m):
            for j in range(nc):
                f = tuple(dict.fromkeys((ids[i][j], ids[i][j + 1], ids[i + 1][j + 1], ids[i + 1][j])))
                if len(f) >= 3:
                    faces.append(f)
        acc = 0.0
        for f in faces[::5]:
            a, b_, c = self.P[f[0]], self.P[f[1]], self.P[f[2]]
            acc += (b_ - a).cross(c - a).dot(self.ref(a))
        if acc < 0:
            faces = [f[::-1] for f in faces]
        self.F += faces
        rng = random.Random(seed)
        for v in range(veins):                                 # veins, each with a branch or two
            f0 = (v + 0.5 + rng.uniform(-0.15, 0.15)) / veins
            ph = rng.uniform(0, 6.3)
            self.veins.append(([point(int(round(m * (0.06 + 0.86 * k / 30))), f0 + 0.05 * math.sin(k * 0.5 + ph + v))
                                for k in range(31)], 0.15, 0.05))
            for _ in range(2):
                k0 = rng.randint(6, 20)
                df = rng.choice((-1, 1)) * rng.uniform(0.08, 0.16)
                self.veins.append(([point(int(round(m * (0.06 + 0.86 * (k0 + k) / 30))), f0 + df * k / 8)
                                    for k in range(9)], 0.09, 0.03))
        return G

    def bone(self, pts, radii):
        self.bones.append(([tuple(p) for p in pts], list(radii)))

    def ridge(self, P):
        """The bones' height over the membrane at the points P (numpy N x 3): a rounded ridge with a soft fillet."""
        import numpy as np
        D = np.zeros(len(P))
        for pts, radii in self.bones:
            A = np.array(pts)
            R = np.array(radii)
            for i in range(len(A) - 1):
                a, d = A[i], A[i + 1] - A[i]
                ll = float(d.dot(d)) or 1e-9
                t = np.clip(((P - a) @ d) / ll, 0.0, 1.0)
                dist = np.linalg.norm(P - (a + t[:, None] * d), axis=1)
                r = R[i] + t * (R[i + 1] - R[i])
                W = 1.8 * r
                D = np.maximum(D, r * np.clip(1.0 - (dist / W) ** 2, 0.0, 1.0) ** 1.25)
        return D

    def orient(self):
        """Wind every face the same way as its neighbours (breadth first over shared edges), then the whole skin so
        that it faces along ref (area-weighted): no panel shows its back, whatever folds it makes."""
        F = [list(f) for f in self.F]
        edge = {}
        for i, f in enumerate(F):
            for k in range(len(f)):
                a, c = f[k], f[(k + 1) % len(f)]
                edge.setdefault((min(a, c), max(a, c)), []).append(i)
        seen = [False] * len(F)
        for s0 in range(len(F)):
            if seen[s0]:
                continue
            seen[s0] = True
            todo, comp = [s0], [s0]
            while todo:
                i = todo.pop()
                f = F[i]
                for k in range(len(f)):
                    a, c = f[k], f[(k + 1) % len(f)]
                    for j in edge[(min(a, c), max(a, c))]:
                        if seen[j]:
                            continue
                        g = F[j]
                        same = any(g[m] == a and g[(m + 1) % len(g)] == c for m in range(len(g)))
                        if same:
                            g.reverse()
                        seen[j] = True
                        todo.append(j)
                        comp.append(j)
            acc = 0.0
            for i in comp:
                f = F[i]
                p0 = self.P[f[0]]
                for k in range(1, len(f) - 1):
                    acc += (self.P[f[k]] - p0).cross(self.P[f[k + 1]] - p0).dot(self.ref(p0))
            if acc < 0:
                for i in comp:
                    F[i].reverse()
        self.F = [tuple(f) for f in F]

    def finish(self, b, mat, thick=0.08):
        """The skin as a thin closed membrane: the outer face with the bones raised out of it, the inner face a
        little under the membrane (reversed), a rim joining them round the free edges."""
        import numpy as np
        self.orient()
        P = np.array([tuple(q) for q in self.P])
        N = np.zeros_like(P)
        for f in self.F:
            for k in range(1, len(f) - 1):
                a, c, d = P[f[0]], P[f[k]], P[f[k + 1]]
                n = np.cross(c - a, d - a)
                for v in (f[0], f[k], f[k + 1]):
                    N[v] += n
        ln = np.linalg.norm(N, axis=1)
        R = np.array([tuple(self.ref(q)) for q in self.P])
        for i in np.where(ln < 1e-9)[0]:
            N[i] = R[i]
        N /= np.linalg.norm(N, axis=1)[:, None]
        # offsets along the smooth reference direction, leaning a little to the mesh's own normal: where the panels
        # converge in slivers (the wrist) the mesh normals are noise and the layers would cross
        side_ = np.sign((N * R).sum(1))[:, None]
        O = R * side_ * 0.75 + N * 0.25         # on the side the faces are wound to (a pleat may fold over)
        O /= np.linalg.norm(O, axis=1)[:, None]
        D = self.ridge(P)
        Q = P + O * D[:, None]
        nv = len(P)
        verts = [tuple(q) for q in Q] + [tuple(q) for q in (P - O * thick)]
        bonef = [f for f in self.F if sum(D[v] for v in f) / len(f) > 0.17]    # the bones: his hide's colour
        faces = [f for f in self.F if sum(D[v] for v in f) / len(f) <= 0.17]
        faces += [tuple(v + nv for v in f[::-1]) for f in self.F]                 # the underside
        cnt = {}
        for f in self.F:
            for k in range(len(f)):
                a, c = f[k], f[(k + 1) % len(f)]
                cnt.setdefault((min(a, c), max(a, c)), []).append((a, c))
        for key, uses in cnt.items():                                             # the rim
            if len(uses) == 1:
                a, c = uses[0]
                faces.append((a, a + nv, c + nv, c))
        b.add(verts, faces, mat, smooth=True)
        if bonef:
            b.add(verts, bonef, 'wingbone', smooth=True)       # the same vertices: merged again by the bake
        for pts, r0, r1 in self.veins:                      # half sunk into the skin
            Pv = np.array([tuple(q) for q in pts])
            Dv = self.ridge(Pv)
            V = [Vector(tuple(q)) + self.ref(q) * (dv + 0.03) for q, dv in zip(pts, Dv)]
            if len(V) > 2:
                tube(b, 'vein', [tuple(q) for q in V], [r0 + (r1 - r0) * k / (len(V) - 1) for k in range(len(V))],
                     n=5, tip=True)
        return len(verts)


def _ref_left(q):
    """Out of the left wing's skin: up off the gold, turning to out of his body near his flank."""
    p, t, side, up, sn, phi, dist = body_local(q)
    k = 1.0 - smooth((dist - 0.5) / 3.0)
    n = Vector((0.0, 0.0, 1.0)) * (1 - k) + (side * math.sin(phi) + up * math.cos(phi)) * k
    return n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))


def _ref_body(q):
    p, t, side, up, sn, phi, dist = body_local(q)
    return ((side * math.sin(phi) + up * math.cos(phi)) + Vector((0.0, 0.0, 0.25))).normalized()


def upper_arm(b, hum, k_end, r0, r1):
    """The scaly upper arm out of the shoulder (the body's own painted scales): from deep in his chest along the
    humerus to sample k_end, where the wing's leathery skin takes over; it also encloses the point where the skin's
    panels converge."""
    d = (hum[1] - hum[0]).normalized()
    P = [hum[0] - d * 1.5] + hum[:k_end + 1]
    P = resample([tuple(q) for q in P], 0.3)
    n = len(P) - 1
    ptube(b, 'scales', [tuple(q) for q in P], [r0 + (r1 - r0) * (i / n) ** 1.3 for i in range(n + 1)], n=16)


def wrist_knob(b, W, along, r, up=None):
    """The carpal joint: a smooth knob where the forearm ends and the fingers spread (it also covers the point where
    every panel of the skin converges)."""
    up = Vector((0.0, 0.0, 1.0)) if up is None else Vector(up)
    x = (along - up * along.dot(up)).normalized()
    y = up.cross(x)
    R = Matrix((x, y, up)).transposed().to_4x4()
    ellipsoid(b, 'wingbone', tuple(W + up * (r * 0.25)), (r * 1.5, r * 1.15, r * 0.8), n=16, rings=9, R=R)


def thumb(b, W, fwd, mat, on_gold=True):
    """The free thumb at the wrist, its hooked claw dug into the coins (or, folded, lying along his flank)."""
    Z = Vector((0.0, 0.0, 1.0))
    th0 = W + fwd * 0.6
    th1 = th0 + fwd * 2.2
    th1 = Vector((th1.x, th1.y, gz(th1.x, th1.y) + 0.6)) if on_gold else push_out(th1 - Z * 0.6, 0.5)
    P = resample([tuple(th0), tuple(th0.lerp(th1, 0.5) + Z * 0.5), tuple(th1)], 0.3)
    tube(b, mat, [tuple(q) for q in P], [0.6 - 0.2 * i / (len(P) - 1) for i in range(len(P))], n=9, tip=False)
    claw(b, th1, (th1 - th0) + Vector((0, 0, -0.3)), 2.0, 0.42)


# --------------------------------------------------------------------------- the left wing (mesh 7)
# The user (2026-11-26): "the left wing ... resting on top of the central tile pile of gold ... looking somewhat like a
# bat wing ... as if the dragon is just taking a nap". Spread over the gold inside his coil like a blanket: the arm from
# the shoulder at the front of his chest down onto the coins, the wrist near his jaw (the thumb's claw hooked into
# the coins), four long fingers fanned back towards his tail, the membrane between them draped over the coins in loose
# folds, its trailing edge scalloped between the finger tips, the last panel rising to his flank.
LW_ELBOW = (-12.0, -10.0)
LW_WRIST = (-4.0, -18.0)
LW_TIPS = [(3.0, -24.5), (15.0, -23.0), (17.5, -12.0), (10.0, -9.5)]   # fingers II..V (the third the longest)
LW_SHOULDER = (29.5, 1.42)           # (percent of the length, th): the front of his chest, his left side (BULGES[0])
LW_FLANK = (32.0, 54.0, 1.72)        # the membrane's root along his flank (percent .. percent, th)
LW_CLEAR = 0.3                       # the membrane's height over the coins / his hide
NH, NF, ND = 14, 16, 40              # samples: humerus, forearm, each finger
_LW = {}


def lw_skeleton():
    """The bones of the left wing as sample lists (shared by the panels): arm (humerus + forearm), fingers II..V, the
    membrane's root along his flank, the front edge of the propatagium."""
    if _LW:
        return _LW
    S, Sn = surf(LW_SHOULDER[0], LW_SHOULDER[1], -1.8)          # deep in the shoulder's muscle (the skin's
                                                                   # panels converge there, hidden)
    E = Vector((LW_ELBOW[0], LW_ELBOW[1], 0.0))
    W = Vector((LW_WRIST[0], LW_WRIST[1], 0.0))
    E.z = gz(E.x, E.y) + LW_CLEAR
    W.z = gz(W.x, W.y) + LW_CLEAR
    hum = _even(resample([tuple(S), tuple(S + Sn * 1.2 + (E - S) * 0.25),
                          tuple(S.lerp(E, 0.6) + Vector((0.0, 0.0, 0.8))), tuple(E)], 0.2), NH)
    hum = [hum[0]] + [push_out(q, 0.5) for q in hum[1:]]
    for q in hum[1:]:
        q.z = max(q.z, gz(q.x, q.y) + LW_CLEAR)
    fore = _even(resample([tuple(E), tuple(E.lerp(W, 0.5) + Vector((-0.9, -0.6, 0.0))), tuple(W)], 0.2), NF)
    for q in fore:
        q.z = gz(q.x, q.y) + LW_CLEAR
    arm = hum + fore[1:]
    fingers = []
    for k, (tx, ty) in enumerate(LW_TIPS):
        T = Vector((tx, ty, 0.0))
        d = T - W
        n_ = Vector((-d.y, d.x, 0.0)).normalized()
        bow = (0.9, 1.3, 1.1, -0.8)[k]               # the fingers bowed a little, relaxed
        P = _even(resample([tuple(W), tuple(W.lerp(T, 0.36) + n_ * bow * 0.6), tuple(W.lerp(T, 0.7) + n_ * bow),
                            tuple(T)], 0.2), ND)
        P[0] = W.copy()
        for i, q in enumerate(P[1:]):
            q.z = gz(q.x, q.y) + LW_CLEAR + 0.3 * (1 - (i + 1) / ND)   # the bones ride over the sagging skin
        fingers.append(P)
    # the propatagium's front edge: in front of the arm, from the shoulder to the wrist
    LA = _arclen(arm)
    front = [arm[0].copy()]
    for i in range(1, len(arm) - 1):
        s = LA[i] / LA[-1]
        dd = arm[i + 1] - arm[i - 1]
        dd.z = 0.0
        dd.normalize()
        q = arm[i] + Vector((dd.y, -dd.x, 0.0)) * (2.4 * math.sin(math.pi * s) ** 0.8)
        q = push_out(q, LW_CLEAR)
        q.z = max(gz(q.x, q.y) + LW_CLEAR, min(q.z, arm[i].z - 0.3))
        front.append(q)
    front.append(arm[-1].copy())
    # the root along his flank, from the shoulder back to the thigh, then along the top of the thigh to the knee as a
    # bat's membrane reaches its leg (as many samples as arm + finger V)
    fl = [S] + [surf(LW_FLANK[0] + (LW_FLANK[1] - LW_FLANK[0]) * k / 30, LW_FLANK[2], -0.15)[0] for k in range(31)]
    lg = leg_skeleton(1)
    th_ = lg['thigh']
    for i in range(len(th_) // 3, len(th_)):
        q = th_[i]
        dd = (th_[min(i + 1, len(th_) - 1)] - th_[max(i - 1, 0)]).normalized()
        o = (Vector((0.0, 0.0, 1.0)) - dd * dd.z).normalized()
        fl.append(q + o * (lg['radii'][i] * 0.85))
    flank = _even(fl, len(arm) + ND - 1)
    flank[0] = S.copy()
    _LW.update(S=S, Sn=Sn, E=E, W=W, hum=hum, fore=fore, arm=arm, fingers=fingers, front=front, flank=flank)
    return _LW


def left_wing(b):
    sk = lw_skeleton()
    arm, fingers, front, flank, W, E = sk['arm'], sk['fingers'], sk['front'], sk['flank'], sk['W'], sk['E']
    skin = Skin(_ref_left, LW_CLEAR)
    skin.panel(front, arm, 7, skin.point_fn(front, arm, 0.0, 70, slack=0.1, fold=0.3))
    for k in range(3):
        A, B = fingers[k], fingers[k + 1]
        skin.panel(A, B, 18, skin.point_fn(A, B, 0.22, 80 + k), veins=2, seed=80 + k)
    B = arm + fingers[3][1:]
    skin.panel(flank, B, 26, skin.point_fn(flank, B, 0.16, 90), veins=5, seed=90)
    # the bones: the humerus out of the shoulder's muscle, the forearm, the wrist, four long knuckled fingers
    skin.bone(arm, knuckled(len(arm) - 1, 2.2, 1.15, joints=(NH / (len(arm) - 1), 1.0), bump=0.28, width=0.05))
    for P in fingers:
        skin.bone(P, knuckled(len(P) - 1, 0.95, 0.22, joints=(0.0, 0.36, 0.7), bump=0.3, width=0.03, ex=1.7))
    n = skin.finish(b, 'membrane')
    upper_arm(b, sk['hum'], 9, 3.3, 1.6)
    wrist_knob(b, W, (W - E).normalized(), 1.5)
    fd = (W - E).normalized()
    thumb(b, W, Vector((fd.y, -fd.x, 0.0)) * 0.6 + fd * 0.8, 'membrane')
    return n


def under_left_wing(x, y, margin=1.0):
    """Is (x, y) under the left wing (its outline: shoulder, elbow, wrist, the finger tips, back along the flank)?"""
    sk = lw_skeleton()
    if 'outline' not in sk:
        o = [sk['S'], sk['E'], sk['W'] + Vector((-1.5, -1.5, 0))] + [Vector((tx, ty, 0)) for tx, ty in LW_TIPS] + \
            sk['flank'][::-1]
        sk['outline'] = [(q.x, q.y) for q in o]
    poly = sk['outline']
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
        vx, vy = x2 - x1, y2 - y1
        tt = max(0.0, min(1.0, ((x - x1) * vx + (y - y1) * vy) / max(1e-9, vx * vx + vy * vy)))
        if math.hypot(x - x1 - tt * vx, y - y1 - tt * vy) < margin:
            return True
    return inside


def wing_palette():
    material('vein', h('5a1c10'), h('4a160c'), spec=0.4, refl=40)
    blib.PALETTE['vein'].update(scale=3.0, cavity=0.5)
    material('wingbone', h('5c2213') if not __import__('os').environ.get('DBG_BONE') else h('30c0ff'), h('4e1c10'), spec=0.5, refl=60)      # the hide over the wing's bones
    blib.PALETTE['wingbone'].update(scale=5.0, vcracks=(4.0, 0.3), cavity=0.7,
                                    speckle=[(3.0, 0.18, h('6e2a16')), (1.2, 0.12, h('3a120a'))])


def build_wing(b):
    scale_palette()
    wing_palette()
    b.tiny_px = 0
    b.ao_distance = 4.0
    b.emboss = dict(k=1.3)
    left_wing(b)


# --------------------------------------------------------------------------- the right wing, folded (in mesh 6)
RW = 2 * math.pi                     # th on his right side = RW - angle from the top


def right_wing(b):
    """'wings folded like an immeasurable bat': the right wing folded against his right flank as a bat folds it: the
    humerus back from the shoulder, the elbow raised over his back, the forearm forward along the top of the flank to
    the wrist by the shoulder, the four fingers folded back from the wrist along the flank towards the thigh, the
    membrane between them in pleats, the plagiopatagium tucked in beneath them, all one skin."""
    Z = Vector((0.0, 0.0, 1.0))
    S = surf(31.0, RW - 1.2, -1.8)[0]
    E = surf(43.5, RW - 0.6, 1.2)[0] + Z * 2.6
    W = surf(27.0, RW - 0.85, 1.0)[0]
    hum = _even(resample([tuple(S), tuple(S.lerp(E, 0.5) + Z * 0.8), tuple(E)], 0.2), 16)
    hum = [hum[0]] + [push_out(q, 0.5) for q in hum[1:]]
    fore = _even(resample([tuple(W), tuple(W.lerp(E, 0.5) + Z * 1.2), tuple(E)], 0.2), ND)
    fore = [push_out(q, 0.6) for q in fore]
    tips = [(54.0, 0.8, 0.5), (60.0, 1.05, 0.4), (57.0, 1.4, 0.35), (51.0, 1.75, 0.3)]
    fingers = []
    for k, (sn, a, out) in enumerate(tips):
        T = surf(sn, RW - a, out)[0]
        M = surf((27.0 + sn) / 2, RW - (0.85 + a) / 2, 1.6 - 0.2 * k)[0]
        P = _even(resample([tuple(W), tuple(M), tuple(T)], 0.2), ND)
        P = [W.copy()] + [push_out(q, 0.45) for q in P[1:]]
        fingers.append(P)
    skin = Skin(_ref_body, 0.45)
    cols = [fore] + fingers
    for k in range(4):
        A, B = cols[k], cols[k + 1]
        skin.panel(A, B, 12, skin.point_fn(A, B, 0.18, 120 + k, slack=0.06, fold=0.12,
                                           pleat=(0.3 if k % 2 == 0 else 0.1)), veins=1, seed=120 + k)
    # the plagiopatagium, tucked in under the folded fingers: from the flank to the humerus and on to finger V's tip
    trail = _even([E, E.lerp(fingers[3][-1], 0.5) + Z * 0.5, fingers[3][-1]], ND)
    trail = [E.copy()] + [push_out(q, 0.3) for q in trail[1:-1]] + [fingers[3][-1].copy()]
    B = hum + trail[1:]
    fl = [S] + [surf(33.0 + 26.0 * k / 30, RW - 1.75, -0.15)[0] for k in range(31)]
    flank = _even(fl, len(B) - 1)
    flank[0] = S.copy()
    skin.panel(flank, B, 16, skin.point_fn(flank, B, 0.12, 130, slack=0.06, fold=0.15, clear=0.2), veins=2, seed=130)
    skin.bone(hum, knuckled(len(hum) - 1, 1.9, 1.5, joints=(1.0,), bump=0.25, width=0.06))
    skin.bone(fore, knuckled(len(fore) - 1, 1.0, 1.35, joints=(0.0, 1.0), bump=0.35, width=0.04))
    for P in fingers:
        skin.bone(P, knuckled(len(P) - 1, 0.8, 0.2, joints=(0.36, 0.7), bump=0.3, width=0.03, ex=1.7))
    n = skin.finish(b, 'membrane')
    upper_arm(b, hum, 9, 3.0, 1.45)
    wrist_knob(b, W, (W - E).normalized(), 1.25, _ref_body(W))
    p, t, side, up, sn = at_s(27.0)
    thumb(b, W, (-t * 0.8 - side * 0.3).normalized() * 0.9, 'membrane', on_gold=False)
    return n


_LEG = {}


def leg_skeleton(sgn):
    """A hind leg sprawled like a resting crocodile's: the thigh out and forward, the knee bent beside his belly, the
    shin back and down, the foot flat on the coins (its toes spread forward and out)."""
    if sgn in _LEG:
        return _LEG[sgn]
    th = 1.8 if sgn > 0 else RW - 1.8
    hip = surf(61.0, th, -1.8)[0]
    p, t, side, up, sn = at_s(61.0)
    fwd = Vector((-t.x, -t.y, 0.0)).normalized()
    outd = Vector((side.x, side.y, 0.0)).normalized() * sgn
    knee = hip + fwd * 3.8 + outd * 5.2
    knee.z = max(gz(knee.x, knee.y) + 2.4, min(hip.z - 0.5, gz(knee.x, knee.y) + 3.5))
    hock = knee - fwd * 4.6 + outd * 1.6
    hock.z = gz(hock.x, hock.y) + 1.1
    foot = hock + fwd * 1.8 + outd * 0.6
    foot.z = gz(foot.x, foot.y) + 0.75
    thigh = resample([tuple(hip), tuple(hip.lerp(knee, 0.45) + outd * 0.3 + Vector((0, 0, 0.6))), tuple(knee)], 0.4)
    nt = len(thigh) - 1
    radii = [3.0 - 1.1 * (i / nt) + 0.35 * math.sin(math.pi * min(1.0, 1.6 * i / nt)) for i in range(nt + 1)]
    _LEG[sgn] = dict(hip=hip, knee=knee, hock=hock, foot=foot, fwd=fwd, outd=outd, thigh=thigh, radii=radii)
    return _LEG[sgn]


def hind_leg(b, sgn):
    """A hind leg folded under him as he lies (a resting lizard's): the thigh out of its muscle on the flank, the
    knee forward beside the belly, the shin back down, the foot flat on the gold with four clawed toes forward."""
    sk = leg_skeleton(sgn)
    hip, knee, hock, foot, fwd, outd = sk['hip'], sk['knee'], sk['hock'], sk['foot'], sk['fwd'], sk['outd']
    thigh = sk['thigh']
    ptube(b, 'scales', [tuple(q) for q in thigh], sk['radii'], n=16)
    shin = resample([tuple(knee), tuple(knee.lerp(hock, 0.5) + outd * 0.3 + Vector((0, 0, 0.3))), tuple(hock)], 0.4)
    ns = len(shin) - 1
    ptube(b, 'scales', [tuple(q) for q in shin], [1.95 - 0.85 * i / ns + 0.25 * g(i / ns, 0.12) for i in range(ns + 1)],
          n=14)
    met = resample([tuple(hock), tuple(foot)], 0.35)
    ptube(b, 'scales', [tuple(q) for q in met], [1.15 - 0.15 * i / (len(met) - 1) for i in range(len(met))], n=12)
    for k in range(4):
        a = (-0.35 + 0.33 * k) * sgn
        d = (fwd * math.cos(a) + outd * math.sin(a)).normalized()
        base = foot + d * 0.7
        tip = base + d * 2.3
        tip.z = gz(tip.x, tip.y) + 0.45
        base.z = max(base.z, gz(base.x, base.y) + 0.55)
        toe = resample([tuple(base), tuple(tip)], 0.4)
        ptube(b, 'scales', [tuple(q) for q in toe], [0.58] * (len(toe) - 1) + [0.42], n=8)
        claw(b, Vector(toe[-1]), d, 1.6, 0.4)


def dorsal_spikes(b):
    """Spikes along the spine from the nape to the tail's tip, biggest over the shoulders, raked back."""
    sn = 2.0
    while sn < SECT[-1][0] - 2:
        p, t, side, up, s2 = at_s(sn)
        rw, rh = keyed(SECT, s2)
        top = p + up * (rh * 1.08)
        hgt = max(0.4, 0.55 * rh) * (1.0 + 0.25 * math.sin(sn * 0.7))
        tipp = top + up * hgt + t * hgt * 0.7
        tube(b, 'horn', [tuple(top - up * 0.3), tuple(top + up * hgt * 0.5 + t * hgt * 0.15), tuple(tipp)],
             [max(0.18, 0.28 * rh), max(0.1, 0.14 * rh), 0.02], n=7, tip=True)
        sn += max(1.3, 0.45 * rh + 0.9)


def build_limbs(b):
    scale_palette()
    wing_palette()
    b.tiny_px = 0
    b.ao_distance = 4.0
    b.emboss = dict(k=1.3)
    right_wing(b)
    hind_leg(b, 1)
    hind_leg(b, -1)
    dorsal_spikes(b)


def build_crust(b):
    """His long pale belly 'crusted with gems and fragments of gold from his long lying on his costly bed' (the
    'waistcoat of fine diamonds'), but for the bare patch in the hollow of his left breast."""
    treasure_palette()
    coin_palette()
    b.tiny_px = 0
    b.ao_distance = 1.5
    rng = random.Random(1941)
    cam = Vector((0.0, -0.62, 0.78))
    patch = None
    for (p, t, side, up, sn) in spine():
        if not 22.0 <= sn <= 72.0 or rng.random() < 0.25:
            continue
        for _ in range(5):
            th = math.pi + rng.uniform(-1.15, 1.15)
            y, z = section(th, sn)
            q = p + side * y + up * z
            nrm = (side * math.sin(th) * 0.8 + up * math.cos(th)).normalized()
            if nrm.dot(cam) < 0.05 or q.z < height(q.x, q.y) + 0.3:
                continue
            if patch is None and 33.0 < sn < 35.0:
                y2, z2 = section(math.pi - 0.5, sn)          # the hollow of his LEFT breast (left = +side here)
                patch = p + side * y2 + up * z2
            if patch is not None and (q - patch).length < 2.2:
                continue
            R = nrm.to_track_quat('Z', 'X').to_matrix().to_4x4() @ Matrix.Rotation(rng.uniform(0, 6.3), 4, 'Z')
            if rng.random() < 0.62:
                r = rng.uniform(0.22, 0.5)
                ellipsoid(b, rng.choice(('gemR', 'gemR', 'gemG', 'gemB', 'gemP', 'arken')), tuple(q + nrm * r * 0.1),
                          (r, r * 0.8, r * 0.38), n=6, rings=3, R=R)
            else:
                r = rng.uniform(0.35, 0.6)
                lathe(b, rng.choice(('coin1', 'coin2', 'coin3')), [(0.0, 0.0), (r, 0.0), (r, 0.1), (0.0, 0.1)], 7,
                      M=Matrix.Translation(q - nrm * 0.02) @ R, smooth=True)


# --------------------------------------------------------------------------- the rig: he BREATHES (v9)
# The user (2026-11-29): "the model of his body slowly expands and contracts, to depict his breathing ... not too fast,
# a huge dragon with big lung capacity; a 10 seconds loop of breath-in breath-out". ANIMATED: the dragon (body, head,
# limbs, left wing) is ONE skinned model of four meshes laid out exactly like Treebeard's (proven in game: one static
# model, then one skinned model of several meshes with blended 4-weight skinning, a root and child bones on real
# curves); the gold stays the static model. ANIMATED = False rebuilds the approved v8 layout (everything static).
#
# Breathing = a smooth EXPANSION FIELD: every vertex moves out of his ribcage along the hide's outward direction (up
# on his back, out on his flanks; the belly on the gold only spreads sideways), by BREATH at full breath over the
# ribcage, fading to nothing at the neck root and behind the hips, and with the distance off the hide for what hangs
# on him (spikes and the folded wing ride on it; the legs' feet and the spread wing's far parts stay on the coins).
# Skinning can only blend bone transforms, so the field is built from five TRANSLATION bones, one per world direction
# (+x, -x, +y, -y, +z), each moving BREATH_M at full breath on a D3K8uC8u position curve (the format proven in game on
# Bag End's puffs): a vertex that should move by d gets weights |d.x| / M on the x bone of d.x's sign, and so on, the
# rest on the still bone; sum w_i * move_i = d exactly (up to the 8-bit weights: ~0.01 units).
ANIMATED = True
LOOP = 10.0
SPANS = 120                          # the head's rotation curve: fine enough for the snort (0.1 s)
# v10 (2026-11-29, the user: "the breath-in duration is good, the breath-out a little faster; increase the expansion
# a little so it is more noticeable; flame and smoke from his mouth when exhaling, as if snoring; some small motion of
# the head"): BREATH 1.25 -> 1.75, the breath out 4.3 -> 2.9 s, the head bone, the snore effects (SNORE below).
BREATH = 1.75                        # in-game units: how far the top of his ribcage rises at the full breath
BREATH_M = 3.2                       # how far each direction bone moves at the full breath
EXHALE = (4.9, 2.9)                  # the breath out: start, length (s)
_C = (0.0, 4.0, 18.0)                # the direction bones' rest position (his chest; only their moves matter)


def breath(t):
    """0 (out) .. 1 (full) over the 10 s loop: a slow deep breath in (4.2 s), a moment held full, the breath out
    (EXHALE: 2.9 s, quicker at first, then settling: the snore), a rest before the next; C1 everywhere, also across
    the loop."""
    t %= LOOP
    if t < 4.2:
        return 0.5 - 0.5 * math.cos(math.pi * t / 4.2)
    if t < EXHALE[0]:
        return 1.0
    if t < EXHALE[0] + EXHALE[1]:
        v = ((t - EXHALE[0]) / EXHALE[1]) ** 0.8
        return 1.0 - v * v * (3 - 2 * v)
    return 0.0


def head_lift(t):
    """Degrees the head is raised about the back of the skull: with the breath in, a little snort (a quick lift and
    drop) as the snore starts, settling back on the gold."""
    return 1.7 * breath(t) + 0.7 * g(((t % LOOP) - EXHALE[0] - 0.18), 0.13)


def _head_motion(t):
    """(pitch, roll, yaw) about the world axes for head_lift(t) about the head's own side axis (small angles)."""
    a = head_frame().to_3x3().normalized().col[1].normalized()
    th = -head_lift(t)                       # + about the side axis turns the snout down
    return (th * a.x, th * a.y, th * a.z)


_HM = head_frame()
_SN = _HM @ Vector((22.5, 0.0, 0.0))      # the snout: the snore's effect bones
BONES = [('eyeroot', None, (0.0, 0.0, 0.0)), ('eyepivot', 'eyeroot', (0.0, 8.0, 26.0)),
         ('brxp', 'eyeroot', _C), ('brxn', 'eyeroot', _C), ('bryp', 'eyeroot', _C), ('bryn', 'eyeroot', _C),
         ('brz', 'eyeroot', _C), ('head', 'eyeroot', tuple(_HM.to_translation())),
         ('fxsmoke', 'head', tuple(_SN)), ('fxflame', 'head', tuple(_SN)), ('fxglow', 'head', tuple(_SN))]
MOTIONS = {'eyepivot': lambda t: (0.0, 0.0, 0.0), 'head': _head_motion}
EFFECT_BONES = [('fxglow', 'SMAUG_GLOW'), ('fxflame', 'SMAUG_FLAME'), ('fxsmoke', 'SMAUG_SMOKE')]


POSITIONS = {'brxp': lambda t: (BREATH_M * breath(t), 0.0, 0.0), 'brxn': lambda t: (-BREATH_M * breath(t), 0.0, 0.0),
             'bryp': lambda t: (0.0, BREATH_M * breath(t), 0.0), 'bryn': lambda t: (0.0, -BREATH_M * breath(t), 0.0),
             'brz': lambda t: (0.0, 0.0, BREATH_M * breath(t))}


def breath_amp(sn):
    """0 at the neck root, 1 over the ribcage (s 30..54), fading to 0 behind the hips (s 70)."""
    return smooth((sn - 19.0) / 11.0) * (1.0 - smooth((sn - 54.0) / 16.0))


FADE = {'body': (99.0, 1.0), 'limbs': (3.0, 7.0), 'wing': (3.0, 7.0)}  # limbs = wing: what touches moves alike     # (distance off the hide, fade length)


def breath_disp(q, fade):
    """The vertex's move at the full breath (in-game units)."""
    p, t, side, up, sn, phi, dist = body_local(q)
    a = breath_amp(sn)
    if a <= 0.0:
        return Vector((0.0, 0.0, 0.0))
    a *= 1.0 - smooth((dist - fade[0]) / fade[1])
    return (up * max(0.0, math.cos(phi)) + side * (0.8 * math.sin(phi))) * (a * BREATH)


def weights(res, suffix):
    out = []
    for v in res.verts:
        if suffix == 'head':          # on the head bone (a hair on brz: every mesh binds more than one bone)
            out.append([('head', 0.97), ('brz', 0.03)])
            continue
        q = Vector(v[0])
        d = breath_disp(q, FADE[suffix])
        ws = [(bn, c / BREATH_M) for bn, c in (('brxp', d.x), ('brxn', -d.x), ('bryp', d.y), ('bryn', -d.y),
                                               ('brz', d.z)) if c > 1e-4]
        tot = sum(w for _, w in ws)
        if tot > 1.0:
            ws = [(bn, w / tot) for bn, w in ws]
            tot = 1.0
        if suffix == 'body' and tot == 0.0:       # the neck follows the head over its last few units
            sn = nearest(q)[4]
            wh = 1.0 - smooth(sn / 9.0)
            if wh > 0.004:
                out.append([('head', wh), ('eyepivot', 1.0 - wh)] if wh < 0.996 else [('head', 1.0)])
                continue
        out.append([('eyepivot', 1.0 - tot)] + ws if tot < 1.0 else ws)
    return out


# --------------------------------------------------------------------------- the snore (v10): glow, flame, smoke
# Three model effects of animated cards (puffs.py, the machinery of Bag End's pipe puffs, proven in game) on bones at
# his snout (children of the head bone, so they follow its motion), all on the 10 s loop of the breathing, fired from
# the loop's start (lasting triggers, fScrollTime = LOOP) so they stay in step with the torso:
#   * as the breath out begins (EXHALE[0]) the fire inside him shows: a warm glow flares round his nostrils;
#   * short tongues of flame lick out of the nostrils, flickering, for under a second, and die back;
#   * smoke follows, out of the nostrils and the front of his mouth: puffs pushed out by the breath (the first the
#     furthest), then slowing, spreading, rising lazily and thinning away; a few faint wisps linger after the breath;
#   * nothing during the breath in.
# A card's WIDTH is its strength (additive: yaw = acos(width); 90 = edge-on = nothing), sizes are fixed (scale is never
# animated), cards rest parked inside his snout, edge-on, whenever they are not in use. Not too much: he is asleep.
def _snout_points():
    M = _HM
    out = {}
    for sgn, key in ((1, 'nl'), (-1, 'nr')):
        a = 0.45 if sgn > 0 else 2 * math.pi - 0.45
        y, z, d, c, s_ = head_point(a, 22.1)
        out[key] = M @ Vector((22.4, y * 1.05, z * 1.0))
    out['mouth'] = M @ Vector((23.3, 0.0, -0.7))
    out['in'] = M @ Vector((17.5, 0.0, 0.0))          # the parking place, inside the snout
    out['X'] = M.to_3x3().normalized().col[0].normalized()
    return out


def _rel(q, k):
    return ((q.x - _SN.x) * k, (q.y - _SN.y) * k, (q.z - _SN.z) * k)


def _yaw(w):
    return math.degrees(math.acos(max(0.0, min(1.0, w))))


def _flick(t, seed):
    """0.25..1: a flame's restless flicker (a few incommensurate quick waves)."""
    r = random.Random(seed)
    p = [r.uniform(0, 6.3) for _ in range(4)]
    v = 0.62 + 0.22 * math.sin(2 * math.pi * 7.3 * t + p[0]) + 0.13 * math.sin(2 * math.pi * 11.9 * t + p[1]) + \
        0.09 * math.sin(2 * math.pi * 17.7 * t + p[2]) + 0.06 * math.sin(2 * math.pi * 26.3 * t + p[3])
    return max(0.25, min(1.0, v))


def _env(t, t0, rise, hold, fall):
    """0 -> 1 -> 0: up over `rise` s from t0, held, down over `fall` s."""
    u = t - t0
    if u <= 0 or u >= rise + hold + fall:
        return 0.0
    if u < rise:
        return smooth(u / rise)
    if u < rise + hold:
        return 1.0
    return 1.0 - smooth((u - rise - hold) / fall)


SNORE_SMOKE = [('nl', 8), ('nr', 8), ('mouth', 5)]
SNORE_PARK = 0.25


def smoke_cards(k):
    P = _snout_points()
    X = P['X']
    rng = random.Random(1941)
    cards = []
    t0 = EXHALE[0]
    plan = []
    for src, n in SNORE_SMOKE:
        for c in range(n):
            f = c / (n - 1)
            tb = t0 + 0.32 + 1.55 * f ** 1.2 + rng.uniform(-0.06, 0.06)     # puffs all through the breath out
            L = rng.uniform(2.1, 2.6)
            hs = (1.25 + 1.85 * f) * (0.8 if src == 'mouth' else 1.0)           # the later puffs are bigger clouds
            push = (4.6 - 2.4 * f) * rng.uniform(0.85, 1.15)                  # the first are blown furthest
            plan.append((src, tb, L, hs, push, Vector((rng.uniform(-1, 1), rng.uniform(-1, 1),
                                                       rng.uniform(-0.2, 0.9))).normalized(), 0.95))
    # a few faint wisps linger, rising straight from the nostrils after the breath
    for src, tb in (('nl', t0 + 2.4), ('nr', t0 + 2.7), ('nl', t0 + 3.0), ('nr', t0 + 3.2)):
        plan.append((src, tb, 1.4, 0.6, 0.3, Vector((rng.uniform(-0.3, 0.3), 0.0, 1.0)).normalized(), 0.45))
    for src, tb, L, hs, push, dirn, wmax in plan:
        assert tb + L + SNORE_PARK < LOOP - 0.05, (tb, L)
        base = P[src]

        def path(u, base=base, push=push, dirn=dirn):
            fwd = push * (1.0 - math.exp(-u / 0.5))                  # pushed out by the breath, slowing
            rise = 0.5 * u + 0.45 * u * u                            # warm: rising, faster as it goes
            spread = 0.3 + 1.0 * math.sqrt(u)
            q = base + X * fwd + dirn * spread + Vector((0.55 * u, -0.25, rise))      # a breath of air to the east
            return q

        def fn(t, tb=tb, L=L, path=path):
            u = t - tb
            if u < -SNORE_PARK or u > L + SNORE_PARK:
                return _rel(P['in'], k)
            return _rel(path(min(max(u, 0.0), L)), k)

        def yaw_fn(t, tb=tb, L=L, wmax=wmax):
            u = t - tb
            if u <= 0.0 or u >= L:
                return 90.0
            # round puffs most of their life (a narrowed card is a stripe), thinning away quickly at the end
            w = min(1.0, u / 0.35) ** 0.7 * (1.0 - (u / L) ** 3) ** 0.8 * (1.0 - 0.25 * u / L)
            return _yaw(w * wmax)
        cards.append((hs * k, fn, yaw_fn))
    return cards


def flame_cards(k):
    """Short tongues of flame licking out of the nostrils as the breath out begins, flickering, dying back within a
    second. Each card is a tongue painted from its base (left) to its tip (right, curling up); its width is its
    length, so its centre moves to keep the base at the nostril."""
    P = _snout_points()
    cards = []
    t0 = EXHALE[0]
    for src, sd in (('nl', 11), ('nr', 23)):
        base0 = P[src]
        for j, (hs, dz, lag) in enumerate(((2.3, 0.0, 0.0), (1.8, 0.35, 0.07), (1.35, -0.3, 0.13))):
            seed = sd + 7 * j

            def width(t, lag=lag, seed=seed):
                e = _env(t, t0 + 0.05 + lag, 0.18, 0.3, 0.45)
                return e * _flick(t, seed)

            def fn(t, hs=hs, dz=dz, width=width, base0=base0, j=j):
                w = width(t)
                if _env(t, t0 - 0.15, 0.01, 1.3, 0.01) == 0.0:
                    return _rel(P['in'], k)
                return _rel(base0 + Vector((hs * w, -0.35 - 0.05 * j, dz + 0.15 * w)), k)

            def yaw_fn(t, width=width):
                return _yaw(width(t))
            cards.append((hs * k, fn, yaw_fn))
    return cards


def glow_cards(k):
    """The fire inside him lighting his nostrils as the breath out begins: two soft warm layers in front of the
    snout, flaring and fading with a flicker."""
    P = _snout_points()
    mid = (P['nl'] + P['nr']) / 2 + Vector((0.0, -0.9, 0.2))
    t0 = EXHALE[0]
    cards = []
    for hs, seed, fall in ((3.6, 5, 1.6), (1.9, 9, 1.0)):
        def width(t, seed=seed, fall=fall):
            return _env(t, t0 - 0.05, 0.3, 0.35, fall) * (0.75 + 0.25 * _flick(t, seed))

        def fn(t, width=width):
            return _rel(mid if width(t) > 0.0 or _env(t, t0 - 0.3, 0.01, 2.6, 0.01) > 0 else P['in'], k)

        def yaw_fn(t, width=width):
            return _yaw(width(t) * 0.95)
        cards.append((hs * k, fn, yaw_fn))
    return cards


def flame_texture(path, px=256):
    """A tongue of flame lying on its side: the base at the left (white-yellow core), licking to the right and curling
    up to a ragged red tip; the shape in the alpha (additive)."""
    import numpy as np
    import dds
    rng = np.random.default_rng(13)
    yy, xx = np.mgrid[0:px, 0:px].astype(np.float32)
    x, y = (xx + 0.5) / px, (yy + 0.5) / px                     # y down
    s = np.clip((x - 0.06) / 0.88, 0.0, 1.0)
    noise = np.zeros((px, px), np.float32)
    for oc, amp in ((6, 0.5), (12, 0.3), (24, 0.2)):
        gn = rng.random((oc + 1, oc + 1)).astype(np.float32)
        gi = np.kron(gn, np.ones((px // oc + 1, px // oc + 1), np.float32))[:px, :px]
        kk = max(1, px // oc // 2)
        ker = np.ones(kk) / kk
        gi = np.apply_along_axis(lambda m: np.convolve(m, ker, mode='same'), 0, gi)
        gi = np.apply_along_axis(lambda m: np.convolve(m, ker, mode='same'), 1, gi)
        noise += amp * gi
    noise = (noise - noise.min()) / (np.ptp(noise) + 1e-6) - 0.5
    yc = 0.6 - 0.26 * s ** 1.8 + 0.07 * noise * s                   # the centre line, curling up
    th = 0.17 * (1.0 - s) ** 0.65 * np.clip(s / 0.07, 0.0, 1.0) ** 0.5 + 0.015
    d = np.abs(y - yc) / th
    inside = np.clip(1.0 - d, 0.0, 1.0) ** 1.1 * (x > 0.04) * (1.0 - s) ** 0.35
    inside *= np.clip(1.0 + 0.6 * noise, 0.3, 1.3)
    hot = np.clip(1.0 - d * 1.6, 0.0, 1.0) * np.clip(1.0 - s * 1.7, 0.0, 1.0)
    c_core, c_mid, c_tip = np.array((255, 236, 176)), np.array((255, 150, 46)), np.array((205, 62, 18))
    col = c_mid[None, None] * (1 - s[..., None]) + c_tip[None, None] * s[..., None]
    col = col * (1 - hot[..., None]) + c_core[None, None] * hot[..., None]
    a = np.clip(inside * 0.9, 0.0, 1.0)
    a *= np.clip(np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) / 0.04, 0, 1)    # nothing at the card's edge
    img = np.zeros((px, px, 4), np.float32)
    img[..., :3] = col
    img[..., 3] = 255 * a
    dds.write_dxt3(path, np.clip(img, 0, 255).astype(np.uint8))


def model_effects(out_dir, k):
    """The snore's three model effects (build_models.build_skins)."""
    import puffs
    files = puffs.write(out_dir, 'MEC_SmaugGlow', glow_cards(k), LOOP,
                        tex_fn=lambda p: puffs.glow_texture(p, color=(255, 120, 40), core=(255, 196, 120),
                                                            strength=0.5), yaw_spans=1200)
    files += puffs.write(out_dir, 'MEC_SmaugFlame', flame_cards(k), LOOP, tex_fn=flame_texture, yaw_spans=1200)
    files += puffs.write(out_dir, 'MEC_SmaugSmoke', smoke_cards(k), LOOP,
                         tex_args=dict(color=(178, 172, 164), strength=0.5), yaw_spans=1200)
    return files


DRAGON_PARTS = [                     # v2's skinned meshes (kept for the record; the hoard is static since v3)
    ('pile', build_pile, 2048), ('treasure', build_treasure, 2048), ('body', build_body, 2048),
    ('head', build_head, 2048), ('limbs', build_limbs, 2048)]

EYE_AO = 32
if ANIMATED:
    SKIN_PARTS = [('body', build_body, 2048), ('head', build_head, 2048), ('limbs', build_limbs, 2048),
                  ('wing', build_wing, 2048)]
else:
    STATIC_PARTS = [('gold', build, 2048), ('body', build_body, 2048), ('head', build_head, 2048),
                    ('limbs', build_limbs, 2048), ('wing', build_wing, 2048)]
# 2026-11-26: the belly crust (build_crust) is out: in game its gems and coin bits read as 'jelly beans' (the user).

PREVIEW = [((-4, -58, 38), (-4, -18, 18), 44),            # the head on the gold
           ((-14, -37, 15), (-9.4, -27.9, 7.2), 34),      # the closed eye, close
           ((10, -60, 50), (2, 2, 22), 38),               # his back, the folded right wing behind
           ((70, -45, 50), (8, 0, 20), 36),               # the wing and the hind leg from the south-east
           ((-70, -40, 55), (-6, 0, 18), 36),             # from the south-west
           ((2, -62, 46), (2, -12, 10), 40),              # the left wing spread on the gold
           ((0, -118, 100), (0, -6, 8), 36)]              # all of him, from the game's angle
PREVIEW_EYE = [((0, -220, 190), (0, 0, 10), 38)]
