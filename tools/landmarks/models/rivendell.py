"""Rivendell (Imladris), the Last Homely House: the High Elves' capital (an IMPROVEMENT, docs/LANDMARKS.md). 2026-12-02.

The user: "the big rock with focus on the waterfalls, bridges and the lights of the buildings ... one of our most
beautiful warm places, created by elves ... the most beautiful, impressive and detailed Rivendell"; references
screenshots/rivendell1.jpg (the films' establishing shot: elven houses with green roofs, lit windows and an arcade of
lattice arches on a great rock, two falls pouring from under the arcade, pines, haze) and rivendell2.jpg (a painting:
pale golden halls, a slender leaf-spired tower, a lattice pavilion, the arched bridge-colonnade over cascades, a stone
footbridge over the gorge, autumn gold and rust among dark pines, many falls down the valley walls).

Research (2026-12-02):
  * Imladris, "Deep Dale of the Cleft": a hidden valley at the edge of the narrow gorge of the Bruinen, in the
    foothills of the Misty Mountains; Tolkien modelled it on the Lauterbrunnen valley he walked in 1911 (sheer walls
    with ribbon waterfalls).
  * The Hobbit, "A Short Rest": the steep zig-zag path down into the valley, "the sound of rushing water in a rocky
    bed", the scent of pine trees, oak and beech below, a light on the valley side, "a narrow bridge of stone without
    a parapet" over the river, elves singing in the trees; Elrond's house "perfect, whether you liked food, or sleep,
    or work, or story-telling, or singing".
  * The Fellowship of the Ring: the Last Homely House; the porch on the east side; Bilbo's room looking south across
    the ravine of the Bruinen; the terraces above "the loud-flowing Bruinen" with stone seats; the Hall of Fire;
    Frodo wakes there in late October: autumn ("the dew upon the yellow leaves").
  * The films (Alan Lee, John Howe): Art Nouveau elven architecture of curves and tracery, pale stone and wood, roofs
    with flared eaves and carved bargeboards, arcades of lattice arches, buildings on ledges among waterfalls, autumn.

The landmark (in-game units, Scale 0.25 written x4; origin = the tile centre, ground z 0, -Y = south = the camera;
it fits its own hex): THE GREAT ROCK fills the tile, its flat top (z 40) carrying the house; behind it the sheer
valley wall (to ~90) streaked with ribbon falls and crowned with pines; the Bruinen runs across the front of the tile
at its foot, crossed by the narrow stone bridge, the zig-zag path climbing the west face. The stream comes over the
valley wall in a great fall, crosses the top of the rock in a channel under the ARCADE BRIDGE of lattice arches and
pours over the front lip in two falls; a third falls from under the east house. The Last Homely House (two storeys,
gallery over the cliff), the Hall of Fire, the west house with its glass roof on a lower ledge, the east house, the
Council's lattice pavilion, the belvedere, and the slender tower with its leaf spire. Every window warm with light;
lanterns along the arcade and the terraces. Falls, river and spray are shader-scrolled water (the stock fire
material, our water textures); mist lies in the gorge.
"""
import math
import os
import random
import zlib

import numpy as np
from mathutils import Matrix, Vector

import blib
import sdf
import sprites
from blib import material, hexcol as h, T
from minas_morgul import loft, oriented, to_hires, hex_d

BAKE = True
BAKE_PX = 2048
EYE_PX = 512
EYE_AO = 16
PART_AO = 24
HEX = 33.6

# --------------------------------------------------------------------------- the plan
PLAT = 40.0                     # the top of the great rock
LEDGE = 31.0                    # the west house's ledge
CAMV = np.array((0.0, -0.62, 0.78)) / np.linalg.norm((0.0, -0.62, 0.78))     # towards the game's camera

# the top of the rock (counter-clockwise from the south-west); the front lip has a bay where the stream pours over
PLATEAU = [(-22.0, -9.5), (-19.5, -12.6), (-15.0, -14.6), (-10.0, -14.9), (-6.5, -15.6), (-2.0, -14.3),
           (1.2, -12.9), (5.0, -12.4), (8.8, -12.9), (11.0, -14.2), (14.0, -15.0), (17.5, -14.4), (20.5, -12.0),
           (21.5, -6.0), (21.0, 0.0), (23.5, 4.0), (25.0, 10.0), (24.0, 24.0), (-24.0, 24.0), (-25.0, 10.0),
           (-23.0, 4.0), (-21.5, -2.0)]
LEDGE_POLY = [(-31.5, -8.0), (-27.0, -11.2), (-20.5, -11.0), (-19.5, -3.0), (-21.5, 5.0), (-31.5, 5.5)]
EAST_LEDGE = [(19.5, -12.5), (25.5, -12.5), (31.0, -6.5), (31.0, 6.0), (24.0, 7.5), (20.0, 2.0)]
EAST_Z = 24.0
UPPER = [(-17.0, 15.0), (-5.5, 15.0), (-4.5, 18.5), (-6.0, 23.0), (-17.5, 23.0), (-18.5, 19.0)]
UPPER_Z = 51.0


def poly_sdf(x, y, P):
    """Signed distance to a polygon (negative inside), numpy arrays."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    P = np.asarray(P, float)
    n = len(P)
    d = (x - P[0, 0]) ** 2 + (y - P[0, 1]) ** 2
    s = np.ones_like(x)
    for i in range(n):
        j = i - 1
        ex, ey = P[j, 0] - P[i, 0], P[j, 1] - P[i, 1]
        wx, wy = x - P[i, 0], y - P[i, 1]
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        bx, by = wx - ex * t, wy - ey * t
        d = np.minimum(d, bx * bx + by * by)
        c1 = y >= P[i, 1]
        c2 = y < P[j, 1]
        c3 = ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s * np.sqrt(d)


def chan_x(y):
    """The stream's course across the top of the rock (from the great fall's pool to the lip)."""
    return 5.0 + 0.7 * np.sin(np.asarray(y, float) * 0.28 + 0.6)


def river_y(x):
    """The Bruinen's line along the foot of the rock."""
    x = np.asarray(x, float)
    return -22.8 + 0.9 * np.sin(x * 0.13 + 0.4) - 0.6 * np.exp(-((x - 5.0) / 6.0) ** 2)


def cliff_face_y(x):
    """Where the valley wall rises (its foot line), north of the rock's top."""
    x = np.asarray(x, float)
    return 14.5 + 0.0105 * x * x + 1.2 * np.sin(x * 0.31)


def cliff_top(x):
    x = np.asarray(x, float)
    hh = 72.0 - 0.016 * x * x + 2.5 * np.sin(x * 0.45 + 1.0)
    for (cx, w, dz) in ((5.0, 3.6, 5.0), (-22.5, 2.6, 3.0), (19.5, 2.6, 3.5)):      # the clefts the falls come down
        hh = hh - dz * np.exp(-((x - cx) / w) ** 2)
    return hh


def edge_fade(x, y, margin=0.9, run=2.8):
    hd = np.maximum(np.abs(x), 0.5 * np.abs(x) + 0.8660254 * np.abs(y))
    return np.clip((HEX - margin - hd) / run, 0, 1)


def rock_h(x, y):
    """The great rock: the flat top, its sheer sides (a rounded brow, then near-vertical), the west ledge, the low
    south bank beyond the river. Below the ground elsewhere (-2: the game's own ground shows)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    d = poly_sdf(x, y, PLATEAU)
    u = np.clip(d / 4.6, 0, 1)
    hh = np.where(d <= 0, PLAT, PLAT * (1 - u ** 2.0)) - 2.0 * (d > 4.6)
    # the forested talus round the foot: high on the flanks, low in front (the river), none under the falls
    front = np.clip((-y - 8.0) / 6.0, 0, 1)
    base = (17.0 - 10.0 * front) * (1.0 - 0.75 * np.exp(-((x - 5.0) / 6.5) ** 2) * front)
    hb = base * np.clip(1.0 - d / 11.0, 0, 1) ** 1.5
    hh = np.maximum(hh, np.where(d > 0, hb, -2.0))
    for P_, Z_, run in ((LEDGE_POLY, LEDGE, 3.6), (EAST_LEDGE, EAST_Z, 3.2)):
        dl = poly_sdf(x, y, P_)
        ul = np.clip(dl / run, 0, 1)
        hh = np.maximum(hh, np.where(dl <= 0, Z_, Z_ * (1 - ul ** 2.0)))
    # the stream's channel across the top and the pool under the great fall
    inside = d < -0.2
    ch = 2.2 * np.exp(-((x - chx_safe(y)) / 2.7) ** 4) * (y < 16.0)
    pool = 2.6 * np.exp(-(((x - 5.0) / 3.6) ** 2 + ((y - 15.5) / 3.0) ** 2))
    hh = np.where(inside, hh - np.maximum(ch, pool), hh)
    # little pools under the side falls of the valley wall
    for (px_, py_) in ((-22.5, 18.4), (19.5, 18.6)):
        hh = np.where(inside, hh - 1.6 * np.exp(-(((x - px_) / 2.2) ** 2 + ((y - py_) / 2.0) ** 2)), hh)
    # the low wooded bank south of the river
    bank = 3.2 * np.clip((-26.8 - y) / 3.5, 0, 1) ** 0.8
    hh = np.maximum(hh, np.where(bank > 0, bank, -2.0))
    f = edge_fade(x, y)
    return hh * f + (f - 1.0) * 2.5


def chx_safe(y):
    return chan_x(y)


def cliff_h(x, y):
    """The valley wall behind the rock: a sheer face from its foot line, the top rounded off, clefts for the falls.
    Its foot is buried in the rock's top (it rises from z 0 inside the rock)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    t = np.clip((y - cliff_face_y(x)) / 7.5, 0, 1)
    hh = cliff_top(x) * (1 - (1 - t) ** 2.6)
    # the wall falls away towards the hex's northern edges in forested shoulders (not a sheer cut at the edge)
    hd = np.maximum(np.abs(x), 0.5 * np.abs(x) + 0.8660254 * np.abs(y))
    hh = hh * (0.45 + 0.55 * np.clip((HEX - 1.0 - hd) / 13.0, 0, 1) ** 0.8)
    hh = np.where(y < cliff_face_y(x) - 0.01, -2.0, hh)
    # the upper terrace cut into the wall (a hall of the house higher up the slope, rivendell2)
    du = poly_sdf(x, y, UPPER)
    uu = np.clip(du / 4.0, 0, 1)
    hh = np.where(du <= 0, UPPER_Z, np.maximum(hh, np.where(du > 4.0, -2.0, UPPER_Z * (1 - uu ** 2.0))))
    f = edge_fade(x, y, run=5.0)
    return hh * f + (f - 1.0) * 2.5


def rock_noise(amp, f, seed, zs=1.0, flute=0.0):
    def fn(X, Y, Z):
        x, y, z = X * f, Y * f, Z * f * zs
        v = amp * (0.6 * sdf.fbm3(x * 0.16, y * 0.16, z * 0.16, 3, seed)
                   - 0.6 * (sdf.ridged3(x * 0.12, y * 0.12, z * 0.035, 3, seed + 7) - 0.5)
                   + 0.25 * sdf.fbm3(x * 0.7, y * 0.7, z * 0.7, 2, seed + 3))
        if flute:          # sharp vertical fluting (columns of rock), broken by ledges
            v = v - flute * (sdf.ridged3(X * 0.3, Y * 0.3, Z * 0.025, 2, seed + 11) - 0.5) \
                + flute * 0.5 * np.clip(sdf.fbm3(X * 0.05, Y * 0.05, Z * 0.35, 2, seed + 13) - 0.55, 0, 1)
        return v
    return fn


def surface_y(hfn, x, z, y0, y1, n=400):
    """The first y (from y0 towards y1) where the heightfield rises to z at column x (the face a fall runs down)."""
    ys = np.linspace(y0, y1, n)
    hh = hfn(np.full(n, x), ys)
    k = np.nonzero(hh >= z)[0]
    return float(ys[k[0]]) if len(k) else float(y1)


# --------------------------------------------------------------------------- the falls (shared by rock and effects)
def _fall_path(hfn, x, z_top, z_bot, y_lip, y_search, push=1.1, n=28):
    """A fall from its lip down a face: free fall (the water leaves the lip at a little speed), never closer than
    `push` in front of the face. Points from the TOP down: [(x, y, z)]."""
    out = []
    for i in range(n + 1):
        s = i / n
        z = z_top - (z_top - z_bot) * s
        yf = y_lip - 0.55 * math.sqrt(max(0.0, z_top - z))
        ys = surface_y(hfn, x, z, y_search[0], y_search[1]) - push
        out.append((x + 0.15 * math.sin(3.0 * s), min(yf, ys), z))
    return out


_FALLS = {}


def falls():
    """[(key, path top->bottom, width at the top, width at the foot)]: the two falls from the bay of the lip under
    the arcade, the east fall from under the east house, the great fall down the valley wall into the rock's pool, and
    two ribbon falls down the wall to the west and east."""
    if _FALLS:
        return _FALLS['all']
    yl = surface_y(rock_h, 2.6, PLAT - 2.0, -30.0, 10.0)
    yl2 = surface_y(rock_h, 7.4, PLAT - 2.0, -30.0, 10.0)
    yle = surface_y(rock_h, 19.5, PLAT - 0.5, -30.0, 10.0)
    out = [('mainA', _fall_path(rock_h, 2.6, PLAT - 1.6, 0.6, yl - 0.3, (-30.0, 10.0)), 3.6, 4.6),
           ('mainB', _fall_path(rock_h, 7.4, PLAT - 1.6, 0.6, yl2 - 0.3, (-30.0, 10.0)), 3.0, 4.0),
           ('east', _fall_path(rock_h, 19.5, PLAT - 0.6, 0.6, yle - 0.3, (-30.0, 10.0)), 2.0, 3.0)]
    for key, x, w0, w1 in (('great', 5.0, 3.4, 4.4), ('west', -22.5, 1.7, 2.3), ('eastw', 19.5, 1.8, 2.4)):
        ys_ = np.linspace(0.0, 39.0, 400)
        top = float(np.max(cliff_h(np.full(400, x), ys_))) - 1.6       # the wall's real crest at this column
        yc = surface_y(cliff_h, x, top - 0.5, 0.0, 40.0)
        out.append((key, _fall_path(cliff_h, x, top, PLAT - 1.8, yc - 0.6, (0.0, 40.0), push=1.0), w0, w1))
    _FALLS['all'] = out
    return out


def carve_falls(f, keys):
    """Cut a groove behind each fall so the rock never pokes through the water (after the noise)."""
    for key, path, w0, w1 in falls():
        if key not in keys:
            continue
        for i in range(len(path) - 1):
            p, q = np.array(path[i]), np.array(path[i + 1])
            s = i / (len(path) - 1)
            w = w0 + (w1 - w0) * s
            c = (p + q) / 2 + np.array((0.0, 1.9, 0.0))
            L = float(np.linalg.norm(q - p))
            f.sub(sdf.rbox(tuple(c), (w / 2 + 0.5, 1.3, L / 2 + 0.6), None, rad=0.6), k=0.8)


# --------------------------------------------------------------------------- materials
def palette():
    # the rock: grey granite warmed by lichen, moss and creepers on every ledge (autumn flecks of rust and gold)
    material('rock', h('77705f'), h('5f5a4f'), spec=0.12, refl=8)
    blib.PALETTE['rock'].update(scale=0.22, cavity=0.95, vcracks=(2.4, 0.22), moss=(h('46552a'), 260.0),
                                tints=[(-30.0, -20.0, 18.0, h('6a6f52'), 0.35), (28.0, -18.0, 16.0, h('6d6a50'), 0.3),
                                       (0.0, 30.0, 26.0, h('5f6650'), 0.35)],
                                speckle=[(0.9, 0.22, h('3a4a24')), (1.6, 0.18, h('2f3d1f')), (1.3, 0.12, h('8a5a24')),
                                         (1.1, 0.1, h('a17d2c'))])
    material('lawn', h('6b6e33'), h('5a5d2b'), spec=0.1, refl=5)          # autumn grass: olive going gold
    blib.PALETTE['lawn'].update(scale=0.5, cavity=0.4, speckle=[(2.4, 0.18, h('a9802e')), (1.7, 0.14, h('8e4a1e')),
                                                                 (3.1, 0.1, h('c9a447'))])
    material('pave', h('b8ab8e'), h('a89b80'), spec=0.18, refl=10)
    blib.PALETTE['pave'].update(scale=1.2, cracks=2.2, cavity=0.6, moss=(h('77773e'), 260.0))
    material('water', h('25393c'), h('1d3033'), spec=0.85, refl=150, ao=False)
    material('bed', h('4c4a3f'), h('3e3c33'), spec=0.3, refl=30)
    material('stone', h('a39a86'), h('8f8673'), spec=0.15, refl=10)        # dressed stone: piers, walls, bridges
    blib.PALETTE['stone'].update(scale=0.9, cracks=2.0, cavity=0.75, moss=(h('5a6430'), 260.0), strata=3.0,
                                 strata_amp=0.1)
    material('wall', h('e2d6ba'), h('d6c9ab'), spec=0.22, refl=12)          # pale warm stone of the halls
    blib.PALETTE['wall'].update(scale=1.4, cavity=0.55, cracks=3.0)
    material('trim', h('8c6a45'), h('7b5c3b'), spec=0.3, refl=20)          # carved wood: bands, bargeboards, frames
    blib.PALETTE['trim'].update(scale=2.0, vcracks=(0.6, 0.2), cavity=0.5)
    material('ivory', h('efe6cf'), h('e3d9bf'), spec=0.3, refl=20)          # the slender columns, ribs, tracery
    blib.PALETTE['ivory'].update(scale=2.0, cavity=0.4)
    material('roof', h('5f6c4b'), h('52603f'), spec=0.3, refl=22)          # weathered green shingles (rivendell1)
    blib.PALETTE['roof'].update(scale=1.6, cavity=0.75, strata=7.0, strata_amp=0.22, moss=(h('6c6a32'), 260.0))
    material('bronze', h('a07c42'), h('8a6a38'), spec=0.85, refl=150)       # finials, the spire's leaf, lamp caps
    material('glass', h('a8bfc7'), h('94acb5'), spec=0.95, refl=200)
    material('lit', h('ffcf7d'), h('ffbf63'), spec=0.0, refl=0, ao=False)    # window light
    material('lamp', h('fff0c0'), spec=0.0, refl=0, ao=False)
    material('dark', h('1d1a17'), spec=0.0, refl=0)


def mats_for(name):
    return lambda cen: [name] * len(cen)


# --------------------------------------------------------------------------- the great rock (static main part)
def _hf_field(hfn, lo, hi, step):
    f = sdf.Field(lo, hi, step, far=3.0)
    X, Y, Z = f.coords()
    xs = f.lo[0] + f.step * np.arange(f.n[0])
    ys = f.lo[1] + f.step * np.arange(f.n[1])
    XX, YY = np.meshgrid(xs, ys, indexing='ij')
    H = hfn(XX, YY)
    gx = np.gradient(H, f.step, axis=0)
    gy = np.gradient(H, f.step, axis=1)
    g = np.sqrt(1.0 + gx * gx + gy * gy)
    f.F = ((Z - H[:, :, None]) / g[:, :, None]).astype(np.float32)        # ~ distance, also on the sheer faces
    f.F = np.clip(f.F, -3.0, 3.0)
    # the highest ground within ~3.5 units of each column: rock noise fades out towards it, so the brows and tops
    # stay clean (v1's fluting threw up a crown of spikes round every rim)
    r = int(round(3.5 / step))
    Hm = H.copy()
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                Hm = np.maximum(Hm, np.roll(np.roll(H, dx, 0), dy, 1))
    f.Hmax = Hm
    f.steep = 1.0 - 1.0 / g
    return f


def faces_only(f, fn, fade=3.0):
    """Displacement fn applied on the faces only: none within `fade` below the local top (brows, tops, ledges)."""
    def w(X, Y, Z):
        i = np.clip(np.rint((X - f.lo[0]) / f.step).astype(int), 0, f.n[0] - 1)
        j = np.clip(np.rint((Y - f.lo[1]) / f.step).astype(int), 0, f.n[1] - 1)
        top = f.Hmax[i, j]
        return fn(X, Y, Z) * np.clip((top - Z) / fade, 0, 1) * np.clip(f.steep[i, j] * 1.6, 0.25, 1.0)
    return w


def rock_mats(cen):
    out = []
    d = poly_sdf(cen[:, 0], cen[:, 1], PLATEAU)
    dl = poly_sdf(cen[:, 0], cen[:, 1], LEDGE_POLY)
    de = poly_sdf(cen[:, 0], cen[:, 1], EAST_LEDGE)
    for (x, y, z), di, dli, dei in zip(cen, d, dl, de):
        if (di < -0.8 and z > PLAT - 0.9) or (dli < -0.6 and LEDGE - 0.6 < z < LEDGE + 0.9) or \
                (dei < -0.6 and EAST_Z - 0.6 < z < EAST_Z + 0.9):
            out.append('lawn')
        elif di < -0.3 and z > PLAT - 3.2 and abs(x - float(chan_x(y))) < 3.2:
            out.append('bed')
        else:
            out.append('rock')
    return out


def build(b, eye=False):
    """The static main part: the great rock (its top, the sheer sides, the west ledge), the south bank, the river
    and the stream's water surfaces, the narrow stone bridge and the zig-zag path."""
    palette()
    f = _hf_field(rock_h, (-34.5, -39.5, -1.0), (34.5, 26.0, 44.0), 0.42)
    rng = random.Random(7)
    for i in range(46):                                     # broken buttresses and fallen blocks on the faces
        x, y = rng.uniform(-30, 30), rng.uniform(-24, 10)
        d = float(poly_sdf(x, y, PLATEAU))
        if not (2.0 < d < 4.5) or hex_d(x, y) > HEX - 3.0 or (0.0 < x < 10.0 and y < -8.0):
            continue
        z = min(float(rock_h(x, y)), PLAT - 9.0)
        if z < 4.0:
            continue
        s = rng.uniform(1.6, 3.0)
        f.add(sdf.rbox((x, y, z - s * 0.8), (s, s * rng.uniform(0.6, 1.0), s * rng.uniform(1.4, 3.0)),
                       np.array(T(rz=rng.uniform(0, 180), rx=rng.uniform(-8, 8)).to_3x3()), rad=0.35), k=1.0)
    f.displace(faces_only(f, rock_noise(1.5, 1.0, 21, flute=1.1)), band=3.0)
    f.displace(faces_only(f, lambda X, Y, Z: 2.2 * (sdf.fbm3(X * 0.06, Y * 0.06, Z * 0.05, 2, 41) - 0.5)), band=3.0)
    f.displace(lambda X, Y, Z: 0.35 * (sdf.fbm3(X * 0.25, Y * 0.25, Z * 0.25, 2, 45) - 0.5), band=3.0)
    carve_falls(f, ('mainA', 'mainB', 'east'))

    def keep(X, Y, Z):
        return np.maximum(np.maximum(np.abs(X), 0.5 * np.abs(X) + 0.8660254 * np.abs(Y)) - (HEX - 0.4), -0.4 - Z)
    f.intersect((keep, None))
    f.F[:, :, :2] = np.maximum(f.F[:, :, :2], 0.5)
    _finish(b, f, 40000, rock_mats)
    f0 = len(b.faces)
    waters(b)
    footbridge(b)
    zigzag(b)
    to_hires(b, f0)


def _finish(b, field, target_tris, mat_fn):
    v, t = field.mesh()
    v, t = sdf.drop_small(v, t, 300)
    v = sdf.smooth_mesh(v, t, 1, 0.5)
    hv, ht = sdf.decimate(v, t, min(len(t), 700000), 'hi')
    gv, gt = sdf.decimate(v, t, target_tris, 'game')
    sdf.add_to_builder(b, gv, gt, mat_fn, hires=(hv, ht))
    print('sculpt: %d -> %d triangles (bake source %d)' % (len(t), len(gt), len(ht)))


def build_cliff(b):
    """Extra static: the valley wall behind the rock (fluted, ledged, clefts for the falls); its foot is buried in
    the rock's top."""
    palette()
    f = _hf_field(cliff_h, (-34.5, 8.0, 30.0), (34.5, 39.5, 78.0), 0.42)
    f.displace(faces_only(f, rock_noise(1.3, 1.0, 33, flute=1.0), fade=4.0), band=3.0)
    f.displace(faces_only(f, lambda X, Y, Z: 2.6 * (sdf.fbm3(X * 0.05, Y * 0.05, Z * 0.05, 2, 43) - 0.5), 4.0),
               band=3.0)
    f.displace(lambda X, Y, Z: 0.5 * (sdf.fbm3(X * 0.2, Y * 0.2, Z * 0.2, 2, 47) - 0.5), band=3.0)
    carve_falls(f, ('great', 'west', 'eastw'))

    def keep(X, Y, Z):
        return np.maximum(np.maximum(np.abs(X), 0.5 * np.abs(X) + 0.8660254 * np.abs(Y)) - (HEX - 0.4), 31.0 - Z)
    f.intersect((keep, None))
    f.F[:, :, :2] = np.maximum(f.F[:, :, :2], 0.5)
    _finish(b, f, 44000, mats_for('rock'))


# --------------------------------------------------------------------------- water, bridge, path
def xlim(y, margin=0.6):
    return min(HEX, (HEX - 0.8660254 * abs(y)) / 0.5) - margin


def flat_ribbon(b, mat, pts, halfw, z, cap=True):
    """A flat strip along pts [(x, y)] of half-widths halfw[i] at height z (top face only)."""
    v, fcs = [], []
    for i, (x, y) in enumerate(pts):
        j0, j1 = max(i - 1, 0), min(i + 1, len(pts) - 1)
        tx, ty = pts[j1][0] - pts[j0][0], pts[j1][1] - pts[j0][1]
        L = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / L, tx / L
        v += [(x - nx * halfw[i], y - ny * halfw[i], z), (x + nx * halfw[i], y + ny * halfw[i], z)]
    for i in range(len(pts) - 1):
        a = 2 * i
        fcs.append(oriented(v, (a, a + 2, a + 3, a + 1), (0, 0, 1)))
    b.add(v, fcs, mat)


def river_pts(n=70):
    out = []
    for i in range(n + 1):
        x = -34.0 + 68.0 * i / n
        y = float(river_y(x))
        if abs(x) <= xlim(abs(y) + river_halfw(x) * 1.2, 0.4):
            out.append((x, y))
    return out


def river_halfw(x, ends=None):
    w = 3.1 + 1.6 * math.exp(-((x - 5.0) / 5.0) ** 2) + 0.8 * math.exp(-((x - 19.5) / 3.0) ** 2)
    if ends:                                   # narrowing into the neighbouring tiles at both ends
        x0, x1 = ends
        w *= min(1.0, (x - x0) / 4.0 + 0.35, (x1 - x) / 4.0 + 0.35)
    return w


POOLS = []


def waters(b):
    """Dark, glossy water surfaces under the shader-scrolled flow (effects): the Bruinen, the stream's channel across
    the top, the pools under the falls of the valley wall."""
    pts = river_pts()
    ends = (pts[0][0], pts[-1][0])
    flat_ribbon(b, 'water', pts, [river_halfw(x, ends) for x, _ in pts], 0.35)
    cpts = [(float(chan_x(y)), y) for y in np.linspace(17.5, -12.0, 40)]
    flat_ribbon(b, 'water', cpts, [1.9 + 0.8 * math.exp(-((y - 15.5) / 2.5) ** 2) for _, y in cpts], PLAT - 1.4)
    POOLS[:] = [(p[-1][0], p[-1][1] + 0.4) for key, p, _, _ in falls() if key in ('west', 'eastw')]
    for (px_, py_) in POOLS:
        ring = [(px_ + 1.7 * math.cos(2 * math.pi * k / 12), py_ + 1.5 * math.sin(2 * math.pi * k / 12))
                for k in range(12)]
        blib.prism(b, 'water', ring, PLAT - 1.4, 0.02)


def footbridge(b):
    """The Hobbit's "narrow bridge of stone without a parapet": one slender arch over the Bruinen, west of the falls,
    from the south bank to the foot of the zig-zag path."""
    x0 = BRIDGE_X
    ys, yn = BRIDGE_Y
    n = 14
    secs = []
    for i in range(n + 1):
        t = i / n
        y = ys + (yn - ys) * t
        zt = 2.2 + 3.4 * math.sin(math.pi * t) ** 0.8
        zb = zt - 0.55 - 1.6 * (1 - math.sin(math.pi * t) ** 0.6)
        secs.append([(x0 - 0.8, y, zb), (x0 + 0.8, y, zb), (x0 + 0.8, y, zt), (x0 - 0.8, y, zt)])
    loft(b, 'stone', secs)
    for yy, zz in ((ys - 0.6, 1.5), (yn + 0.6, 1.5)):                   # the abutments
        blib.box(b, 'stone', x0, yy, -0.5, 2.6, 2.0, zz + 0.9)


BRIDGE_X = -12.5
BRIDGE_Y = (-28.6, -18.6)
PATH_X = (-17.0, -8.5)


def zigzag(b):
    """The steep zig-zag path from the bridge up the west face of the rock to its top: ledges of dressed stone
    along the face, each flight turning back on the one below."""
    zs = np.linspace(1.4, PLAT - 0.4, 9)
    for i in range(len(zs) - 1):
        xa, xb = (PATH_X if i % 2 == 0 else PATH_X[::-1])
        z0, z1 = zs[i], zs[i + 1]
        n = 7
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            xm = xa + (xb - xa) * (t0 + t1) / 2
            zm = z0 + (z1 - z0) * (t0 + t1) / 2
            yf = surface_y(rock_h, xm, zm + 0.8, -30.0, 10.0)
            L = abs(xb - xa) / n + 0.15
            blib.box(b, 'stone', xm, yf - 0.35, zm - 0.55, L, 1.0, 0.55)
        # the landing at the turn
        yf = surface_y(rock_h, xb, z1 + 0.8, -30.0, 10.0)
        blib.box(b, 'stone', xb, yf - 0.45, z1 - 0.7, 1.6, 1.3, 0.7)


# --------------------------------------------------------------------------- elven architecture
WINDOWS = []        # lit windows facing the camera: (centre x, y, z, w, h) in world units (the glow quads)
LAMPS = []          # lanterns: (x, y, z, size)
_SPR = {}


def _sprite(name, make):
    if name not in _SPR:
        _SPR[name] = make()
    return _SPR[name]


def sprite_palette(*names):
    makers = {'rail': lambda: sprites.elf_railing(),
              'lattice': lambda: sprites.elf_lattice(),
              'ivy': lambda: sprites.hanging_moss(71, base=(0.46, 0.20, 0.09), tip=(0.74, 0.42, 0.14), twigs=6,
                                                  taper=0.3, n=200)}
    for n in names:
        material(n, h('e8dfc8'), ao=False, spec=0.25, refl=12)
        blib.PALETTE[n].update(sprite=_sprite(n, makers[n]))


def card(b, mat, c, facing, w, hgt, up=(0.0, 0.0, 1.0), clip=False):
    """A cut-out card (bake.py SPRITES) centred on c, facing `facing` (single-sided), w x hgt, its top towards up.
    clip: skip it (return False) when a corner would leave the hexagon."""
    f = Vector(facing).normalized()
    U = Vector(up)
    ey = (U - f * f.dot(U)).normalized()
    ex = ey.cross(f)
    ex, ey = ex * (w / 2), ey * (hgt / 2)
    C = Vector(c)
    v = [tuple(C - ex - ey), tuple(C + ex - ey), tuple(C + ex + ey), tuple(C - ex + ey)]
    if clip and any(hex_d(p[0], p[1]) > HEX - 0.1 for p in v):
        return False
    b.add(v, [(0, 1, 2, 3)], mat)
    if not hasattr(b, 'sprite_uv'):
        b.sprite_uv = {}
    b.sprite_uv[len(b.faces) - 1] = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    return True


def W(M, p):
    return tuple(M @ Vector(p))


def add_local(b, M, mat, v, faces_out, smooth=False):
    """Faces given with their outward directions in LOCAL coordinates, wound outwards, then placed by M."""
    f = [oriented(v, fc, out) for fc, out in faces_out]
    b.add(v, f, mat, M=M, smooth=smooth)


FACES = {'S': ((1, 0), (0, -1)), 'N': ((-1, 0), (0, 1)), 'E': ((0, 1), (1, 0)), 'W': ((0, -1), (-1, 0))}


def outline(w, hgt, kind='round', n=6):
    """A window's outline [(s, z)] from its sill: round-headed, pointed (lancet) or a circle (oculus)."""
    if kind == 'circle':
        return [(w / 2 * math.cos(2 * math.pi * k / 12), hgt / 2 + w / 2 * math.sin(2 * math.pi * k / 12))
                for k in range(12)]
    if kind == 'pointed':
        spring = hgt - w * 0.75
        pts = [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, spring)]
        for i in range(1, n):
            t = i / n
            pts.append((w / 2 * (1 - t ** 0.62), spring + (hgt - spring) * math.sin(t * math.pi / 2)))
        pts.append((0.0, hgt))
        for i in range(n - 1, 0, -1):
            t = i / n
            pts.append((-w / 2 * (1 - t ** 0.62), spring + (hgt - spring) * math.sin(t * math.pi / 2)))
        pts.append((-w / 2, spring))
        return pts
    spring = hgt - w / 2
    pts = [(-w / 2, 0.0), (w / 2, 0.0)]
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append((w / 2 * math.cos(a), spring + w / 2 * math.sin(a)))
    return pts


def window(b, M, face, ls, lz, wall, w, hgt, kind='round', lit=True, frame=True, glow=True):
    """A window on the local wall `face` ('S' faces -Y local) at `wall` (its plane's offset from the centre), ls
    along the wall, sill at lz: the glowing pane (lit) in a carved frame."""
    (tx, ty), (nx, ny) = FACES[face]
    pts = outline(w, hgt, kind)

    def P(s_, z_, off):
        return (tx * (ls + s_) + nx * (wall + off), ty * (ls + s_) + ny * (wall + off), lz + z_)
    if frame:
        cz = hgt / 2
        fp = [(s_ * (1 + 0.3 / max(w, 0.3)), cz + (z_ - cz) * (1 + 0.3 / max(hgt, 0.3))) for s_, z_ in pts]
        v = [P(s_, z_, 0.035) for s_, z_ in fp]
        add_local(b, M, 'trim', v, [(tuple(range(len(v))), (nx, ny, 0))])
    v = [P(s_, z_, 0.07) for s_, z_ in pts]
    add_local(b, M, 'lit' if lit else 'dark', v, [(tuple(range(len(v))), (nx, ny, 0))])
    if lit and w > 0.8 and kind != 'circle':                  # a mullion and a transom of carved wood
        for (a, c) in (((0.0, 0.0), (0.0, hgt - w * 0.3)),):
            q = [P(a[0] - 0.05, a[1], 0.09), P(a[0] + 0.05, a[1], 0.09), P(c[0] + 0.05, c[1], 0.09),
                 P(c[0] - 0.05, c[1], 0.09)]
            add_local(b, M, 'trim', q, [((0, 1, 2, 3), (nx, ny, 0))])
    if lit and glow:
        c = Vector(W(M, P(0.0, hgt * 0.5, 0.1)))
        n_w = (M.to_3x3() @ Vector((nx, ny, 0.0))).normalized()
        if n_w.y < -0.55:
            WINDOWS.append((c.x, c.y, c.z, w, hgt))


def bell(t, flare):
    """The roof's section: 0 at the eave .. 1 at the ridge; flat at the eave (the flared, bell-cast eaves)."""
    return t ** 1.45 * (1 + flare) - flare * (1 - t) ** 2 * 0.0


def roof(b, M, L, Wd, z0, rh, ov=0.8, ove=0.7, thick=0.32, mat='roof', n=6, gables=True, finials=True,
         oculus=True):
    """A steep gable roof with flared (bell-cast) eaves, ridge along local x: a slab of real thickness, the gable
    walls closing it, carved bargeboards that curl at the eaves, a ridge roll and bronze finials."""
    B = Wd / 2 + ov
    x0, x1 = -L / 2 - ove, L / 2 + ove
    prof = []                                       # (s, z) from the south eave over the ridge to the north eave
    for i in range(n + 1):
        t = i / n
        prof.append((-B * (1 - t), z0 - 0.25 + (rh + 0.25) * t ** 1.45))
    for i in range(n - 1, -1, -1):
        t = i / n
        prof.append((B * (1 - t), z0 - 0.25 + (rh + 0.25) * t ** 1.45))
    m = len(prof)
    top = [(x, s_, z) for x in (x0, x1) for (s_, z) in prof]
    bot = [(x, s_ * 0.985, z - thick) for x in (x0, x1) for (s_, z) in prof]
    v = top + bot
    T0, B0 = 0, 2 * m
    fo = []
    for i in range(m - 1):
        sm = (prof[i][0] + prof[i + 1][0]) / 2
        upn = (0.0, -1.0 if sm < 0 else 1.0, 1.4)
        fo.append(((T0 + i, T0 + i + 1, T0 + m + i + 1, T0 + m + i), upn))                     # the top
        fo.append(((B0 + i, B0 + i + 1, B0 + m + i + 1, B0 + m + i), (0.0, -upn[1] * 0.3, -1.0)))   # the soffit
        fo.append(((T0 + i, T0 + i + 1, B0 + i + 1, B0 + i), (-1.0, 0.0, 0.0)))                  # the ends
        fo.append(((T0 + m + i, T0 + m + i + 1, B0 + m + i + 1, B0 + m + i), (1.0, 0.0, 0.0)))
    for (i, sgn) in ((0, -1.0), (m - 1, 1.0)):                                                # the eave edges
        fo.append(((T0 + i, T0 + m + i, B0 + m + i, B0 + i), (0.0, sgn, -0.3)))
    add_local(b, M, mat, v, fo)
    if gables:
        for xe, sx in ((-L / 2, -1.0), (L / 2, 1.0)):
            g = [(xe, -Wd / 2, z0), (xe, Wd / 2, z0)]
            for (s_, z) in reversed(prof):
                if abs(s_) < Wd / 2 - 0.05:
                    g.append((xe, s_, max(z - thick - 0.05, z0 + 0.02)))
            add_local(b, M, 'wall', g, [(tuple(range(len(g))), (sx, 0.0, 0.0))])
            if oculus and rh > 2.2:
                window(b, M, 'E' if sx > 0 else 'W', 0.0, z0 + rh * 0.3, L / 2, min(1.1, rh * 0.28),
                       min(1.1, rh * 0.28), kind='circle')
    # bargeboards: a carved board along each gable edge, curling under at the eaves
    for xe in (x0 - 0.04, x1 + 0.04):
        pts = [W(M, (xe, s_ * 0.995, z - 0.12)) for (s_, z) in prof]
        for end, sgn in ((0, -1.0), (-1, 1.0)):
            e = Vector(pts[end])
            curl = [W(M, (xe, sgn * (B - 0.1), z0 - 0.75)), W(M, (xe, sgn * (B - 0.55), z0 - 0.95))]
            pts = ([tuple(c) for c in curl[::-1]] + pts) if end == 0 else (pts + [tuple(c) for c in curl])
            del e
        blib.curve(b, 'trim', pts, 0.13, 0.13, n=4)
    ridge = [W(M, (x0 + 0.1, 0.0, z0 + rh + 0.05)), W(M, (x1 - 0.1, 0.0, z0 + rh + 0.05))]
    blib.strut(b, 'trim', ridge[0], ridge[1], 0.17, 0.17, n=5)
    if finials:
        for xe in (x0 + 0.15, x1 - 0.15):
            bse = Vector(W(M, (xe, 0.0, z0 + rh + 0.1)))
            blib.strut(b, 'bronze', tuple(bse), tuple(bse + Vector((0, 0, 1.7))), 0.13, 0.0, n=5)
            blib.sphere(b, 'bronze', bse.x, bse.y, bse.z + 0.55, 0.2, n=6, rings=4)


def roof_z(Wd, z0, rh, ov, s_):
    """The roof's height over the local offset s_ from the ridge line."""
    B = Wd / 2 + ov
    t = max(0.0, 1 - abs(s_) / B)
    return z0 - 0.25 + (rh + 0.25) * t ** 1.45


def dormer(b, M, xd, Wd, z0, rh, ov, w=1.9):
    """A gabled dormer rising from the front wall's line through the eave, its window lit (rivendell1)."""
    s_front = -Wd / 2
    depth = 2.6
    hb = 2.1
    blib.box(b, 'wall', xd, s_front + depth / 2, z0 - 0.3, w, depth, hb + 0.3, M=M)
    window(b, M, 'S', xd, z0 + 0.1, Wd / 2 - 0.0, w * 0.55, hb * 0.78, kind='round')
    Md = M @ T(xd, s_front + depth / 2, 0.0, rz=90.0)
    roof(b, Md, depth + 0.4, w, z0 + hb - 0.2, 1.4, ov=0.35, ove=0.25, thick=0.2, n=4, gables=True, finials=False,
         oculus=False)


def house(b, x, y, z, L, Wd, H, rz=0.0, rh=6.0, storeys=2, gable_front=False, dormers=0, plinth=3.5,
          win=(0.95, 2.1, 'round'), roof_mat='roof', side_windows=True, south_big=None, ov=0.8):
    """An elven house: a plinth of dressed stone, pale walls with carved storey bands, a cornice and corner
    pilasters, rows of lit windows on every storey and side, a steep bell-cast roof (ridge along x, or a gable to the
    front), dormers. Returns its matrix."""
    M = T(x, y, z, rz)
    blib.box(b, 'stone', 0, 0, -plinth, L + 0.8, Wd + 0.8, plinth + 0.55, M=M)
    blib.box(b, 'wall', 0, 0, 0.55, L, Wd, H - 0.55, M=M, top=False)
    sh = (H - 0.55) / storeys
    for k in range(1, storeys):
        blib.box(b, 'trim', 0, 0, 0.55 + k * sh - 0.15, L + 0.2, Wd + 0.2, 0.3, M=M)
    blib.box(b, 'trim', 0, 0, H - 0.35, L + 0.35, Wd + 0.35, 0.4, M=M)
    for sx in (-1, 1):
        for sy in (-1, 1):
            blib.box(b, 'ivory', sx * (L / 2 - 0.05), sy * (Wd / 2 - 0.05), 0.55, 0.45, 0.45, H - 0.9, M=M)
    ww, wh, kind = win
    for k in range(storeys):
        lz = 0.55 + k * sh + 0.55
        hgt = min(wh, sh - 1.1)
        for face, span, wall in (('S', L, Wd / 2), ('N', L, Wd / 2), ('E', Wd, L / 2), ('W', Wd, L / 2)):
            if face in 'EW' and not side_windows:
                continue
            n = max(1, int((span - 1.2) / (ww + 1.15)))
            for j in range(n):
                ls = -span / 2 + (j + 0.5) * span / n
                if face == 'S' and south_big and k == 0 and abs(ls) < south_big[0] / 2 + 0.6:
                    continue
                window(b, M, face, ls, lz, wall, ww, hgt, kind=kind, glow=face == 'S')
    if south_big:                                         # a great arched window / door in the front
        bw, bh = south_big
        window(b, M, 'S', 0.0, 0.6, Wd / 2, bw, bh, kind='pointed')
    if gable_front:
        Mr = M @ T(rz=90.0)
        roof(b, Mr, Wd, L, H, rh, ov=ov, mat=roof_mat)
    else:
        roof(b, M, L, Wd, H, rh, ov=ov, mat=roof_mat)
        for j in range(dormers):
            xd = -L / 2 + (j + 0.5) * L / dormers
            dormer(b, M, xd, Wd, H, rh, ov)
    return M


def balcony(b, M, x0, x1, y_wall, depth, z, corbels=True, rail='rail', sides=True):
    """A gallery along a local south wall: a slab, the carved railing (cut-out cards) along its front and ends,
    curved corbels under it."""
    yf = y_wall - depth
    blib.box(b, 'stone', (x0 + x1) / 2, (y_wall + yf) / 2, z - 0.35, x1 - x0, depth, 0.35, M=M)
    blib.box(b, 'trim', (x0 + x1) / 2, yf + 0.06, z - 0.45, x1 - x0 + 0.1, 0.14, 0.2, M=M)
    n = max(1, int(round((x1 - x0) / 1.8)))
    face = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
    for j in range(n):
        xm = x0 + (j + 0.5) * (x1 - x0) / n
        card(b, rail, W(M, (xm, yf - 0.02, z + 0.5)), tuple(face), (x1 - x0) / n, 1.0)
    if sides:
        for xe, sx in ((x0, -1.0), (x1, 1.0)):
            fs = (M.to_3x3() @ Vector((sx, 0, 0))).normalized()
            k = max(1, int(round(depth / 1.8)))
            for j in range(k):
                ym = y_wall - (j + 0.5) * depth / k
                card(b, rail, W(M, (xe + sx * 0.02, ym, z + 0.5)), tuple(fs), depth / k, 1.0)
    if corbels:
        k = max(2, int((x1 - x0) / 2.2) + 1)
        for j in range(k):
            xc = x0 + 0.3 + (x1 - x0 - 0.6) * j / (k - 1)
            pts = [W(M, (xc, y_wall - (depth - 0.25) * math.sin(t * math.pi / 2), z - 0.4 - 2.2 * (1 - t) ** 1.3))
                   for t in np.linspace(0, 1, 6)]
            blib.curve(b, 'stone', pts, 0.22, 0.12, n=4)


def lamp(b, x, y, z, post=True, size=1.0):
    """A lantern on a slender post (or hanging): a bronze cap over a glowing glass (LAMPS: its additive halo)."""
    if post:
        blib.cyl(b, 'trim', x, y, z, 0.07, 2.0, n=5)
        z = z + 2.0
    blib.cyl(b, 'lamp', x, y, z, 0.17 * size, 0.38 * size, n=6)
    blib.cone(b, 'bronze', x, y, z + 0.38 * size, 0.24 * size, 0.3 * size, n=6)
    LAMPS.append((x, y, z + 0.2 * size, size))


def arch_band(b, mat, x0, x1, y, zs, depth, thick, n=10):
    """A round arch in the x-z plane between x0 and x1 springing at zs: a band of rectangular section."""
    xm, r = (x0 + x1) / 2, (x1 - x0) / 2
    secs = []
    for i in range(n + 1):
        a = math.pi * (1 - i / n)
        cx, cz = xm + r * math.cos(a), zs + r * math.sin(a)
        ox, oz = math.cos(a), math.sin(a)
        secs.append([(cx, y - depth / 2, cz), (cx, y + depth / 2, cz),
                     (cx + ox * thick, y + depth / 2, cz + oz * thick), (cx + ox * thick, y - depth / 2, cz + oz * thick)])
    loft(b, mat, secs)


def rib(b, mat, pts, r=0.1):
    blib.curve(b, mat, pts, r, r, n=4)


def semicircle(c, r, plane='xz', n=10, a0=0.0, a1=math.pi):
    cx, cy, cz = c
    out = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        if plane == 'xz':
            out.append((cx + r * math.cos(a), cy, cz + r * math.sin(a)))
        else:
            out.append((cx, cy + r * math.cos(a), cz + r * math.sin(a)))
    return out


# --------------------------------------------------------------------------- the buildings
def face_y(x, z):
    """The front face of the rock at column x and height z (its outermost point)."""
    return surface_y(rock_h, x, z, -30.0, 10.0)


def substructure(b, xs, z_top, z_bot, rng, ivy=True):
    """Massive stone piers down the cliff under a gallery, joined by round arches at their heads (rivendell1),
    autumn creeper hanging from the arches."""
    ys = []
    for x in xs:
        y = min(face_y(x, zz) for zz in np.linspace(z_bot, z_top - 1.0, 6)) - 0.9
        ys.append(y)
        zt = z_top - 0.75                                   # under the gallery's slab
        blib.box(b, 'stone', x, y + 3.2, z_bot, 1.6, 7.8, zt - z_bot, rz=rng.uniform(-2, 2), bottom=True)
        blib.box(b, 'trim', x, y - 0.83, z_top - 1.6, 1.9, 0.25, 0.35)        # a carved band under the arches
        # the foot: a corbel tapering back into the rock
        secs = []
        for t in np.linspace(0.0, 1.0, 5):
            zz = z_bot - 7.0 * t
            hw = 0.8 * (1 - 0.75 * t)
            y0 = y + 2.6 * t ** 0.8
            secs.append([(x - hw, y0, zz), (x + hw, y0, zz), (x + hw, y + 7.0, zz), (x - hw, y + 7.0, zz)])
        loft(b, 'stone', secs)
    for i in range(len(xs) - 1):
        y = min(ys[i], ys[i + 1]) + 0.6
        zs = z_top - 1.6 - (xs[i + 1] - xs[i]) / 2
        arch_band(b, 'stone', xs[i] + 0.7, xs[i + 1] - 0.7, y, zs, 1.8, 0.75)
        blib.box(b, 'stone', (xs[i] + xs[i + 1]) / 2, y, z_top - 1.0, xs[i + 1] - xs[i], 1.8, 1.0)
        if ivy:
            for k in range(2):
                xm = xs[i] + (xs[i + 1] - xs[i]) * (0.3 + 0.4 * k) + rng.uniform(-0.4, 0.4)
                hh = rng.uniform(3.0, 5.0)
                card(b, 'ivy', (xm, y - 1.0, z_top - 1.2 - hh / 2), (0.0, -1.0, 0.25), hh * 0.8, hh)


def lip_rail(b, pts, z, inset=0.5, step=1.8):
    """The carved railing along the rock's lip (pts west to east along the front): cards facing outwards."""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L          # outward (south) for a west->east front
        n = max(1, int(round(L / step)))
        for j in range(n):
            t = (j + 0.5) / n
            x, y = x0 + (x1 - x0) * t - nx * inset, y0 + (y1 - y0) * t - ny * inset
            card(b, 'rail', (x, y, z + 0.5), (nx, ny, 0.0), L / n, 1.0)


def paving(b, pts, z=PLAT + 0.06):
    blib.prism(b, 'pave', pts, z - 0.4, 0.4)


def build_house(b):
    """Extra static: the Last Homely House (two storeys, the cross gable, dormers, the gallery over the cliff on its
    arched substructure), the Hall of Fire behind it (tall lancets), the west house with its glass roof on the lower
    ledge, the terraces with stone seats over the river."""
    palette()
    sprite_palette('rail', 'lattice', 'ivy')
    b.tiny_px = 0
    rng = random.Random(11)
    # the Last Homely House
    L, Wd, H = 13.0, 8.0, 9.4
    M = house(b, -10.5, -8.6, PLAT, L, Wd, H, storeys=2, rh=6.6, dormers=2)
    Mr = M @ T(0.0, -Wd / 4 - 0.3, 0.0, rz=90.0)
    roof(b, Mr, Wd / 2 + 1.4, 5.2, H, 5.4, ov=0.6, ove=0.5, oculus=False)
    window(b, Mr, 'W', 0.0, H + 0.4, (Wd / 2 + 1.4) / 2, 1.5, 2.6, kind='pointed')   # the cross gable's window
    balcony(b, M, -L / 2 - 0.2, L / 2 + 0.2, -Wd / 2, 3.0, 0.6)
    lamp(b, -10.5 - 5.5, -15.0, PLAT + 0.6, size=0.9)
    lamp(b, -10.5 + 5.5, -15.0, PLAT + 0.6, size=0.9)
    substructure(b, [-16.6, -12.4, -8.6, -4.4], PLAT + 0.3, 24.0, rng)
    # the Hall of Fire
    house(b, -12.0, 4.8, PLAT, 15.0, 8.5, 8.6, storeys=1, rh=6.4, win=(1.15, 5.2, 'pointed'))
    # the west house on its ledge, its roof of glass (rivendell1's conservatory)
    Mw = house(b, -27.0, -3.4, LEDGE, 6.6, 6.2, 7.2, rz=8.0, storeys=2, rh=4.8, gable_front=True, roof_mat='glass')
    balcony(b, Mw, -3.5, 3.5, -3.1, 2.4, 0.6)
    lamp(b, -24.0, -9.0, LEDGE, size=0.8)
    # the terraces west of the house: the railing along the lip, stone seats, lanterns
    lip_rail(b, [(-22.0, -9.5), (-19.5, -12.6), (-16.8, -13.9)], PLAT)
    for (x, y, rz) in ((-20.0, -10.6, 52.0), (-18.2, -12.0, 30.0)):
        blib.box(b, 'stone', x, y, PLAT, 1.8, 0.6, 0.45, rz=rz)
        blib.box(b, 'stone', x + 0.2, y + 0.35, PLAT, 1.8, 0.2, 1.0, rz=rz)
    lamp(b, -21.4, -9.6, PLAT, size=0.8)
    paving(b, [(-20.0, -6.0), (-3.0, -6.0), (-3.0, 0.3), (-20.0, 0.3)])
    paving(b, [(-19.0, -12.4), (-16.8, -13.6), (-16.8, -6.0), (-21.0, -6.0), (-21.0, -9.0)])
    # the upper hall on its terrace in the valley wall, a stair climbing to it from the rock's top
    Mu = house(b, -11.4, 19.2, UPPER_Z, 9.0, 5.6, 6.6, rz=-3.0, storeys=1, rh=4.8, win=(1.0, 3.4, 'pointed'))
    balcony(b, Mu, -4.7, 4.7, -2.8, 2.2, 0.6)
    lamp(b, -16.2, 15.8, UPPER_Z, size=0.8)
    lip_rail(b, [(-17.0, 15.0), (-16.0, 15.0)], UPPER_Z, inset=0.4)
    for i in range(12):                                      # the stair: flights along the wall's foot
        t = i / 11
        zz = PLAT + (UPPER_Z - PLAT) * t
        xx = -4.0 - 1.2 * math.sin(t * math.pi)
        yy = surface_y(cliff_h, xx, zz + 0.6, 0.0, 40.0) - 0.6
        blib.box(b, 'stone', xx, yy, zz - 0.6, 1.5, 1.3, 0.6, rz=8.0)
    print('  Rivendell house: %d verts, %d windows lit, %d lamps' % (len(b.verts), len(WINDOWS), len(LAMPS)))


TOWER = (-2.4, 6.0)
BELV = (19.6, 12.6)


def build_tower(b, x, y, z0):
    """The slender tower of rivendell2: a stone foot, a tall pale shaft with slit windows climbing it, a gallery
    ring, the lantern stage of tall lit windows under a cornice and four pinnacles, and the elven LEAF SPIRE."""
    blib.lathe(b, 'stone', [(2.7, -3.0), (2.7, 2.6), (2.3, 3.2)], 8, x, y, z0, smooth=False)
    blib.lathe(b, 'wall', [(2.05, 3.2), (1.95, 14.0), (1.82, 25.0), (1.75, 28.5)], 10, x, y, z0, smooth=True)
    for zz in (3.2, 9.6, 16.2, 22.4):                        # carved string courses
        blib.lathe(b, 'trim', [(2.05 - 0.011 * zz, zz), (2.22 - 0.011 * zz, zz + 0.2), (2.12 - 0.011 * zz, zz + 0.45),
                               (2.0 - 0.011 * zz, zz + 0.5)], 10, x, y, z0, smooth=False)
    for j in range(8):                                     # slender ribs running up the shaft
        a = 2 * math.pi * (j + 0.5) / 8
        blib.strut(b, 'ivory', (x + 2.02 * math.cos(a), y + 2.02 * math.sin(a), z0 + 3.4),
                   (x + 1.8 * math.cos(a), y + 1.8 * math.sin(a), z0 + 24.6), 0.1, 0.08, n=4)
    M = T(x, y, z0)
    for k, zz in enumerate(np.arange(5.0, 25.0, 3.6)):
        window(b, M, 'S', 0.0, zz, 1.98 - 0.006 * zz, 0.45, 1.5, kind='pointed', frame=False)
    # the gallery ring
    blib.cyl(b, 'trim', x, y, z0 + 24.6, 2.7, 0.5, n=12)
    for j in range(8):
        a = 2 * math.pi * (j + 0.5) / 8
        c = (x + 2.62 * math.cos(a), y + 2.62 * math.sin(a), z0 + 25.6)
        if math.sin(a) < 0.2:
            card(b, 'rail', c, (math.cos(a), math.sin(a), 0.0), 2.05, 1.0)
    # the lantern stage
    blib.lathe(b, 'wall', [(1.75, 28.5), (1.75, 35.0)], 8, x, y, z0, smooth=False)
    for j in range(8):
        a = 2 * math.pi * j / 8 - math.pi / 2
        Mj = T(x, y, z0, rz=math.degrees(a) + 90.0)
        window(b, Mj, 'S', 0.0, 29.2, 1.62, 0.8, 4.4, kind='pointed', glow=abs(a + math.pi / 2) < 0.1)
    blib.lathe(b, 'trim', [(1.95, 35.0), (2.15, 35.5), (1.9, 36.0)], 8, x, y, z0, smooth=False)
    for j in range(4):
        a = 2 * math.pi * j / 4 + math.pi / 4
        px_, py_ = x + 1.85 * math.cos(a), y + 1.85 * math.sin(a)
        blib.strut(b, 'ivory', (px_, py_, z0 + 35.5), (px_, py_, z0 + 39.0), 0.22, 0.0, n=5)
    # the leaf spire: swelling, then drawn out to a fine point, ribbed
    prof = [(1.8, 36.0), (2.05, 37.3), (1.95, 38.8), (1.55, 40.6), (1.05, 42.6), (0.6, 44.6), (0.25, 46.6),
            (0.0, 48.6)]
    blib.lathe(b, 'roof', prof, 12, x, y, z0, smooth=True)
    for j in range(6):
        a = 2 * math.pi * j / 6
        pts = [(x + (r + 0.07) * math.cos(a), y + (r + 0.07) * math.sin(a), z0 + zz) for r, zz in prof[:-1]]
        blib.curve(b, 'bronze', pts, 0.07, 0.03, n=4)
    blib.strut(b, 'bronze', (x, y, z0 + 48.3), (x, y, z0 + 50.8), 0.07, 0.0, n=5)
    LAMPS.append((x, y - 1.9, z0 + 31.0, 1.6))


def build_belvedere(b, x, y, z0):
    """The belvedere of rivendell1: a small octagonal tower on the rock's back slope, its open lantern of slender
    columns under a ribbed dome."""
    blib.lathe(b, 'stone', [(2.0, -3.0), (2.0, 1.0)], 8, x, y, z0, smooth=False)
    blib.lathe(b, 'wall', [(1.7, 1.0), (1.6, 11.0)], 8, x, y, z0, smooth=False)
    M = T(x, y, z0)
    for zz in (3.0, 7.0):
        window(b, M, 'S', 0.0, zz, 1.62, 0.6, 1.8, kind='round', frame=False)
    blib.cyl(b, 'trim', x, y, z0 + 11.0, 2.0, 0.4, n=8)
    for j in range(6):
        a = 2 * math.pi * j / 6
        blib.cyl(b, 'ivory', x + 1.55 * math.cos(a), y + 1.55 * math.sin(a), z0 + 11.4, 0.12, 2.8, n=5)
    blib.cyl(b, 'trim', x, y, z0 + 14.2, 1.9, 0.35, n=8)
    blib.lathe(b, 'roof', [(1.95, 14.55), (1.9, 15.4), (1.4, 16.6), (0.6, 17.6), (0.0, 18.4)], 8, x, y, z0, smooth=True)
    blib.strut(b, 'bronze', (x, y, z0 + 18.2), (x, y, z0 + 19.8), 0.06, 0.0, n=4)
    lamp(b, x, y, z0 + 11.8, post=False, size=1.2)


def build_east(b):
    """Extra static: the east house (a gable to the front, its great arched window, the gallery over the east fall
    on piers), the library behind it, the belvedere and the slender tower."""
    palette()
    sprite_palette('rail', 'lattice', 'ivy')
    rng = random.Random(12)
    Me = house(b, 15.6, -8.9, PLAT, 8.2, 7.4, 8.6, rz=-4.0, storeys=2, rh=6.8, gable_front=True,
               south_big=(2.0, 4.4))
    balcony(b, Me, -4.3, 4.3, -3.7, 2.4, 0.6)
    substructure(b, [12.0, 15.6, 19.4], PLAT + 0.3, 26.0, rng)
    lamp(b, 11.8, -14.2, PLAT + 0.6, size=0.8)
    house(b, 15.4, 2.8, PLAT, 9.6, 6.6, 7.2, rz=9.0, storeys=1, rh=5.4, win=(1.0, 3.6, 'pointed'))
    build_belvedere(b, BELV[0], BELV[1], PLAT)
    build_tower(b, TOWER[0], TOWER[1], PLAT)
    lip_rail(b, [(17.5, -14.4), (20.5, -12.0)], PLAT)
    paving(b, [(9.0, -4.6), (21.0, -4.6), (21.0, -0.6), (9.0, -0.6)])
    print('  Rivendell east: %d verts, %d windows lit, %d lamps' % (len(b.verts), len(WINDOWS), len(LAMPS)))


ARC_Y = -10.4
ARC_X = (-3.6, 11.8)
PAV = (26.0, -2.6)


def build_arcade(b):
    """Extra static: the ARCADE BRIDGE over the stream just above its falls (rivendell1/2): a deck on piers whose
    round arches let the water through, an arcade of slender columns and lattice arches with little ribbed domes over
    every bay, lanterns hanging in the bays; the Council's lattice pavilion on the east ledge; the small bridge over
    the stream behind; paving."""
    palette()
    sprite_palette('rail', 'lattice', 'ivy')
    x0, x1 = ARC_X
    y = ARC_Y
    zd = PLAT + 0.35
    blib.box(b, 'stone', (x0 + x1) / 2, y, zd - 1.0, x1 - x0, 3.6, 1.0)
    blib.box(b, 'trim', (x0 + x1) / 2, y - 1.82, zd - 1.05, x1 - x0 + 0.1, 0.16, 0.3)
    piers = [0.4, 3.0, 5.6, 8.2]
    for px_ in piers:
        blib.box(b, 'stone', px_, y, PLAT - 5.0, 1.0, 3.8, 4.2)
        blib.box(b, 'stone', px_, y - 1.95, PLAT - 5.0, 0.7, 0.4, 4.0)
    for i in range(len(piers) - 1):
        arch_band(b, 'stone', piers[i] + 0.5, piers[i + 1] - 0.5, y, PLAT - 2.6, 3.6, 0.55)
    # the arcade
    nb = 6
    xs = [x0 + 0.25 + (x1 - x0 - 0.5) * k / nb for k in range(nb + 1)]
    hc = 3.3
    for xc in xs:
        for sy in (-1, 1):
            yy = y + sy * 1.5
            blib.cyl(b, 'ivory', xc, yy, zd, 0.24, 0.25, n=6)
            blib.cyl(b, 'ivory', xc, yy, zd + 0.25, 0.14, hc - 0.25, n=6)
            blib.cyl(b, 'ivory', xc, yy, zd + hc - 0.15, 0.2, 0.2, n=6)
        rib(b, 'ivory', semicircle((xc, y, zd + hc), 1.5, plane='yz', n=8), 0.09)     # transverse arch
    for k in range(nb):
        xa, xb = xs[k], xs[k + 1]
        xm, r = (xa + xb) / 2, (xb - xa) / 2
        for sy in (-1, 1):
            rib(b, 'ivory', semicircle((xm, y + sy * 1.5, zd + hc), r, plane='xz', n=8), 0.1)
        top = (xm, y, zd + hc + 1.9)                     # the little dome: four ribs from the column heads
        for (cx, cy) in ((xa, y - 1.5), (xb, y - 1.5), (xa, y + 1.5), (xb, y + 1.5)):
            pts = []
            for t in np.linspace(0, 1, 7):
                pts.append((cx + (top[0] - cx) * math.sin(t * math.pi / 2), cy + (top[1] - cy) * math.sin(t * math.pi / 2),
                            zd + hc + 1.9 * math.sin(t * math.pi / 2) ** 0.7))
            rib(b, 'ivory', pts, 0.07)
        blib.strut(b, 'bronze', top, (top[0], top[1], top[2] + 0.8), 0.06, 0.0, n=4)
        card(b, 'lattice', (xm, y - 1.52, zd + (hc + r) / 2 + 0.05), (0.0, -1.0, 0.0), 2 * r - 0.25, hc + r - 0.15)
        lamp(b, xm, y, zd + hc - 0.9, post=False, size=0.8)
    lamp(b, x0 - 0.4, y - 1.8, zd, size=0.9)
    lamp(b, x1 + 0.4, y - 1.8, zd, size=0.9)
    # the Council's pavilion on the east ledge (rivendell2's lattice dome)
    px_, py_ = PAV
    z0 = EAST_Z
    blib.lathe(b, 'stone', [(3.7, -2.5), (3.7, 0.7), (3.4, 0.9)], 12, px_, py_, z0, smooth=False)
    R = 3.0
    for j in range(8):
        a = 2 * math.pi * j / 8
        blib.cyl(b, 'ivory', px_ + R * math.cos(a), py_ + R * math.sin(a), z0 + 0.9, 0.16, 4.0, n=6)
    blib.lathe(b, 'trim', [(3.25, 4.9), (3.25, 5.35), (2.9, 5.35)], 12, px_, py_, z0, smooth=False)
    for j in range(8):
        a = 2 * math.pi * j / 8
        pts = []
        for t in np.linspace(0, 1, 9):
            rr = R * (1.0 - t) ** 0.55 * (1 + 0.12 * math.sin(t * math.pi))
            pts.append((px_ + rr * math.cos(a), py_ + rr * math.sin(a), z0 + 5.35 + 3.6 * t ** 0.85))
        rib(b, 'ivory', pts, 0.09)
        a2 = a + math.pi / 8                             # the interlacing curves between the ribs
        pts = [(px_ + R * 0.98 * (1 - t) ** 0.7 * math.cos(a2 + 0.5 * math.sin(t * math.pi)),
                py_ + R * 0.98 * (1 - t) ** 0.7 * math.sin(a2 + 0.5 * math.sin(t * math.pi)),
                z0 + 5.35 + 2.8 * t) for t in np.linspace(0, 0.9, 7)]
        rib(b, 'ivory', pts, 0.05)
        if math.sin(a + math.pi / 8) < 0.3:
            am = a + math.pi / 8
            card(b, 'lattice', (px_ + R * math.cos(am) * 0.93, py_ + R * math.sin(am) * 0.93, z0 + 3.0),
                 (math.cos(am), math.sin(am), 0.0), 2.25, 4.1)
    blib.strut(b, 'bronze', (px_, py_, z0 + 8.9), (px_, py_, z0 + 10.6), 0.08, 0.0, n=5)
    lamp(b, px_, py_, z0 + 4.0, post=False, size=1.1)
    # the little bridge over the stream behind the house
    yb = 0.5
    xc = float(chan_x(yb))
    secs = []
    for i in range(11):
        t = i / 10
        xx = xc - 3.2 + 6.4 * t
        zt = PLAT + 0.1 + 1.0 * math.sin(math.pi * t)
        secs.append([(xx, yb - 0.9, zt - 0.5), (xx, yb + 0.9, zt - 0.5), (xx, yb + 0.9, zt), (xx, yb - 0.9, zt)])
    loft(b, 'stone', secs)
    for sy in (-1, 1):
        pts = [(xc - 3.2 + 6.4 * t, yb + sy * 0.85, PLAT + 0.9 + 1.0 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 9)]
        rib(b, 'ivory', pts, 0.06)
    paving(b, [(-3.0, -12.3), (12.0, -12.3), (12.0, -8.4), (-3.0, -8.4)], PLAT + 0.0)
    print('  Rivendell arcade: %d verts, %d lamps' % (len(b.verts), len(LAMPS)))


# --------------------------------------------------------------------------- the woods (extra static, cards)
TREE_SPRITES = [('pineA', lambda: sprites.pine(1)), ('pineB', lambda: sprites.pine(2, slim=0.75, light=0.1)),
                ('pineC', lambda: sprites.pine(5, slim=0.9, light=-0.05)),
                ('autG', lambda: sprites.autumn_spray(3, mix=(0.45, 0.2, 0.05, 0.25, 0.05, 0.0))),          # gold
                ('autA', lambda: sprites.autumn_spray(4, mix=(0.15, 0.45, 0.12, 0.08, 0.05, 0.15))),        # amber
                ('autR', lambda: sprites.autumn_spray(6, mix=(0.08, 0.2, 0.45, 0.02, 0.08, 0.17))),         # rust
                ('autY', lambda: sprites.autumn_spray(8, mix=(0.25, 0.08, 0.02, 0.45, 0.2, 0.0), light=0.05)),  # birch
                ('autO', lambda: sprites.autumn_spray(9, mix=(0.15, 0.1, 0.05, 0.1, 0.6, 0.0), light=-0.05))]    # olive
CARD_N = {}


def _nkey(p):
    return (round(p[0], 2), round(p[1], 2), round(p[2], 2))


def tree_normals(p, mat):
    n = CARD_N.get(_nkey(p))
    if n is not None:
        return n
    if mat.startswith('pine'):
        return (0.0, -0.45, 0.89)
    return None


def card_n(b, mat, c, facing, w, hgt, n):
    k0 = len(b.verts)
    if not card(b, mat, c, facing, w, hgt, clip=True):
        return
    nn = tuple(Vector(n).normalized())
    for v in b.verts[k0:]:
        CARD_N[_nkey(v)] = nn


GARDEN_TREES = [  # (x, y, height, crown radius, colours)
    (-21.6, -4.2, 9.0, 3.4, ('autG', 'autA', 'autY')), (-20.8, 10.5, 10.0, 3.6, ('autA', 'autR', 'autG')),
    (9.2, -6.4, 7.5, 2.4, ('autY', 'autG')), (-6.5, 12.6, 9.5, 3.3, ('autR', 'autA', 'autO')),
    (9.6, 9.2, 9.0, 3.2, ('autG', 'autY', 'autA')), (0.2, 12.6, 8.5, 2.8, ('autA', 'autG')),
    (23.6, 9.0, 9.0, 3.0, ('autR', 'autA')), (29.0, -9.2, 7.0, 2.6, ('autG', 'autA'), EAST_Z),
    (29.6, 4.2, 7.5, 2.8, ('autY', 'autG', 'autO'), EAST_Z), (-30.4, 2.6, 7.0, 2.6, ('autA', 'autR'), LEDGE),
    (-3.2, -1.4, 7.0, 2.3, ('autG', 'autY')), (-17.6, 21.0, 7.0, 2.4, ('autR', 'autA'), UPPER_Z),
    (-5.6, 21.5, 6.5, 2.2, ('autG', 'autY'), UPPER_Z)]

KEEP_OUT = [(-17.8, -16.2, -3.2, -3.8), (-20.2, 0.0, -3.8, 9.8), (-31.5, -9.0, -22.5, 1.5), (10.8, -16.0, 21.0, -4.2),
            (9.8, -1.6, 21.2, 7.4), (-5.2, 3.2, 0.4, 8.8), (17.2, 10.0, 22.2, 15.4), (-4.4, -12.8, 12.6, -7.8),
            (22.0, -6.8, 30.2, 1.6), (-14.5, -30.0, -10.5, -17.0), (-17.8, -21.0, -7.6, -10.0),
            (-16.6, 15.4, -5.8, 22.6), (-5.6, 13.0, -2.4, 18.0)]


def kept_out(x, y):
    for (x0, y0, x1, y1) in KEEP_OUT:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    if y < 18.5 and abs(x - float(chan_x(y))) < 3.4 and float(rock_h(x, y)) > PLAT - 4.0:
        return True
    if abs(y - float(river_y(x))) < river_halfw(x) + 0.6:
        return True
    return False


def ground_at(x, y):
    return max(float(rock_h(x, y)), float(cliff_h(x, y)))


def slope_at(x, y, d=0.6):
    gx = (ground_at(x + d, y) - ground_at(x - d, y)) / (2 * d)
    gy = (ground_at(x, y + d) - ground_at(x, y - d)) / (2 * d)
    return math.hypot(gx, gy)


def build_trees(b):
    """Extra static: the woods. Dark spruces and firs on the talus round the rock's foot, the river's south bank,
    the ledges, the valley wall's shoulders and crest (cut-out cards, sprites.pine); the gardens' broad-leaved trees
    in autumn gold, amber, rust and birch-yellow (trunks and crowns of leaf-spray cards, sprites.autumn_spray);
    bushes of autumn colour on the ledges of the faces."""
    palette()
    for name, make in TREE_SPRITES:
        material(name, h('3a4a2a'), ao=False, spec=0.14, refl=6)
        blib.PALETTE[name].update(sprite=_sprite(name, make))
    material('bark', h('5a5048'), h('4a4139'))
    blib.PALETTE['bark'].update(scale=1.2, vcracks=(0.8, 0.4), cavity=0.6)
    b.normal_fn = tree_normals
    b.tiny_px = 0
    b.sprite_v = 0.75
    rng = random.Random(1971)
    face = (0.0, -1.0, 0.34)
    # conifers: Poisson-thinned over the woodable ground
    pts = []
    for _ in range(26000):
        x, y = rng.uniform(-33.5, 33.5), rng.uniform(-38.5, 38.5)
        if hex_d(x, y) > HEX - 0.8 or kept_out(x, y):
            continue
        z = ground_at(x, y)
        if z < 0.3:
            continue
        sl = slope_at(x, y)
        top = float(rock_h(x, y)) > PLAT - 1.0 and y < 15.0 and float(cliff_h(x, y)) < PLAT
        if sl > 2.4 or (top and not (abs(x) > 19.0 or y > 10.5)):
            continue
        sp = 1.8 if z > PLAT + 2.0 else 2.0
        if any((x - px_) ** 2 + (y - py_) ** 2 < sp * sp for px_, py_, _ in pts[-400:]):
            continue
        pts.append((x, y, z))
    n_p = 0
    for (x, y, z) in pts:
        hgt = rng.uniform(5.5, 10.5) * (1.15 if z > PLAT + 2 else 1.0) * (0.75 if z > 62 else 1.0)
        kind = rng.choice(('pineA', 'pineA', 'pineB', 'pineC'))
        w = hgt * (0.62 if kind != 'pineB' else 0.5)
        if max(hex_d(x - w / 2, y), hex_d(x + w / 2, y)) > HEX - 0.3:
            hgt *= 0.6
            w *= 0.6
            if max(hex_d(x - w / 2, y), hex_d(x + w / 2, y)) > HEX - 0.3:
                continue
        c = (x, y, z + hgt / 2 - 0.45)
        n_p += bool(card(b, kind, c, face, w, hgt, clip=True))
    # the garden trees: a trunk and a few limbs, a crown of leaf-spray cards
    n_c = 0
    for t in GARDEN_TREES:
        x, y, hgt, R, cols = t[:5]
        z0 = t[5] if len(t) > 5 else PLAT
        cz = z0 + hgt - R * 0.9
        lean = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), 0.0))
        trunk = [(x, y, z0 - 0.6), (x + lean.x * 0.3, y + lean.y * 0.3, z0 + hgt * 0.3),
                 (x + lean.x, y + lean.y, cz)]
        blib.curve(b, 'bark', trunk, 0.42, 0.18, n=6)
        for k in range(4):
            a = 2 * math.pi * k / 4 + rng.uniform(-0.4, 0.4)
            p0 = Vector(trunk[1]) + Vector((0, 0, hgt * 0.15 * (k + 1) / 4))
            p1 = Vector((x + lean.x + R * 0.7 * math.cos(a), y + lean.y + R * 0.5 * math.sin(a),
                         cz + rng.uniform(-0.6, 0.8)))
            blib.strut(b, 'bark', tuple(p0), tuple(p1), 0.16, 0.05, n=4)
        C = Vector((x + lean.x, y + lean.y, cz))
        N = int(14 * R * R / 3.0) + 18
        for k in range(N):
            while True:
                d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
                if d.length <= 1.0:
                    break
            if d.y > 0.55 and rng.random() < 0.7:
                continue                                     # the back of the crown is never seen
            p = C + Vector((d.x * R, d.y * R * 0.8, d.z * R * 0.85 + 0.2 * R))
            nrm = (Vector((d.x, d.y, d.z + 0.45))).normalized()
            sz = rng.uniform(1.7, 2.6) * (R / 3.0) ** 0.5
            if hex_d(p.x, p.y) > HEX - sz * 0.75 - 0.2:
                continue
            card_n(b, rng.choice(cols), tuple(p), (d.x * 0.4, -1.0, 0.45), sz, sz, tuple(nrm))
            n_c += 1
    # autumn bushes on the ledges and the talus
    n_b = 0
    for _ in range(9000):
        if n_b >= 140:
            break
        x, y = rng.uniform(-33.0, 33.0), rng.uniform(-30.0, 30.0)
        if hex_d(x, y) > HEX - 1.0 or kept_out(x, y):
            continue
        z = ground_at(x, y)
        if z < 2.0 or slope_at(x, y) > 2.2 or (z > PLAT - 1.0 and y < 10.0):
            continue
        cols = rng.choice((('autA', 'autR'), ('autG', 'autO'), ('autR', 'autO'), ('autY', 'autG')))
        for k in range(3):
            sz = rng.uniform(1.4, 2.2)
            c = (x + rng.uniform(-0.8, 0.8), y + rng.uniform(-0.4, 0.4), z + sz * 0.35)
            if hex_d(c[0], c[1]) > HEX - sz:
                continue
            card_n(b, rng.choice(cols), c, face, sz * 1.2, sz, (rng.uniform(-0.3, 0.3), -0.5, 0.8))
        n_b += 1
    n_f = face_growth(b, rng)
    print('  Rivendell woods: %d conifers, %d crown cards, %d bushes, %d on the faces, %d verts' % (
        n_p, n_c, n_b, n_f, len(b.verts)))


def face_hit(x, y, z, dx, dy, hfn=None, reach=34.0):
    """March from (x, y) along (dx, dy) at height z until the ground rises to z: the face point, or None."""
    hfn = hfn or rock_h
    n = int(reach / 0.15)
    xs = x + dx * 0.15 * np.arange(n)
    ys = y + dy * 0.15 * np.arange(n)
    hh = hfn(xs, ys)
    k = np.nonzero(hh >= z)[0]
    if not len(k) or k[0] == 0:
        return None
    return float(xs[k[0]]), float(ys[k[0]])


def face_growth(b, rng):
    """Small conifers and autumn bushes clinging to the sheer faces (rivendell1's dark growth on every ledge): on
    the front face and both flanks of the rock and on the valley wall, kept off the falls, the piers and the path."""
    fall_x = [(p[0][0], w1) for key, p, w0, w1 in falls()]
    n = 0
    jobs = [('front', 190), ('west', 70), ('east', 70), ('wall', 90)]
    for side, count in jobs:
        made = 0
        for _ in range(count * 12):
            if made >= count:
                break
            if side == 'front':
                x, z = rng.uniform(-28.0, 28.0), rng.uniform(3.0, PLAT - 3.0)
                hit = face_hit(x, -36.0, z, 0.0, 1.0)
                out = (0.0, -1.0)
            elif side in ('west', 'east'):
                sg = -1.0 if side == 'west' else 1.0
                y, z = rng.uniform(-13.0, 12.0), rng.uniform(3.0, PLAT - 3.0)
                hit = face_hit(sg * 34.0, y, z, -sg, 0.0)
                out = (sg, 0.0)
            else:
                x = rng.uniform(-26.0, 26.0)
                hit = None
                z = rng.uniform(PLAT + 3.0, 66.0)
                h0 = face_hit(x, 0.0, z, 0.0, 1.0, hfn=cliff_h, reach=39.0)
                hit = h0
                out = (0.0, -1.0)
            if hit is None:
                continue
            hx, hy = hit
            if hex_d(hx, hy) > HEX - 2.5:
                continue
            if any(abs(hx - fx) < fw * 0.9 + 1.2 for fx, fw in fall_x) and side in ('front', 'wall'):
                continue
            if side == 'front' and (PATH_X[0] - 1.0 < hx < PATH_X[1] + 1.0 and z < PLAT - 1.0):
                continue
            if side == 'front' and z > 24.0 and (-18.0 < hx < -3.0 or 11.0 < hx < 20.5):
                continue                                       # the piers under the galleries
            c = (hx + out[0] * 0.7, hy + out[1] * 0.7, z)
            nrm = (out[0] * 0.6, out[1] * 0.6 - 0.2, 0.75)
            facing = (out[0] * 0.5, -1.0, 0.3)
            if rng.random() < 0.6:
                hgt = rng.uniform(2.4, 4.4)
                card_n(b, rng.choice(('pineA', 'pineC', 'pineB')), (c[0], c[1], c[2] + hgt * 0.4), facing,
                       hgt * 0.6, hgt, nrm)
            else:
                cols = rng.choice((('autA', 'autR'), ('autG', 'autO'), ('autO', 'autR'), ('autY', 'autG')))
                for k in range(2):
                    sz = rng.uniform(1.3, 2.2)
                    card_n(b, rng.choice(cols), (c[0] + rng.uniform(-0.6, 0.6), c[1], c[2] + rng.uniform(-0.3, 0.5)),
                           facing, sz * 1.2, sz, nrm)
            made += 1
        n += made
    return n


# --------------------------------------------------------------------------- the skinned part and the effects
EYE_C = (-30.0, 0.0, LEDGE)


def build_eye(b):
    """The skinned part (Carn Dum's way): three stones on the west ledge that carry the effect bones."""
    palette()
    rng = random.Random(4)
    for (x, y) in ((-30.6, -0.8), (-29.8, 1.6), (-31.0, 2.4)):
        blib.sphere(b, 'rock', x, y, LEDGE, rng.uniform(0.4, 0.6), n=8, rings=5, squash=0.7)


def _still(t):
    return 0.3 * math.sin(2 * math.pi * t / 12.0)


GAZE = dict(fn=_still, T=12.0, spans=60)

FX_BONES = {'fxfall': (5.0, -14.0, 20.0), 'fxspray': (5.0, -20.0, 2.0), 'fxmist': (0.0, -22.0, 2.0),
            'fxriver': (0.0, -23.0, 0.5), 'fxglow': (0.0, -12.0, 45.0), 'fxlamp': (0.0, -10.0, 42.0)}


def rig():
    return [('fxglow', 'eyeroot', FX_BONES['fxglow'], 'RIV_GLOW'),
            ('fxlamp', 'eyeroot', FX_BONES['fxlamp'], 'RIV_LAMPS'),
            ('fxfall', 'eyeroot', FX_BONES['fxfall'], 'RIV_FALLS'),
            ('fxriver', 'eyeroot', FX_BONES['fxriver'], 'RIV_RIVER'),
            ('fxspray', 'eyeroot', FX_BONES['fxspray'], 'RIV_SPRAY'),
            ('fxmist', 'eyeroot', FX_BONES['fxmist'], 'RIV_MIST')]


def _ensure_lights():
    """WINDOWS and LAMPS are filled while the buildings are built; for the effects, build them on a scratch builder."""
    if WINDOWS and LAMPS:
        return
    WINDOWS.clear()
    LAMPS.clear()
    for fn in (build_house, build_east, build_arcade):
        fn(blib.Builder(seed=1))


# ---- water: the stock fire material scrolling OUR water textures (the shader moves them; no bone animation).
# The scroll runs towards v = 0 ("up" a normal fire card), so every water strip is mapped with v DECREASING along
# the flow (its source at v = N tiles, its end at 0): the water runs down the falls and along the river.
# Speeds are the UV maps' A (255 fastest; the fire 184): FIRST GUESSES, tune after the in-game test.
FALL_SPEED = 235
VEIL_SPEED = 150
RIVER_SPEED = 70
SPRAY_SPEED = 40
FALL_TILE = 8.0          # units of fall per texture tile
RIVER_TILE = 9.0
MIST_STOPS = [(0.0, (6, 8, 10)), (0.5, (40, 46, 52)), (0.85, (84, 92, 100)), (1.0, (118, 126, 134))]
SPRAY_STOPS = [(0.0, (10, 12, 14)), (0.5, (70, 78, 86)), (0.85, (150, 160, 170)), (1.0, (205, 214, 222))]


def _water_base(seed, kind):
    """A seamless water texture (top row first, 256 x 128): 'fall' = white water streaked along the flow with clumps
    of foam; 'veil' = the softer spray sheet round a fall; 'river' = ripples and threads of foam."""
    import flames
    h_, w_ = 256, 128
    if kind == 'river':
        c = flames.periodic_cloud(w_, h_ // 4, seed, beta=1.5)
        c = np.repeat(c, 4, axis=0)
        f = flames.periodic_cloud(w_, h_, seed + 1, beta=1.2, lo_cut=8.0)
        dens = np.clip(1.6 * (c - 0.55), 0, 1) * 0.7 + 0.3 * np.clip(2.0 * (f - 0.6), 0, 1)
        rgb = np.array((196, 214, 222), np.float32)
        a = np.clip(0.06 + 0.9 * dens, 0, 1)
    else:
        st = flames.periodic_cloud(w_, h_ // 8, seed, beta=1.3, lo_cut=3.0)
        st = np.repeat(st, 8, axis=0)
        st = (st + np.roll(st, 4, axis=0)) / 2                 # streaks along the fall (seamless)
        cl = flames.periodic_cloud(w_, h_, seed + 3, beta=2.0)
        if kind == 'fall':
            dens = np.clip(0.55 * st + 0.45 * cl, 0, 1)
            dens = np.clip((dens - 0.25) / 0.6, 0, 1)
            rgb = np.array((226, 238, 246), np.float32)
            a = np.clip(0.18 + 0.85 * dens, 0, 1)
        else:
            dens = np.clip(0.3 * st + 0.7 * cl, 0, 1)
            rgb = np.array((214, 226, 236), np.float32)
            a = np.clip(0.05 + 0.55 * dens ** 1.4, 0, 1)
    img = np.zeros((h_, w_, 4), np.float32)
    img[..., :3] = rgb[None, None, :] * (0.72 + 0.28 * dens[..., None])
    img[..., 3] = 255 * a
    return img


def _water_mask(kind, seed=0):
    """The silhouette across a strip (constant along it: the strip tiles the texture): soft, ragged sides."""
    h_, w_ = 256, 128
    u = (np.arange(w_) + 0.5) / w_
    rng = np.random.default_rng(seed)
    edge = {'fall': 0.22, 'veil': 0.45, 'river': 0.3}[kind]
    prof = np.clip((1 - np.abs(2 * u - 1)) / edge, 0, 1) ** 1.3
    if kind == 'fall':                        # a few separate ribbons of water inside the sheet
        prof *= 0.78 + 0.22 * np.cos(2 * math.pi * (u * rng.uniform(2.5, 3.5) + rng.random()))
    m = np.zeros((h_, w_, 4), np.float32)
    m[..., :3] = 255
    m[..., 3] = 255 * prof[None, :]
    return m


def water_set(out_dir, prefix, kind, speed, seed):
    import dds
    import flames
    bn, mn = prefix + '_FireB0.dds', prefix + '_FireM0.dds'
    dds.write_dxt3(os.path.join(out_dir, bn), np.clip(_water_base(seed, kind), 0, 255).astype(np.uint8))
    dds.write_dxt3(os.path.join(out_dir, mn), np.clip(_water_mask(kind, seed), 0, 255).astype(np.uint8))
    flames.uv_map(os.path.join(out_dir, prefix + '_FireUV.dds'), 133, 255, 0, speed)
    flames.uv_map(os.path.join(out_dir, prefix + '_EmberUV.dds'), 255, 255, 0, 0)
    dds.write_dxt3(os.path.join(out_dir, prefix + '_Ember.dds'), np.zeros((64, 64, 4), np.uint8))
    return (bn, mn), [bn, mn, prefix + '_FireUV.dds', prefix + '_EmberUV.dds', prefix + '_Ember.dds']


def _strip(path, widths, tile, lying=False, ahead=0.0):
    """Quads along a flow path (source first): [(bl, br, tr, tl, (v_bl, v_tl))], each facing the camera (a lying
    strip faces up), v decreasing along the flow (the shader's scroll then runs WITH the flow)."""
    P = [np.array(p, float) for p in path]
    L = [0.0]
    for i in range(1, len(P)):
        L.append(L[-1] + float(np.linalg.norm(P[i] - P[i - 1])))
    tot = L[-1]
    out = []
    for i in range(len(P) - 1):
        t = P[i + 1] - P[i]
        t /= np.linalg.norm(t)
        side = np.cross(t, CAMV)
        if lying:
            side[2] = 0.0
        side /= np.linalg.norm(side)
        off = -CAMV * ahead
        w0, w1 = widths[i] / 2, widths[i + 1] / 2
        v0, v1 = (tot - L[i]) / tile, (tot - L[i + 1]) / tile
        a, c = P[i] + off, P[i + 1] + off
        out.append((a - side * w0, a + side * w0, c + side * w1, c - side * w1, (v0, v1)))
    return out


def fall_strips():
    """(core quads, veil quads) of every fall, in world units."""
    core, veil = [], []
    for key, path, w0, w1 in falls():
        n = len(path)
        ws = [w0 + (w1 - w0) * i / (n - 1) for i in range(n)]
        core += _strip(path, ws, FALL_TILE, ahead=0.15)
        veil += _strip(path, [w * 1.7 + 0.6 * i / (n - 1) for i, w in enumerate(ws)], FALL_TILE * 1.4, ahead=0.5)
    return core, veil


def river_strips():
    """The Bruinen (flowing east, past the falls' feet) and the stream across the rock's top (south, to the lip)."""
    pts = river_pts(48)
    ends = (pts[0][0], pts[-1][0])
    river = _strip([(x, y, 0.42) for x, y in pts], [2 * river_halfw(x, ends) * 0.9 for x, _ in pts], RIVER_TILE,
                   lying=True)
    ys = np.linspace(17.0, -12.6, 24)
    chan = _strip([(float(chan_x(y)), y, PLAT - 1.3) for y in ys],
                  [3.4 + 1.2 * math.exp(-((y - 15.5) / 2.5) ** 2) for y in ys], RIVER_TILE * 0.6, lying=True)
    return river, chan


def _rel(quads, bone, k, combo):
    B = np.array(FX_BONES[bone], float)
    return [tuple(tuple((p - B) * k) for p in q[:4]) + (combo, q[4]) for q in quads]


def spray_textures(out_dir, prefix):
    """Spray rising from the plunge pools: seamless cloud bases, soft column silhouettes (flames.soft_masks), the
    UV map scrolling slowly UP, no embers."""
    import dds
    import flames
    bases, masks = [], []
    for k in range(4):
        c = flames.periodic_cloud(128, 256, 601 + k)
        c2 = flames.periodic_cloud(128, 256, 701 + k, beta=1.4, lo_cut=6.0)
        dens = np.clip(0.6 * c + 0.4 * c2, 0, 1)
        img = np.zeros((256, 128, 4), np.float32)
        img[..., :3] = (255 * (0.55 + 0.45 * dens))[..., None]
        img[..., 3] = 255 * np.clip(0.3 + 0.75 * dens, 0, 1)
        img = flames.tint_fire(img, SPRAY_STOPS)
        n = '%s_FireB%d.dds' % (prefix, k)
        dds.write_dxt3(os.path.join(out_dir, n), np.clip(img, 0, 255).astype(np.uint8))
        bases.append(n)
    for k, m in enumerate(flames.soft_masks((15, 16, 17, 18))):
        n = '%s_FireM%d.dds' % (prefix, k)
        dds.write_dxt3(os.path.join(out_dir, n), np.clip(m, 0, 255).astype(np.uint8))
        masks.append(n)
    flames.uv_map(os.path.join(out_dir, prefix + '_FireUV.dds'), 133, 255, 0, SPRAY_SPEED)
    flames.uv_map(os.path.join(out_dir, prefix + '_EmberUV.dds'), 255, 255, 0, 0)
    dds.write_dxt3(os.path.join(out_dir, prefix + '_Ember.dds'), np.zeros((64, 64, 4), np.uint8))
    return bases, masks, [prefix + '_FireUV.dds', prefix + '_EmberUV.dds', prefix + '_Ember.dds']


def _spray_em():
    """Spray at the falls' feet and where the valley wall's falls land on the rock; (point, scale)."""
    rng = random.Random(23)
    em = []
    for key, path, w0, w1 in falls():
        x, y, z = path[-1]
        big = key in ('mainA', 'mainB', 'great')
        for j in range(5 if big else 3):
            em.append((Vector((x + rng.uniform(-1.6, 1.6), y - rng.uniform(0.3, 1.6), z - 0.4)),
                       rng.uniform(0.8, 1.1) * (1.0 if big else 0.7)))
    return em


def _mist_em():
    """Mist in the gorge (standing banks low along the river, before the foot of the rock) and a thin lying haze on
    the water; a few wisps round the valley wall's shoulders. (point, scale, lying)"""
    rng = random.Random(29)
    em = []
    for j in range(16):
        x = -26.0 + 52.0 * (j + rng.uniform(-0.3, 0.3)) / 15
        y = float(river_y(x)) + rng.uniform(-1.0, 2.5)
        if hex_d(x, y) > HEX - 1.0:
            continue
        em.append((Vector((x, y, 0.2)), rng.uniform(0.8, 1.1), False))
    for j in range(14):
        x = -26.0 + 52.0 * (j + rng.uniform(-0.3, 0.3)) / 13
        y = float(river_y(x)) + rng.uniform(-2.0, 2.0)
        if hex_d(x, y) > HEX - 1.0:
            continue
        em.append((Vector((x, y, 0.8)), rng.uniform(1.0, 1.3), True))
    return em


FX_SETS = {  # key: (file, bone, emitters, height, per, kind)
    'RIV_SPRAY': ('MEC_RivSpray', 'fxspray', _spray_em, 8.0, 2, 'spray'),
    'RIV_MIST': ('MEC_RivMist', 'fxmist', _mist_em, 9.0, 1, 'mist'),
}


def mist_tongues(key, k):
    import flames
    name, bone, emf, hgt, per, kind = FX_SETS[key]
    bw = Vector(FX_BONES[bone])
    rng = random.Random(zlib.crc32(name.encode()) & 0xffff)
    out = []
    for e in emf():
        p, sc = e[0], e[1]
        lying = len(e) > 2 and e[2]
        q = (p - bw) * k
        tg = flames.steady_tongues([(q.x, q.y, q.z, sc)], 12.0, rng, per=per, size=hgt * k,
                                   tilt=-76.0 if lying else None, sink=0.0 if lying else 0.04)
        for t in tg:
            t.w = t.h * (rng.uniform(1.6, 2.1) if lying else rng.uniform(1.2, 1.6) if kind == 'mist' else
                         rng.uniform(0.9, 1.2))
        out += tg
    return out


def glow_effect(k):
    """The light of the windows: one soft warm glow per lit window facing the camera (WINDOWS), all on one picture."""
    _ensure_lights()
    bx, by, bz = FX_BONES['fxglow']
    quads = []
    for (x, y, z, w, hgt) in WINDOWS:
        hw, hh = w * 0.95 + 0.25, hgt * 0.62 + 0.25
        quads.append(((x - hw - bx) * k, (x + hw - bx) * k, (z - hh - bz) * k, (z + hh - bz) * k, (y - 0.18 - by) * k))
    return dict(name='MEC_RivGlow', quads=quads,
                tex_args=dict(lines=[(0.0, -0.32, 0.0, 0.3, 0.5)], box=(-1.0, 1.0, -1.0, 1.0), px=128,
                              color=(255, 196, 118), core=0.5, halo=0.55, sigma=(0.16, 0.5), alpha_keep=0.5))


def lamp_quads(k):
    _ensure_lights()
    bx, by, bz = FX_BONES['fxlamp']
    out = []
    for (x, y, z, sz) in LAMPS:
        r = 0.9 * sz
        out.append(((x - r - bx) * k, (x + r - bx) * k, (z - r - bz) * k, (z + r - bz) * k, (y - 0.35 - by) * k))
    return out


LAMP_TEX = dict(lines=[(0.0, 0.0, 0.0, 0.0, 0.22)], box=(-1.0, 1.0, -1.0, 1.0), px=128, color=(255, 214, 150),
                core=0.95, halo=0.6, sigma=(0.14, 0.42), alpha_keep=0.5)


def model_effects(out_dir, k):
    import flames
    import glow
    files = []
    pc, f1 = water_set(out_dir, 'MEC_RivFallC', 'fall', FALL_SPEED, 401)
    pv, f2 = water_set(out_dir, 'MEC_RivFallV', 'veil', VEIL_SPEED, 411)
    pr, f3 = water_set(out_dir, 'MEC_RivWater', 'river', RIVER_SPEED, 421)
    files += f1 + f2 + f3
    core, veil = fall_strips()
    files += flames.write_fire_quads(out_dir, 'MEC_RivFalls', _rel(veil, 'fxfall', k, 0) + _rel(core, 'fxfall', k, 1),
                                     None, None, pairs=[pv, pc])
    river, chan = river_strips()
    files += flames.write_fire_quads(out_dir, 'MEC_RivRiver', _rel(river + chan, 'fxriver', k, 0), None, None,
                                     pairs=[pr])
    sb, sm, so = spray_textures(out_dir, 'MEC_RivSpray')
    mb, mm, mo = flames.fog_textures(out_dir, 'MEC_RivMist', MIST_STOPS, hspeed=10)
    files += sb + sm + so + mb + mm + mo
    files += flames.write_fire(out_dir, 'MEC_RivSpray', mist_tongues('RIV_SPRAY', k), sb, sm)
    files += flames.write_fire(out_dir, 'MEC_RivMist', mist_tongues('RIV_MIST', k), mb, mm)
    files += glow.write(out_dir, 'MEC_RivLamps', lamp_quads(k), LAMP_TEX)
    return files


def preview_overlays(out_dir):
    """The water, spray, mist and lanterns for the preview (additive), frozen at one moment."""
    import dds
    import flames
    out = []

    def tex(prefix, kind):
        b_ = _water_base({'fall': 401, 'veil': 411, 'river': 421}[kind], kind)
        m_ = _water_mask(kind, {'fall': 401, 'veil': 411, 'river': 421}[kind])
        img = b_.copy()
        img[..., 3] = b_[..., 3] * m_[..., 3] / 255.0
        return np.clip(img, 0, 255).astype(np.uint8)
    core, veil = fall_strips()
    river, chan = river_strips()
    for quads, img in ((veil, tex('V', 'veil')), (core, tex('C', 'fall')), (river + chan, tex('W', 'river'))):
        for (bl, br, tr, tl, (vb, vt)) in quads:
            out.append(([tuple(bl), tuple(br), tuple(tr), tuple(tl)], [(0, 1, 2, 3)],
                        [(0.0, vb), (1.0, vb), (1.0, vt), (0.0, vt)], img))
    for key, (name, bone, _, _, _, kind) in FX_SETS.items():
        pre = name
        b_ = dds.decode_dxt3(os.path.join(out_dir, pre + '_FireB0.dds')).astype(np.float32)
        m_ = dds.decode_dxt3(os.path.join(out_dir, pre + '_FireM0.dds')).astype(np.float32)
        img = b_.copy()
        img[..., 3] = b_[..., 3] * m_[..., 3] / 255.0
        img = np.clip(img, 0, 255).astype(np.uint8)
        bw = FX_BONES[bone]
        for tg in mist_tongues(key, 4.0):
            qq = flames.rest_quat(tg)
            hw = tg.w / 2
            P = []
            for (x, z) in ((-hw, -0.06 * tg.h), (hw, -0.06 * tg.h), (hw, 0.94 * tg.h), (-hw, 0.94 * tg.h)):
                rx, ry, rz = flames.qrotate(qq, (x, 0.0, z))
                P.append((bw[0] + (tg.base[0] + rx) / 4.0, bw[1] + (tg.base[1] + ry) / 4.0,
                          bw[2] + (tg.base[2] + rz) / 4.0))
            out.append((P, [(0, 1, 2, 3)], [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], img))
    limg = dds.decode_dxt3(os.path.join(out_dir, 'MEC_RivLamps_DIFF.dds'))
    bx, by, bz = FX_BONES['fxlamp']
    for (x0, x1, z0, z1, y) in lamp_quads(4.0):
        P = [(bx + x0 / 4, by + y / 4, bz + z0 / 4), (bx + x1 / 4, by + y / 4, bz + z0 / 4),
             (bx + x1 / 4, by + y / 4, bz + z1 / 4), (bx + x0 / 4, by + y / 4, bz + z1 / 4)]
        out.append((P, [(0, 1, 2, 3)], [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], limg))
    return out


# --------------------------------------------------------------------------- parts and previews
EXTRA_STATICS = [('cliff', build_cliff, 2048), ('house', build_house, 2048), ('east', build_east, 2048),
                 ('arcade', build_arcade, 2048), ('trees', build_trees, 2048)]

PREVIEW = [((0, -190, 250), (0, 2, 40), 34),                     # the game's view
           ((0, -110, 70), (0, -8, 30), 36),                      # the front: falls, arcade, house
           ((-120, -130, 120), (0, 0, 40), 36),                   # from the south-west
           ((110, -120, 110), (4, 0, 42), 36),                    # from the south-east
           ((-10, -60, 60), (2, -6, 42), 34)]                     # the arcade and the main house up close
