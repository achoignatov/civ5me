"""Minas Tirith v2, the Tower of Guard: the landmark of Gondor's capital (an IMPROVEMENT, docs/LANDMARKS.md).

2026-11-29, a complete redesign (the user: "remove any mountain-like assets ... make the city much taller ... similar in
shape to Carn Dum ... impressive and detailed ... really accurate to the movies and Tolkien's work. The tree on the top
is extremely important: extremely detailed and noticeable; branches, maybe leaves underneath"). v1 (the city cut into
a snowy Mount Mindolluin) is in git history.

Tolkien (The Return of the King, V.1 "Minas Tirith") and the 2003 film:
  * seven levels, each delved into the hill, each walled, each with a gate; the gates face different ways, so the
    road climbs back and forth (here: the Great Gate faces the plain = the camera, the others alternate west / east);
  * the first wall "of exceeding height and strength" (here the tallest, heavily battered at the foot);
  * the great PROW of rock, "a pier of rock ... like the keel of a mighty ship", splits every circle but the first:
    its top is level with the Citadel and runs out east to "its sheer point" above the Great Gate, crowned with
    battlements, so a man in the Citadel could look down from it to the Gate 700 feet below;
  * the Citadel on the seventh level: the White Tower of Ecthelion, fifty fathoms from its foot to its pinnacle,
    "shining like a spike of pearl and silver, tall and fair and shapely, and its pinnacle glittered as if it were
    wrought of crystals"; white banners on the battlements; the banner of the King on the tower: black, "and upon it
    in white the White Tree, seven stars about it and a high crown above";
  * the Court of the Fountain: "a sward of bright green, and there stood a fountain sweet ... and beside it ... the
    White Tree drooping over the pool"; its guards in black with silver winged helms. Here the Tree as in the days of
    the King: in flower, its leaves "long and shapely, dark above and silver beneath", its blossoms "white like the
    sunlit snow";
  * the film: white and cream stone, blue-grey slate roofs, houses stacked against the walls in many storeys, the
    slender white tower with its tall slit windows, galleries, a balcony over the prow, a needle spire.

There is NO mountain: the seven circles are full rings rising like a tall stepped cone (Carn Dum's proportions:
the Citadel at 87.5, the tower's pinnacle at 141, the King's banner to 146), fitting the tile.

Models (Carn Dum's proven layout: a static main part + extra statics with their own 2048 textures + a small skinned
part): main = the terraces, the seven walls and the prow; 'walls' = battlements, towers, the gates, the frieze of
houses built into the walls, white banners; 'town' / 'town2' = the houses of the six lower circles; 'citadel' = the
Tower of Ecthelion and the Citadel's halls; 'tree' = the Court of the Fountain and THE WHITE TREE (its own model and
texture: ~600 tapering branches in five orders and ~1,000 cut-out cards of hanging leaf sprays and blossom); the
skinned part = the King's banner swinging on its pole (PIVOT_MATS).
"""
import math
import random

from mathutils import Vector

import blib
import sprites
from blib import material, hexcol as h, box, cyl, lathe, dome, T
from moria_v4 import fbm, tube as mtube, _spline as spline
from minas_morgul import loft, panel, arch_pts, oriented

BAKE = True
BAKE_PX = 2048
EYE_PX = 512
EYE_AO = 16
PART_AO = 24
PIVOT_MATS = {'flag'}

HEX = 33.6
R = [31.0, 26.4, 22.2, 18.4, 15.0, 11.9, 9.0]       # the seven walls (outer face at the top)
STEP = 13.5
ZT = [6.5 + STEP * k for k in range(7)]             # the floor of each level (the first hides the stock houses)
ZC = ZT[6]                                          # the Citadel: 87.5
PAR = 1.3                                           # parapet above the floor behind it
WT = [1.8, 1.0, 0.9, 0.9, 0.8, 0.8, 0.8]            # wall thickness at the top (the wall-walk)
BAT = [1.5, 0.35, 0.35, 0.3, 0.3, 0.3, 0.3]         # batter: how far the foot stands out
FIRST_TOP = 11.2                                    # the first wall stands high over its level
GATES = [270.0, 238.0, 302.0, 240.0, 300.0, 242.0, 322.0]   # degrees (270 = south = the plain = the camera)

PR0, PR1 = R[6] - 0.8, 28.6                         # the prow: root (in the Citadel) .. its point (top)
KEEL_R0 = 27.0                                      # the keel's foot on the first level
FLARE = 0.03                                        # the prow widens downwards

TOWER = (0.0, 2.6)
TOWER_TOP = ZC + 53.5                               # the pinnacle (141)
FLAG_Z = TOWER_TOP + 3.0
EYE_C = (TOWER[0], TOWER[1], FLAG_Z)
TREE = (0.0, -6.6)                                  # the White Tree, in the Court of the Fountain before the tower
TS = 1.45                                           # its scale (the user: "extremely ... noticeable")
LAWN_R = 4.3
POOL = (2.7, -8.0)


# --------------------------------------------------------------------------------------------- shape helpers
def polar(r, a):
    a = math.radians(a)
    return r * math.cos(a), r * math.sin(a)


def hex_d(x, y):
    ax, ay = abs(x), abs(y)
    return max(ax, 0.5 * ax + 0.8660254 * ay)


def wall_top(k):
    return FIRST_TOP if k == 0 else ZT[k] + PAR


def wall_foot(k):
    return -0.6 if k == 0 else ZT[k - 1] - 0.2


def hw_top(r):
    t = min(1.0, max(0.0, (r - PR0) / (PR1 - PR0)))
    return 0.3 + 4.7 * (1.0 - t) ** 0.85


def keel_z(r):
    """Height of the prow's underside at distance r: the keel leans out from its foot to the point."""
    if r <= KEEL_R0:
        return -1e9
    u = min(1.0, (r - KEEL_R0) / (PR1 - KEEL_R0))
    return ZT[0] + (ZC - ZT[0]) * u ** (1 / 0.7)


def floor_at(r):
    if r < R[6]:
        return ZC
    for k in range(5, -1, -1):
        if R[k + 1] <= r < R[k]:
            return ZT[k]
    return 0.0


def in_prow(x, y, pad=0.0, z=ZC):
    """(x, y) under the prow at height z (its sides flare downwards), widened by pad."""
    r = math.hypot(x, y)
    if y > 0 or r < PR0 - 0.3 or r > PR1 + pad or z < keel_z(r) - pad:
        return False
    return abs(x) < hw_top(r) + FLARE * max(0.0, ZC - z) + pad


def near_gate(k, a, width):
    """Is angle a (degrees) within `width` units of wall k's gate (along the wall)?"""
    if k < 0 or k > 6:
        return False
    d = abs(((a - GATES[k]) + 180.0) % 360.0 - 180.0)
    return math.radians(d) * R[k] < width


def arc_runs(k, step=1.0, pad=-0.3):
    """Angle runs (a0, a1) of wall k that are not inside the prow (the ends are buried in its rock)."""
    r = R[k]
    zm = (wall_foot(k) + wall_top(k)) / 2
    ok = [not in_prow(*polar(r, a), pad=pad, z=zm) for a in [i * step for i in range(int(360 / step))]]
    if all(ok):
        return [(0.0, 360.0)]
    runs, cur = [], None
    n = len(ok)
    start = ok.index(False)
    for j in range(1, n + 1):
        i = (start + j) % n
        a = (start + j) * step
        if ok[i] and cur is None:
            cur = a
        if not ok[i] and cur is not None:
            runs.append((cur, a))
            cur = None
    return runs


def arc_n(r, a0, a1, seg=1.1):
    return max(2, int(math.radians(a1 - a0) * r / seg) + 1)


# --------------------------------------------------------------------------------------------- materials
def palette():
    material('wallstone', h('ece7da'), h('d6cfbe'), spec=0.3, refl=12)
    blib.PALETTE['wallstone'].update(scale=0.4, strata=2.6, strata_amp=0.05, cracks=1.4, cavity=0.55)
    # the first wall: the same white stone, harder and a little greyer ("hard and smooth")
    material('firstwall', h('dcd8ce'), h('c7c1b3'), spec=0.4, refl=20)
    blib.PALETTE['firstwall'].update(scale=0.35, strata=3.2, strata_amp=0.04, cracks=0.8, cavity=0.5)
    material('paving', h('d6cfbe'), h('c0b8a6'))
    blib.PALETTE['paving'].update(scale=0.6, cracks=1.8, cavity=0.4)
    # the prow: pale rock (v2 test render: vertical cracks read as wood grain -> horizontal strata and fissures only)
    material('prowrock', h('d9d4c8'), h('b9b3a7'), slope_color=h('c8c2b5'), slope_start=0.6)
    blib.PALETTE['prowrock'].update(scale=0.22, strata=1.4, strata_amp=0.16, cracks=1.6, cavity=0.95)


def build_palette():
    palette()
    material('wallwin', h('ebe5d6'), h('d8d0be'), spec=0.3, refl=12)        # houses built into the walls
    blib.PALETTE['wallwin'].update(scale=0.5, cracks=1.2, cavity=0.5,
                                   windows=dict(fx=1.0 / 0.8, w=(0.36, 0.64), fz=1.0 / 1.6, h=(0.3, 0.74),
                                                color=h('2f2b27')))
    material('housewall', h('efe9dc'), h('dbd3c2'))
    blib.PALETTE['housewall'].update(scale=0.8, cracks=0.8, cavity=0.5,
                                     windows=dict(fx=1.0 / 0.62, w=(0.32, 0.68), fz=1.0 / 1.05, h=(0.36, 0.78),
                                                  color=h('34302b')))
    material('housewall2', h('e4dccb'), h('cfc6b2'))                         # older, warmer stone
    blib.PALETTE['housewall2'].update(scale=0.8, cracks=1.0, cavity=0.5,
                                      windows=dict(fx=1.0 / 0.7, w=(0.3, 0.62), fz=1.0 / 1.15, h=(0.36, 0.74),
                                                   color=h('34302b')))
    material('slate', h('4f5967'), h('626d7b'), spec=0.45, refl=30)
    blib.PALETTE['slate'].update(scale=0.9, strata=3.2, strata_amp=0.14, cavity=0.6)
    material('slate2', h('5d6470'), h('6f7681'), spec=0.4, refl=26)
    blib.PALETTE['slate2'].update(scale=0.9, strata=3.2, strata_amp=0.12, cavity=0.6)
    material('lead', h('8b949c'), h('7a838c'), spec=0.6, refl=60)
    material('towerstone', h('f8f6f0'), h('ebe7dd'), spec=0.5, refl=40)     # the White Tower: the whitest
    blib.PALETTE['towerstone'].update(scale=0.5, strata=2.2, strata_amp=0.03, cavity=0.45)
    material('pearl', h('f3f6fa'), h('dfe6ef'), spec=1.0, refl=210)           # "a spike of pearl and silver"
    material('silver', h('e9edf2'), spec=1.0, refl=200, ao=False)
    blib.PALETTE['silver'].update(solid=True)
    material('gatedark', h('3a332c'), h('2c2621'))       # deep shadow of an arch, oak doors
    blib.PALETTE['gatedark'].update(scale=2.0, vcracks=(1.5, 0.3), cavity=0.6)
    material('iron', h('2b2c31'), h('1e1f23'), spec=0.6, refl=50)
    blib.PALETTE['iron'].update(scale=1.5, cavity=0.5)
    material('window', h('2c2926'))
    blib.PALETTE['window'].update(solid=True)
    material('pennant', h('f5f3ec'), h('e6e2d6'))
    blib.PALETTE['pennant'].update(scale=2.0)
    material('pole', h('8d8f93'), spec=0.6, refl=60)
    blib.PALETTE['pole'].update(solid=True)


# --------------------------------------------------------------------------------------------- mesh helpers
def quad(b, mat, p, out, smooth=False):
    b.add([tuple(q) for q in p], [oriented(p, (0, 1, 2, 3), out)], mat, smooth=smooth)


def strip_ring(b, mat, rows, a0, a1, out_fn, n=None, smooth=True):
    """A surface of revolution between profile rows [(r, z), ...] over the angles a0..a1 (degrees), every face wound
    along out_fn(row index, cos, sin) (a 3-vector)."""
    r_max = max(r for r, _ in rows)
    n = n or arc_n(r_max, a0, a1)
    v, f = [], []
    m = len(rows)
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        c, s = math.cos(a), math.sin(a)
        v += [(r * c, r * s, z) for r, z in rows]
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * (i + 0.5) / n)
        c, s = math.cos(a), math.sin(a)
        for j in range(m - 1):
            q = (i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1)
            f.append(oriented(v, q, out_fn(j, c, s)))
    b.add(v, f, mat, smooth=smooth)


def walls_box(b, mat, x, y, z, L, W, hgt, ang):
    """Four walls of a building (no floor; a roof or a cap sits on it)."""
    hx, hy = L / 2, W / 2
    v = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0), (-hx, -hy, hgt), (hx, -hy, hgt), (hx, hy, hgt),
         (-hx, hy, hgt)]
    f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    b.add(v, f, mat, M=T(x, y, z, ang))


def roof(b, mat, x, y, z, L, W, hgt, ang, kind, o=0.12):
    """A roof without a bottom: 'hip', 'gable' (ridge along local X) or 'pyr'."""
    Lh, Wh = L / 2 + o, W / 2 + o
    if kind == 'hip':
        r = max(0.0, Lh - Wh) * 0.7 + 0.01
        v = [(-Lh, -Wh, 0), (Lh, -Wh, 0), (Lh, Wh, 0), (-Lh, Wh, 0), (-r, 0, hgt), (r, 0, hgt)]
        f = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]
    elif kind == 'pyr':
        v = [(-Lh, -Wh, 0), (Lh, -Wh, 0), (Lh, Wh, 0), (-Lh, Wh, 0), (0, 0, hgt)]
        f = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    else:
        v = [(-Lh, -Wh, 0), (Lh, -Wh, 0), (Lh, 0, hgt), (-Lh, 0, hgt), (-Lh, Wh, 0), (Lh, Wh, 0)]
        f = [(0, 1, 2, 3), (5, 4, 3, 2), (1, 5, 2), (4, 0, 3)]
    b.add(v, f, mat, M=T(x, y, z, ang))


def flat_roof(b, mat, x, y, z, L, W, ang):
    """A flat roof with a low parapet (the film has many)."""
    box(b, mat, x, y, z, L + 0.08, W + 0.08, 0.28, rz=ang)


def merlons(b, mat, pts, size=(0.55, 0.45, 0.6)):
    """Battlement teeth [(x, y, z, facing degrees)]: boxes without a bottom, one mesh."""
    w, d, hh = size
    v, f = [], []
    for (x, y, z, ang) in pts:
        k = len(v)
        M = T(x, y, z, ang)
        corners = [(-d / 2, -w / 2, 0), (d / 2, -w / 2, 0), (d / 2, w / 2, 0), (-d / 2, w / 2, 0),
                   (-d / 2, -w / 2, hh), (d / 2, -w / 2, hh), (d / 2, w / 2, hh), (-d / 2, w / 2, hh)]
        v += [tuple(M @ Vector(c)) for c in corners]
        f += [(k + 1, k + 2, k + 6, k + 5), (k + 0, k + 1, k + 5, k + 4), (k + 2, k + 3, k + 7, k + 6),
              (k + 4, k + 5, k + 6, k + 7), (k + 3, k + 0, k + 4, k + 7)]
    b.add(v, f, mat)


def merlon_ring(r, z, a0, a1, step=1.15):
    n = max(1, int(math.radians(a1 - a0) * r / step))
    return [(*polar(r, a0 + (a1 - a0) * (i + 0.5) / n), z, a0 + (a1 - a0) * (i + 0.5) / n) for i in range(n)]


def square_tower(b, mat, x, y, z0, z1, w, ang, cap='merlons', rng=None, roofmat='slate'):
    """A square tower: a moulded top band, battlements or a slate pyramid; slit windows on the outer face."""
    box(b, mat, x, y, z0, w, w, z1 - z0, rz=ang)
    box(b, mat, x, y, z1 - 0.35, w + 0.24, w + 0.24, 0.42, rz=ang)      # (its top over the shaft's: coplanar baked black)
    if cap == 'merlons':
        pts = []
        for c in range(4):
            for s_ in (-0.32, 0.32):
                ca = math.radians(ang + 90 * c)
                tx, ty = -math.sin(ca), math.cos(ca)
                px = x + (w * 0.5) * math.cos(ca) + s_ * w * tx
                py = y + (w * 0.5) * math.sin(ca) + s_ * w * ty
                pts.append((px - 0.15 * math.cos(ca), py - 0.15 * math.sin(ca), z1, ang + 90 * c))
        merlons(b, mat, pts, size=(0.42, 0.3, 0.5))
    else:
        roof(b, roofmat, x, y, z1, w + 0.1, w + 0.1, w * (1.1 if rng is None else rng.uniform(0.9, 1.4)), ang, 'pyr')
    ca = math.radians(ang)
    for zz in [z for z in (z0 + 2.0, z0 + 4.4, z0 + 6.8) if z < z1 - 1.6]:
        box(b, 'window', x + (w / 2 + 0.01) * math.cos(ca), y + (w / 2 + 0.01) * math.sin(ca), zz, 0.05, 0.22, 0.75,
            rz=ang)


def pennant(b, x, y, z, hgt=2.2, L=1.1, ang=0.0):
    """A white banner on a pole ("white banners broke and fluttered from the battlements"): a long tapering pennon."""
    cyl(b, 'pole', x, y, z, 0.05, hgt, n=5)
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    v, f = [], []
    for i in range(6):
        u = i / 5
        xx, yy = x + c * (0.05 + L * u), y + s * (0.05 + L * u)
        wav = 0.08 * math.sin(u * 6.0)
        top = z + hgt - 0.05 - 0.12 * u
        bot = z + hgt - 0.65 + 0.4 * u
        for e in (-0.012, 0.012):                  # two sides a hair apart (coplanar back faces fight)
            v += [(xx - s * (wav + e), yy + c * (wav + e), top), (xx - s * (wav + e), yy + c * (wav + e), bot)]
    for i in range(5):
        a = 4 * i
        f += [(a, a + 1, a + 5, a + 4), (a + 2, a + 6, a + 7, a + 3)]
    b.add(v, f, 'pennant')


# --------------------------------------------------------------------------------------------- the static main part
def build(b, eye=False):
    """The stone of the city: the floors of the seven levels, the seven walls (battered feet, string courses at
    each level's line) and the prow."""
    b.ao_distance = 5.0
    palette()
    blib.SKIRT_MAT[0] = 'wallstone'
    # the floors
    for k in range(7):
        z = ZT[k]
        r_out = R[k] - WT[k] + 0.05
        r_in = R[k + 1] - 0.1 if k < 6 else 0.0
        n = arc_n(r_out, 0, 360, 1.3)
        rows = [(r_in, z), ((r_in + r_out) / 2, z), (r_out, z)] if k < 6 else [(0.0, z), (r_out * 0.5, z), (r_out, z)]
        strip_ring(b, 'paving', rows, 0.0, 360.0, lambda j, c, s: (0, 0, 1), n=n, smooth=False)
    # the walls
    for k in range(7):
        mat = 'firstwall' if k == 0 else 'wallstone'
        zf, zt, zin = wall_foot(k), wall_top(k), ZT[k]
        H = zt - zf
        for a0, a1 in arc_runs(k):
            rows = [(R[k] + BAT[k], zf), (R[k] + BAT[k] * 0.12, zf + 0.42 * H), (R[k], zt)]
            strip_ring(b, mat, rows, a0, a1, lambda j, c, s: (c, s, 0.2))
            strip_ring(b, mat, [(R[k], zt), (R[k] - WT[k], zt)], a0, a1, lambda j, c, s: (0, 0, 1), smooth=False)
            strip_ring(b, mat, [(R[k] - WT[k], zt), (R[k] - WT[k], zin - 0.05)], a0, a1, lambda j, c, s: (-c, -s, 0))
            # string courses: the level's line just under the parapet (and the first wall's mid-height)
            for zc in ([zin - 0.5, 6.0] if k == 0 else [zin - 0.5]):
                r0 = R[k] + 0.02
                strip_ring(b, mat, [(r0, zc - 0.22), (r0 + 0.16, zc - 0.12), (r0 + 0.16, zc + 0.12), (r0, zc + 0.2)],
                           a0, a1, lambda j, c, s: (c, s, (-1, 0, 1)[j]), smooth=False)
            if a1 - a0 < 359.0:                    # the ends (buried in the prow)
                for a, sgn in ((a0, -1), (a1, 1)):
                    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                    sec = [(R[k] + BAT[k], zf), (R[k] + BAT[k] * 0.12, zf + 0.42 * H), (R[k], zt), (R[k] - WT[k], zt),
                           (R[k] - WT[k], zf)]
                    v = [(r * c, r * s, z) for r, z in sec]
                    b.add(v, [oriented(v, tuple(range(5)), (-s * sgn, c * sgn, 0))], mat)
    build_prow(b)


def build_prow(b):
    """The prow: a keel of pale rock thrust out from the Citadel to its sheer point over the Great Gate, its top level
    with the Citadel and paved, its sides fissured and stratified, widening downwards to their feet on the levels."""
    nz = 16
    secs = []
    rs = [PR0 + (PR1 - PR0) * (i / 58) ** 0.9 for i in range(59)]
    for i, r in enumerate(rs):
        zb = max(min(floor_at(r - 0.7), floor_at(r + 0.7)) - 0.8, keel_z(r))
        zb = min(zb, ZC - 0.35)
        left, right = [], []
        for j in range(nz):
            u = j / (nz - 1)
            z = zb + (ZC - zb) * u ** 0.85
            hw = hw_top(r) + FLARE * (ZC - z)
            depth = ZC - z
            amp = min(1.0, max(0.0, (depth - 1.4) / 5.0)) * (0.5 + 0.45 * min(1.0, hw / 3.0))
            for side, lst in ((-1, left), (1, right)):
                bul = amp * (1.1 * fbm(r * 0.3 + 7 * side, z * 0.3, 4, 51 + side)
                             + 0.35 * fbm(r * 0.9, z * 0.9, 2, 61 + side))
                st = z / 1.9
                bul += amp * 0.16 * (st - math.floor(st))                    # ledges of the strata
                if i == len(rs) - 1:
                    bul, hw_ = 0.0, 0.12
                else:
                    hw_ = hw
                lst.append((side * max(0.1, hw_ + bul), -r, z))
        secs.append([Vector(p) for p in left] + [Vector(p) for p in reversed(right)])
    loft(b, 'prowrock', secs, cap0=True, cap1=True, smooth=True)
    # the paved top
    v, f = [], []
    for r in rs:
        hw = hw_top(r) - 0.05
        v += [(-hw, -r, ZC + 0.02), (hw, -r, ZC + 0.02)]
    for i in range(len(rs) - 1):
        f.append(oriented(v, (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2), (0, 0, 1)))
    b.add(v, f, 'paving')


# --------------------------------------------------------------------------------------------- walls (extra static)
def build_walls(b):
    """Battlements on all seven walls and along the prow, towers on the walls, the seven gates (the Great Gate with
    its towers and iron doors), the frieze of houses built into the upper walls, white banners."""
    b.ao_distance = 4.0
    build_palette()
    rng = random.Random(7)
    # battlements
    for k in range(7):
        z = wall_top(k)
        size = (0.75, 0.6, 0.85) if k == 0 else (0.55, 0.45, 0.62)
        for a0, a1 in arc_runs(k):
            pad = 0.0 if a1 - a0 >= 359 else 0.8
            merlons(b, 'firstwall' if k == 0 else 'wallstone',
                    merlon_ring(R[k] - size[1] / 2, z, a0 + pad, a1 - pad, step=1.6 if k == 0 else 1.2), size=size)
    # the prow's parapets and battlements, round its point
    rs = [PR0 + 0.6 + i * 0.9 for i in range(int((PR1 - PR0 - 0.9) / 0.9))]
    for side in (-1, 1):
        pts, teeth = [], []
        for i, r in enumerate(rs):
            hw = hw_top(r)
            pts.append((side * (hw - 0.18), -r))
            if i % 1 == 0 and r > R[6] + 0.6:
                teeth.append((side * (hw - 0.18), -r, ZC + 0.9, 0.0 if side > 0 else 180.0))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            box(b, 'wallstone', (x0 + x1) / 2, (y0 + y1) / 2, ZC - 0.1, 0.36, L + 0.05, 1.0,
                rz=math.degrees(math.atan2(y1 - y0, x1 - x0)) - 90)
        merlons(b, 'wallstone', teeth, size=(0.5, 0.36, 0.55))
    box(b, 'wallstone', 0.0, -PR1 + 0.6, ZC - 0.1, 0.9, 1.2, 1.0)           # the point: a lookout
    pennant(b, 0.0, -PR1 + 0.7, ZC + 0.9, hgt=2.6, L=1.4, ang=0.0)
    # towers on the walls (none on the back where the camera never looks; none by the gates and the prow)
    for k in range(6):
        r = R[k]
        z0, z1 = wall_foot(k), wall_top(k) + (3.2 if k == 0 else 2.2)
        n = max(5, int(2 * math.pi * r / (11.0 if k == 0 else 13.0)))
        for i in range(n):
            a = 360.0 * (i + 0.5 * (k % 2)) / n
            x, y = polar(r + (1.0 if k == 0 else 0.55), a)
            if near_gate(k, a, 6.0) or in_prow(x, y, 1.5, z=z0) or hex_d(x, y) > HEX - 1.6:
                continue
            if 55.0 < a % 360.0 < 125.0 and k < 4:
                continue
            w = 2.6 if k == 0 else 1.8
            square_tower(b, 'firstwall' if k == 0 else 'wallstone', x, y, z0, z1, w, a,
                         cap='merlons' if (i + k) % 3 else 'roof', rng=rng)
    gates(b, rng)
    frieze(b, rng)


def gates(b, rng):
    for k, ga in enumerate(GATES):
        c, s = math.cos(math.radians(ga)), math.sin(math.radians(ga))
        if k == 0:
            great_gate(b, ga)
            continue
        r = R[k] + BAT[k] + 0.05
        zf = wall_foot(k) + 0.2
        panel(b, 'wallstone', (r * c, r * s, zf), (c, s), arch_pts(1.45, 4.0, k=0.5), depth=0.16)
        panel(b, 'gatedark', (r * c, r * s, zf), (c, s), arch_pts(1.0, 3.2, k=0.5), depth=0.2)
        for sg in (-1, 1):
            ta = ga + sg * math.degrees(2.4 / R[k])
            tx, ty = polar(R[k] + 0.7, ta)
            top = wall_top(k) + 2.6
            square_tower(b, 'wallstone', tx, ty, wall_foot(k), top, 1.9, ta, cap='merlons')
            pennant(b, tx, ty, top + 0.5, hgt=2.0, L=1.0, ang=ga + 90 * sg)


def great_gate(b, ga):
    """The Great Gate in the first wall: a gatehouse between two great towers, a deep arch, iron doors bound with
    bands of silver; white banners over it."""
    gy = -R[0] - 1.2
    box(b, 'firstwall', 0.0, gy, -0.6, 6.4, 3.4, 14.2)                           # the gatehouse block
    box(b, 'firstwall', 0.0, gy, 13.6, 6.8, 3.8, 0.4)
    merlons(b, 'firstwall', [(x, gy - 1.75, 14.0, 270.0) for x in (-2.7, -1.35, 0.0, 1.35, 2.7)],
            size=(0.7, 0.5, 0.8))
    panel(b, 'firstwall', (0.0, gy - 1.7, -0.6), (0, -1), arch_pts(2.6, 9.4, k=0.55), depth=0.12)
    panel(b, 'gatedark', (0.0, gy - 1.7, -0.6), (0, -1), arch_pts(2.1, 8.4, k=0.55), depth=0.18)
    for sx in (-1, 1):                                                         # the iron doors, a little ajar
        v = [(sx * 0.08, gy - 1.92, -0.3), (sx * 2.0, gy - 1.98, -0.3), (sx * 2.0, gy - 1.98, 6.2),
             (sx * 0.08, gy - 1.92, 7.6)]
        b.add(v, [oriented(v, (0, 1, 2, 3), (0, -1, 0))], 'iron')
        for zz in (1.0, 3.0, 5.0):
            box(b, 'silver', sx * 1.04, gy - 2.0, zz, 1.8, 0.06, 0.16)
    box(b, 'firstwall', 0.0, gy - 1.85, 10.2, 5.6, 0.3, 0.5)                    # carved band over the arch
    for sx in (-1, 1):
        square_tower(b, 'firstwall', sx * 4.6, gy + 0.3, -0.6, 18.0, 3.4, 270.0, cap='merlons')
        pennant(b, sx * 4.6, gy + 0.3, 18.5, hgt=3.0, L=1.6, ang=180.0 if sx < 0 else 0.0)


def frieze(b, rng):
    """Houses built into the upper walls (the film): runs of flat facets with rows of windows just proud of the
    wall's face, above the roofs of the level below."""
    for k in range(1, 7):
        z0, z1 = ZT[k] - 5.0, ZT[k] - 1.0
        r = R[k] + 0.07
        for a0, a1 in arc_runs(k):
            pad = 0.0 if a1 - a0 >= 359 else 2.0
            seg = math.degrees(1.6 / r)
            a = a0 + pad
            while a + seg < a1 - pad:
                run = rng.randint(2, 6)
                on = rng.random() < 0.55
                for _ in range(run):
                    if a + seg >= a1 - pad:
                        break
                    am = a + seg / 2
                    if on and not near_gate(k, am, 3.5) and not (60.0 < am % 360.0 < 120.0):
                        p0, p1 = polar(r, a), polar(r, a + seg)
                        top = z1 - (0.0 if (int(am) // 7) % 2 else 1.1)
                        v = [(p0[0], p0[1], z0), (p1[0], p1[1], z0), (p1[0], p1[1], top), (p0[0], p0[1], top)]
                        c, s = math.cos(math.radians(am)), math.sin(math.radians(am))
                        b.add(v, [oriented(v, (0, 1, 2, 3), (c, s, 0))], 'wallwin')
                    a += seg


# --------------------------------------------------------------------------------------------- the houses
def build_town(b):
    build_palette()
    rng = random.Random(3019)
    for k in (0, 1, 2):
        houses(b, rng, k)


def build_town2(b):
    build_palette()
    rng = random.Random(3020)
    for k in (3, 4, 5):
        houses(b, rng, k)


def houses(b, rng, k):
    """The houses of level k as in the film: tall houses of many storeys stacked against the next wall, a storey set
    back on many of them, slender house-towers; on the wider levels a second row built ON the wall's line, its fronts
    rising straight over the parapet; lanes between, streets to the gates."""
    z = ZT[k]
    rb = R[k + 1] + BAT[k + 1] * 0.6
    rf = R[k] - WT[k] + 0.25                      # the front row stands on the wall-walk, against the parapet
    avail = R[k] - WT[k] - 0.4 - rb
    top_lim = ZT[k + 1] - z - 0.8
    n = 0

    def house(x, y, ang, wdt, d, hgt, z0, setback_r=None, am=0.0):
        wall = 'housewall' if rng.random() < 0.7 else 'housewall2'
        rmat = 'slate' if rng.random() < 0.7 else 'slate2'
        walls_box(b, wall, x, y, z0, wdt, d, hgt, ang)
        kind = rng.random()
        if kind < 0.16:
            flat_roof(b, 'wallstone', x, y, z0 + hgt, wdt, d, ang)
        else:
            roof(b, rmat, x, y, z0 + hgt, wdt, d, rng.uniform(0.5, 0.85), ang, 'hip' if kind < 0.62 else 'gable')
        if setback_r is not None and rng.random() < 0.45 and hgt + 2.4 < top_lim:     # a storey set back
            d2 = d * 0.55
            x2, y2 = polar(setback_r + d2 / 2, am)
            w2 = wdt * rng.uniform(0.6, 0.95)
            h2 = rng.uniform(1.4, 2.4)
            walls_box(b, wall, x2, y2, z0 + hgt, w2, d2, h2, ang)
            roof(b, rmat, x2, y2, z0 + hgt + h2, w2, d2, rng.uniform(0.4, 0.7), ang, 'hip')

    # the back row, against the next wall
    a = rng.uniform(0, 3)
    while a < 360.0:
        d = min(avail - 0.5, rng.uniform(1.2, 1.7)) if avail > 2.0 else avail - 0.2
        rr = rb + d / 2
        wdt = rng.uniform(0.95, 1.75)
        da = math.degrees((wdt + rng.uniform(0.03, 0.14)) / rr)
        am = a + da / 2
        a += da
        x, y = polar(rr, am)
        if in_prow(x, y, 0.7, z=z) or near_gate(k + 1, am, 2.2) or near_gate(k, am, 2.6):
            continue
        if rng.random() < 0.04:                    # a little square or an alley
            continue
        ang = am + 90.0
        u = rng.random()
        if u >= 0.965 and k < 5:                     # a slender house-tower above the next wall
            tw = min(wdt, 1.3, d)
            walls_box(b, 'housewall', x, y, z, tw, tw, top_lim + 3.0, ang)
            box(b, 'wallstone', x, y, z + top_lim + 3.0, tw + 0.2, tw + 0.2, 0.3, rz=ang)
            roof(b, 'slate', x, y, z + top_lim + 3.3, tw, tw, 1.6, ang, 'pyr')
            n += 1
            continue
        hgt = rng.uniform(3.6, 6.5) if u < 0.55 else (rng.uniform(6.5, 9.5) if u < 0.9 else top_lim - 0.6)
        house(x, y, ang, wdt, d, min(hgt, top_lim), z, setback_r=rb, am=am)
        n += 1
    # the front row on the wall's line (the wider levels only)
    if avail >= 2.1:
        a = rng.uniform(0, 3)
        while a < 360.0:
            d = rng.uniform(0.75, 0.95)
            rr = rf - d / 2
            wdt = rng.uniform(1.0, 1.9)
            da = math.degrees((wdt + rng.uniform(0.05, 0.2)) / rr)
            am = a + da / 2
            a += da
            x, y = polar(rr, am)
            if in_prow(x, y, 0.9, z=z) or near_gate(k, am, 3.2) or near_gate(k + 1, am, 2.0):
                continue
            if rng.random() < 0.42:                # gaps: the lane shows behind the parapet
                continue
            house(x, y, am + 90.0, wdt, d, rng.uniform(2.4, 3.8), z)
            n += 1
    # halls with domes (the Houses of Healing on the sixth level)
    for am in ((205.0, 335.0) if k in (1, 3, 4) else ()):
        rr = rb + min(avail, 2.2) / 2
        x, y = polar(rr, am)
        if in_prow(x, y, 1.0, z=z):
            continue
        walls_box(b, 'housewall', x, y, z, 2.6, min(avail, 2.2), 3.4, am + 90)
        box(b, 'wallstone', x, y, z + 3.4, 2.75, min(avail, 2.2) + 0.15, 0.3, rz=am + 90)
        dome(b, 'lead', x, y, z + 3.7, 0.9, n=14, rings=5)
        cyl(b, 'silver', x, y, z + 4.55, 0.06, 0.5, n=5)
    print('  level %d: %d houses (terrace %.1f deep)' % (k + 1, n, avail))


# --------------------------------------------------------------------------------------------- the Citadel
def build_citadel(b):
    """The Tower of Ecthelion (white shaft in three stages with pilasters and tall slit windows, galleries, the
    balcony over the prow, the crown of pinnacles and the needle spire of pearl and silver), the Tower Hall's porch,
    Merethrond, the King's House with its dome, colonnades flanking the Court of the Fountain, the houses of the
    Citadel along its wall."""
    b.ao_distance = 4.0
    build_palette()
    rng = random.Random(1)
    tx, ty = TOWER
    z = ZC
    prof = [(3.95, 0.0), (3.95, 1.0), (3.6, 1.4), (3.6, 5.0), (3.9, 5.15), (3.9, 5.55), (3.08, 5.7),
            (2.92, 17.0), (3.3, 17.2), (3.3, 17.75), (2.82, 17.9),
            (2.66, 29.5), (3.12, 29.7), (3.12, 30.25), (2.56, 30.4),
            (2.46, 38.4), (2.95, 38.7), (2.95, 39.4), (2.22, 39.5), (2.22, 42.5), (2.4, 42.6), (2.4, 42.9)]
    lathe(b, 'towerstone', prof, 36, tx, ty, z, smooth=True)
    lathe(b, 'pearl', [(2.38, 0.0), (1.7, 2.4), (0.95, 5.5), (0.42, 8.4), (0.12, 10.2), (0.0, 10.6)], 28, tx, ty,
          z + 42.9, smooth=True)                                                  # the spire: pearl and silver
    for zz, rr in ((5.55, 3.75), (17.75, 3.16), (30.25, 2.98), (39.4, 2.82)):    # galleries: battlements
        merlons(b, 'towerstone', [(tx + rr * math.cos(math.radians(a)), ty + rr * math.sin(math.radians(a)), z + zz, a)
                                  for a in range(0, 360, 15)], size=(0.34, 0.24, 0.42))
    for k in range(8):                                                            # the crown of pinnacles
        a = math.radians(22.5 + 45 * k)
        px, py = tx + 2.62 * math.cos(a), ty + 2.62 * math.sin(a)
        cyl(b, 'towerstone', px, py, z + 39.4, 0.24, 1.6, n=6)
        lathe(b, 'pearl', [(0.26, 0.0), (0.0, 2.6)], 6, px, py, z + 41.0, smooth=False)
    # pilasters and slit windows between them, every stage
    for (z0, z1, r0, r1) in ((5.7, 17.0, 3.08, 2.92), (17.9, 29.5, 2.82, 2.66), (30.4, 38.4, 2.56, 2.46)):
        for k in range(16):
            a = 360.0 * k / 16
            ar = math.radians(a)
            rm = (r0 + r1) / 2
            box(b, 'towerstone', tx + rm * math.cos(ar), ty + rm * math.sin(ar), z + z0, 0.26, 0.3, z1 - z0, rz=a)
            if 45.0 < a < 135.0:
                continue
            a2 = math.radians(a + 11.25)
            for (w0, w1) in ((z0 + 1.2, z0 + 1.2 + (z1 - z0) * 0.62),) if z1 - z0 > 9 else ((z0 + 1.0, z1 - 1.2),):
                c = (tx + (rm + 0.02) * math.cos(a2), ty + (rm + 0.02) * math.sin(a2), z + w0)
                panel(b, 'window', c, (math.cos(a2), math.sin(a2)), arch_pts(0.2, w1 - w0, k=0.6, n=4), depth=0.03)
    for k in range(8):                                                            # the lantern's arches
        a = math.radians(45 * k)
        c = (tx + 2.23 * math.cos(a), ty + 2.23 * math.sin(a), z + 39.9)
        panel(b, 'window', c, (math.cos(a), math.sin(a)), arch_pts(0.42, 2.2, k=0.55, n=5), depth=0.03)
    # the balcony over the prow
    by = ty - 2.66
    zb = z + 24.0
    lathe(b, 'towerstone', [(0.6, -1.4), (1.7, -0.25), (1.7, 0.0)], 14, tx, by - 0.9, zb, smooth=False, a0=180,
          a1=360)
    box(b, 'towerstone', tx, by - 0.2, zb - 0.25, 3.4, 1.4, 0.25)
    merlons(b, 'towerstone', [(tx + 1.7 * math.cos(math.radians(a)), by - 0.9 + 1.7 * math.sin(math.radians(a)), zb,
                               a) for a in range(195, 360, 22)], size=(0.3, 0.22, 0.5))
    panel(b, 'window', (tx, ty - 2.67, zb), (0, -1), arch_pts(0.55, 2.4, k=0.55), depth=0.03)
    # the door of the Tower Hall facing the Court, with its porch
    panel(b, 'towerstone', (tx, ty - 3.6, z), (0, -1), arch_pts(1.25, 4.6, k=0.5), depth=0.2)
    panel(b, 'gatedark', (tx, ty - 3.62, z), (0, -1), arch_pts(0.85, 3.7, k=0.5), depth=0.24)
    for sx in (-1.6, -0.9, 0.9, 1.6):
        cyl(b, 'towerstone', tx + sx, ty - 4.25, z, 0.17, 3.6, n=8, smooth=True)
    box(b, 'towerstone', tx, ty - 4.1, z + 3.6, 4.0, 1.3, 0.45)
    roof(b, 'slate', tx, ty - 4.1, z + 4.05, 3.8, 1.2, 0.7, 0.0, 'gable')
    citadel_buildings(b, rng)


def citadel_buildings(b, rng):
    z = ZC
    # Merethrond, the Great Hall of Feasts (west), buttressed
    hx, hy = -5.6, 2.0
    walls_box(b, 'housewall', hx, hy, z, 2.6, 6.0, 4.6, 0.0)
    roof(b, 'slate', hx, hy, z + 4.6, 6.0, 2.6, 1.6, 90.0, 'gable')
    for i in range(4):
        box(b, 'wallstone', hx - 1.45, hy - 2.2 + i * 1.47, z, 0.45, 0.45, 3.8)
    # the King's House (east), its dome
    kx, ky = 5.5, 1.6
    walls_box(b, 'housewall', kx, ky, z, 3.2, 3.6, 4.0, 0.0)
    box(b, 'wallstone', kx, ky, z + 4.0, 3.4, 3.8, 0.35)
    lathe(b, 'lead', [(1.35, 0.0), (1.35, 0.6), (0.0, 0.6)], 18, kx, ky, z + 4.35, smooth=False)
    dome(b, 'lead', kx, ky, z + 4.95, 1.35, n=18, rings=6)
    cyl(b, 'silver', kx, ky, z + 6.3, 0.07, 0.8, n=5)
    # the Hall of the Kings behind the tower
    walls_box(b, 'housewall', 0.0, 6.7, z, 6.6, 2.4, 5.2, 0.0)
    roof(b, 'slate', 0.0, 6.7, z + 5.2, 6.6, 2.4, 1.4, 0.0, 'gable')
    # colonnades flanking the Court of the Fountain
    for sx in (-1, 1):
        cx = sx * 5.6
        for i in range(6):
            cyl(b, 'towerstone', cx - sx * 0.55, -7.4 + i * 1.0, z, 0.14, 2.5, n=8, smooth=True)
        walls_box(b, 'housewall', cx + sx * 0.45, -4.9, z, 0.9, 5.4, 2.5, 0.0)
        box(b, 'wallstone', cx, -4.9, z + 2.5, 1.9, 5.8, 0.35)
        roof(b, 'slate', cx, -4.9, z + 2.85, 5.8, 1.9, 0.55, 90.0, 'gable')
    # the houses of the Citadel along its wall (north, east and west)
    rr = R[6] - WT[6] - 0.9
    for i in range(20):
        a = 15.0 + 150.0 * i / 19
        if 70.0 < a < 110.0:
            continue
        x, y = polar(rr, a)
        if abs(x) < 7.2 and y < 4.5 and abs(x - (-5.6)) < 2 or math.hypot(x - 5.5, y - 1.6) < 2.8:
            continue
        hgt = rng.uniform(2.6, 4.4)
        walls_box(b, 'housewall', x, y, z, 1.6, 1.4, hgt, a + 90)
        roof(b, 'slate', x, y, z + hgt, 1.6, 1.4, 0.6, a + 90, 'hip')


# --------------------------------------------------------------------------------------------- the White Tree
_SPR = {}
CROWN = {}


def _spr(name, make):
    if name not in _SPR:
        _SPR[name] = make()
    return _SPR[name]


def tree_palette():
    palette()
    material('wtbark', h('e9e6dd'), h('c9c4b7'), spec=0.35, refl=20)        # pale, silvery bark
    blib.PALETTE['wtbark'].update(scale=2.6, vcracks=(1.6, 0.4), cavity=0.85, cracks=1.2)
    material('lawn', h('4f8a37'), h('437a2f'))                                # "a sward of bright green"
    blib.PALETTE['lawn'].update(scale=1.2, cavity=0.3, speckle=[(5.0, 0.07, h('f2f2ea')), (2.6, 0.2, h('5d9a40'))])
    material('water', h('8fb8cc'), h('7aa6bc'), spec=0.9, refl=170)
    material('towerstone', h('f8f6f0'), h('ebe7dd'), spec=0.5, refl=40)
    blib.PALETTE['towerstone'].update(scale=0.5, strata=2.2, strata_amp=0.03, cavity=0.45)
    material('guard', h('18191c'), h('202126'), spec=0.3, refl=20)            # the Guards of the Citadel: black
    material('silver', h('e9edf2'), spec=1.0, refl=200, ao=False)
    blib.PALETTE['silver'].update(solid=True)
    for name, make in (('wtSprayA', lambda: sprites.white_tree_spray(11, silver=0.2, light=-0.04)),
                       ('wtSprayB', lambda: sprites.white_tree_spray(12, silver=0.36, light=0.1)),
                       ('wtBloom', lambda: sprites.white_blossom(13))):
        material(name, h('3c5a3e') if name != 'wtBloom' else h('e8e8e2'), ao=False, spec=0.3,
                 refl=30 if name != 'wtBloom' else 40)
        blib.PALETTE[name].update(sprite=_spr(name, make))


def tree_normals(p, mat):
    """Leaf cards lit as one crown (out from its middle, tilted up); blossoms more towards the sky."""
    if not (mat.startswith('wtSpray') or mat == 'wtBloom') or not CROWN:
        return None
    (cx, cy, cz), (rx, ry, rz) = CROWN['c'], CROWN['r']
    up = 0.9 if mat == 'wtBloom' else 0.45
    n = Vector(((p[0] - cx) / rx, (p[1] - cy) / ry, (p[2] - cz) / rz + up))
    return tuple(n.normalized()) if n.length > 1e-6 else (0.0, 0.0, 1.0)


def card(b, mat, c, facing, w, hgt, up=(0.0, 0.0, 1.0), roll=0.0):
    """A cut-out card (bake SPRITES) centred on c facing `facing` (single-sided: the game's camera never turns)."""
    f = Vector(facing).normalized()
    U = Vector(up)
    ey = (U - f * f.dot(U)).normalized()
    ex = ey.cross(f)
    r = math.radians(roll)
    ex, ey = ex * math.cos(r) + ey * math.sin(r), -ex * math.sin(r) + ey * math.cos(r)
    ex, ey = ex * (w / 2), ey * (hgt / 2)
    C = Vector(c)
    v = [tuple(C - ex - ey), tuple(C + ex - ey), tuple(C + ex + ey), tuple(C - ex + ey)]
    b.add(v, [(0, 1, 2, 3)], mat)
    if not hasattr(b, 'sprite_uv'):
        b.sprite_uv = {}
    b.sprite_uv[len(b.faces) - 1] = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]


CAM = Vector((0.0, -0.68, 0.73))                    # towards the game's camera


def build_tree(b):
    """The Court of the Fountain and the White Tree (its own model and texture, the landmark's heart)."""
    b.ao_distance = 2.5
    b.normal_fn = tree_normals
    tree_palette()
    rng = random.Random(1419)
    court(b, rng)
    white_tree(b, rng, TREE[0], TREE[1], ZC + 0.3)


def court(b, rng):
    """The sward in its kerb of white stone, the pool with its fountain, four Guards of the Citadel."""
    x, y, z = TREE[0], TREE[1], ZC
    lathe(b, 'towerstone', [(LAWN_R + 0.35, 0.0), (LAWN_R + 0.35, 0.34), (LAWN_R + 0.15, 0.4), (LAWN_R, 0.34),
                            (LAWN_R, 0.28)], 48, x, y, z, smooth=False)
    lathe(b, 'lawn', [(LAWN_R + 0.01, 0.0), (LAWN_R + 0.01, 0.28), (0.0, 0.3)], 48, x, y, z, smooth=False)
    px, py = POOL
    lathe(b, 'towerstone', [(1.25, 0.0), (1.25, 0.55), (1.12, 0.62), (1.0, 0.55), (1.0, 0.42)], 30, px, py, z + 0.28,
          smooth=False)
    lathe(b, 'water', [(1.01, 0.0), (1.01, 0.46), (0.0, 0.46)], 30, px, py, z + 0.28, smooth=False)
    lathe(b, 'towerstone', [(0.2, 0.0), (0.16, 0.8), (0.42, 0.95), (0.44, 1.05), (0.12, 1.08), (0.08, 1.45),
                            (0.0, 1.5)], 12, px, py, z + 0.6, smooth=True)                 # the fountain
    for a in (215.0, 325.0, 150.0, 30.0):                                                # the guards
        gx, gy = x + (LAWN_R + 0.75) * math.cos(math.radians(a)), y + (LAWN_R + 0.75) * math.sin(math.radians(a))
        guard(b, gx, gy, z, a + 180.0)


def guard(b, x, y, z, face):
    """A Guard of the Citadel: black surcoat (the White Tree on it is too small to see), silver helm with its sea-bird
    wings, a spear."""
    lathe(b, 'guard', [(0.2, 0.0), (0.22, 0.55), (0.17, 0.95), (0.2, 1.05), (0.1, 1.12), (0.0, 1.14)], 8, x, y, z,
          smooth=True)
    lathe(b, 'silver', [(0.0, 1.1), (0.11, 1.16), (0.12, 1.26), (0.08, 1.36), (0.0, 1.4)], 8, x, y, z, smooth=True)
    for s_ in (-1, 1):                                                   # the helm's wings
        a = math.radians(face + 90 * s_)
        wx, wy = x + 0.1 * math.cos(a), y + 0.1 * math.sin(a)
        v = [(wx, wy, z + 1.22), (wx + 0.16 * math.cos(a), wy + 0.16 * math.sin(a), z + 1.5),
             (wx + 0.05 * math.cos(a), wy + 0.05 * math.sin(a), z + 1.32)]
        b.add(v, [(0, 1, 2), (2, 1, 0)], 'silver')
    a = math.radians(face + 60)
    sx, sy = x + 0.26 * math.cos(a), y + 0.26 * math.sin(a)
    cyl(b, 'guard', sx, sy, z, 0.03, 1.8, n=4)
    lathe(b, 'silver', [(0.05, 0.0), (0.0, 0.22)], 4, sx, sy, z + 1.8, smooth=False)


def white_tree(b, rng, x, y, z):
    """The White Tree: a trunk of six strands twisted round a core (roots gripping the sward), forking into six
    limbs that rise and then spread wide like an umbrella over the court, four more orders of branches tapering to
    fine twigs (the outermost drooping over the pool); hanging sprays of long leaves, dark above and silver beneath,
    UNDER the branches (so the pale branches show from above), white blossom at the twig tips."""
    fork_h = 3.5 * TS
    axis = spline([(x, y, z - 0.4), (x + 0.17, y - 0.09, z + 1.1 * TS), (x - 0.2, y + 0.14, z + 2.2 * TS),
                   (x + 0.14, y - 0.06, z + fork_h)], 16)
    n_ax = len(axis)
    mtube(b, 'wtbark', axis, [(0.6 - 0.2 * i / (n_ax - 1)) * TS for i in range(n_ax)], n=12, tip=False)
    strand_tops = []
    for i in range(6):
        th0 = 2 * math.pi * i / 6 + rng.uniform(-0.15, 0.15)
        pts, rad = [], []
        for j, p in enumerate(axis):
            t = j / (n_ax - 1)
            th = th0 + 1.5 * t                                             # the twist
            ro = (0.46 * (1 - 0.3 * t) + 0.8 * max(0.0, 1 - t / 0.16) ** 2) * TS   # flaring into roots
            pts.append((p[0] + math.cos(th) * ro, p[1] + math.sin(th) * ro, p[2] - 0.25 * max(0.0, 1 - t / 0.12)))
            rad.append((0.27 * (1 - 0.25 * t) + 0.08 * max(0.0, 1 - t / 0.16)) * TS)
        mtube(b, 'wtbark', pts, rad, n=8, tip=False)
        strand_tops.append((Vector(pts[-1]), th0 + 1.5))
    for k in range(7):                                                     # roots over the sward
        a = 2 * math.pi * k / 7 + rng.uniform(-0.2, 0.2)
        pts = []
        for i in range(6):
            t = i / 5
            rr = (0.55 + 2.4 * t) * TS
            pts.append((x + math.cos(a + 0.25 * t) * rr, y + math.sin(a + 0.25 * t) * rr,
                        z + 0.05 + 0.45 * (1 - t) ** 2))
        mtube(b, 'wtbark', spline(pts, 10), [(0.3 * (1 - 0.85 * i / 10) + 0.03) * TS for i in range(11)], n=6)
    CROWN.update(c=(x, y - 0.5, z + fork_h + 2.6 * TS), r=(6.4 * TS, 5.2 * TS, 3.0 * TS))
    tips, sprays, blooms = [], [], []
    SIDES = (10, 7, 5, 4, 3)
    NSEC = (12, 8, 6, 4, 3)
    KIDS = (4, 3, 3, 0, 0)          # (a 5th order doubled the baked vertices past the cap)

    def branch(p0, d0, L, r0, depth):
        d = Vector(d0).normalized()
        ctrl = [Vector(p0)]
        p = Vector(p0)
        for i in range(4):
            if depth <= 1:
                bend = Vector((0, 0, -0.16 - 0.06 * i))                   # rise, then spread level
            elif depth == 2:
                bend = Vector((0, 0, -0.06))
            else:
                bend = Vector((0, 0, -0.24))                               # the outer twigs droop
            jit = Vector((rng.gauss(0, 0.16), rng.gauss(0, 0.16), rng.gauss(0, 0.08)))
            d = (d + bend + jit).normalized()
            if depth <= 1 and p.y > TOWER[1] - 5.0:
                d = (d + Vector((0, -0.6, 0))).normalized()                # keep off the tower
            p = p + d * (L / 4)
            ctrl.append(p.copy())
        path = [Vector(q) for q in spline([tuple(c) for c in ctrl], NSEC[depth] * 2)]
        step = max(1, len(path) // NSEC[depth])
        path = path[::step] + ([path[-1]] if (len(path) - 1) % step else [])
        nn = len(path)
        radii = [max(0.03, r0 * (1.0 - 0.45 * i / (nn - 1))) for i in range(nn)]
        mtube(b, 'wtbark', [tuple(q) for q in path], radii, n=SIDES[depth], tip=depth >= 3)
        if depth >= 2:
            for t in ((0.55, 0.95) if depth == 2 else (0.45, 0.92)):
                sprays.append((path[int(t * (nn - 1))], depth))
        if depth >= 3:
            blooms.append((path[-1], depth))
        if KIDS[depth] == 0:
            tips.append(path[-1])
            return
        nk = KIDS[depth] + (1 if depth == 3 and rng.random() < 0.3 else 0)
        for c in range(nk):
            t = 0.3 + 0.7 * (c + 1) / nk + rng.uniform(-0.08, 0.05)
            i = min(nn - 1, max(1, int(t * (nn - 1))))
            q = path[i]
            tang = (path[min(nn - 1, i + 1)] - path[i - 1]).normalized()
            side = -1 if c % 2 else 1
            yaw = math.radians(side * rng.uniform(28, 58))
            ca, sa = math.cos(yaw), math.sin(yaw)
            nd = Vector((tang.x * ca - tang.y * sa, tang.x * sa + tang.y * ca, tang.z))
            nd.z += (0.18 if depth == 0 else 0.05) + rng.uniform(-0.12, 0.1)
            Ls = L * rng.uniform(0.56, 0.68)
            branch(q, nd, Ls, radii[i] * 0.72, depth + 1)
    # the six limbs from the strands' tops: spreading wide, east-west and towards the court (the tower is behind)
    yaws = [-90.0, -35.0, 25.0, 155.0, 215.0, 90.0]
    for i, yd in enumerate(yaws):
        top, _ = strand_tops[i]
        yd += rng.uniform(-12, 12)
        north = math.sin(math.radians(yd)) > 0.6
        pitch = math.radians(rng.uniform(44, 56) if not north else 62)
        d = Vector((math.cos(math.radians(yd)) * math.cos(pitch), math.sin(math.radians(yd)) * math.cos(pitch),
                    math.sin(pitch)))
        L = rng.uniform(3.6, 4.2) * TS * (0.6 if north else 1.0)
        branch(top, d, L, 0.34 * TS, 0)
    # foliage: hanging sprays UNDER the branches (a little behind them), blossom at the twig ends ON TOP
    for p, depth in sprays:
        n = 2 if depth == 2 else 1
        for _ in range(n):
            hgt = (rng.uniform(1.5, 2.2) if depth <= 3 else rng.uniform(1.2, 1.7)) * TS
            c = p + Vector((rng.uniform(-0.3, 0.3), 0.3 + rng.uniform(0, 0.3), -0.46 * hgt))
            rel = (p.z - z) / (fork_h + 5.0 * TS)
            m = 'wtSprayA' if rel < 0.62 or rng.random() < 0.3 else 'wtSprayB'
            yaw = math.radians(rng.uniform(-32, 32))
            f = Vector((CAM.x * math.cos(yaw) - CAM.y * math.sin(yaw), CAM.x * math.sin(yaw) + CAM.y * math.cos(yaw),
                        CAM.z * 0.5))
            card(b, m, tuple(c), tuple(f), hgt * rng.uniform(0.85, 1.05), hgt, roll=rng.uniform(-8, 8))
    for p, depth in blooms:
        if rng.random() < 0.8:
            s = rng.uniform(0.6, 0.95) * TS
            c = p + Vector((0.0, -0.06, 0.1))
            yaw = math.radians(rng.uniform(-30, 30))
            f = Vector((CAM.x * math.cos(yaw) - CAM.y * math.sin(yaw), CAM.x * math.sin(yaw) + CAM.y * math.cos(yaw),
                        CAM.z))
            card(b, 'wtBloom', tuple(c), tuple(f), s, s, roll=rng.uniform(0, 360))
    print('  White Tree: %d sprays, %d blossoms, %d twig ends' % (len(sprays), len(blooms), len(tips)))


# --------------------------------------------------------------------------------------------- skinned: the banner
def build_eye(b):
    """The King's banner on a pole above the pinnacle: black, with the White Tree, seven stars and the crown in white
    (Tolkien, V.6). It swings with the wind (PIVOT_MATS)."""
    build_palette()
    material('flag', h('141519'))
    blib.PALETTE['flag'].update(scale=2.0, glow=True, glow_color=h('f2f0ea'), uv_boost=8.0)
    tx, ty = TOWER
    z0 = TOWER_TOP - 0.4
    cyl(b, 'silver', tx, ty, z0, 0.08, FLAG_Z + 1.7 - z0, n=6)
    lathe(b, 'silver', [(0.18, 0.0), (0.0, 0.4)], 6, tx, ty, FLAG_Z + 1.7, smooth=False)
    L, H = 4.0, 2.6
    v, f = [], []
    nseg = 8
    for i in range(nseg + 1):
        u = i / nseg
        xx = tx + 0.1 + L * u
        yy = ty + 0.22 * math.sin(u * 5.0) * u
        for (zz, dy) in ((FLAG_Z + H / 2, -0.03), (FLAG_Z - H / 2 + 0.2 * u, -0.03), (FLAG_Z - H / 2 + 0.2 * u, 0.03),
                         (FLAG_Z + H / 2, 0.03)):
            v.append((xx, yy + dy, zz))
    for i in range(nseg):
        a, c = 4 * i, 4 * (i + 1)
        f += [(a, c, c + 1, a + 1), (a + 3, a + 2, c + 2, c + 3)]
    f.append((4 * nseg, 4 * nseg + 3, 4 * nseg + 2, 4 * nseg + 1))
    b.add(v, [q[::-1] for q in f], 'flag')
    b.glow = dict(lines=emblem_lines(tx + 0.1, FLAG_Z - H / 2, L, H),
                  box=(tx + 0.1, tx + 0.1 + L, FLAG_Z - H / 2, FLAG_Z + H / 2), sigma=(0.03, 0.045))


def emblem_lines(x0, z0, L, H):
    """The arms of Elessar: the White Tree, seven stars about it, the high crown above (lines in the flag's plane)."""
    def P(u, v):
        return x0 + u * L, z0 + v * H
    segs = [((0.5, 0.12), (0.5, 0.56), 0.05), ((0.5, 0.15), (0.43, 0.08), 0.03), ((0.5, 0.15), (0.57, 0.08), 0.03),
            ((0.5, 0.36), (0.4, 0.5), 0.035), ((0.4, 0.5), (0.36, 0.6), 0.025), ((0.5, 0.36), (0.6, 0.5), 0.035),
            ((0.6, 0.5), (0.64, 0.6), 0.025), ((0.5, 0.46), (0.44, 0.6), 0.03), ((0.5, 0.46), (0.56, 0.6), 0.03),
            ((0.5, 0.56), (0.5, 0.64), 0.025), ((0.4, 0.5), (0.33, 0.52), 0.02), ((0.6, 0.5), (0.67, 0.52), 0.02),
            # the crown: a band and three tall points
            ((0.44, 0.72), (0.56, 0.72), 0.03), ((0.44, 0.72), (0.43, 0.83), 0.022), ((0.5, 0.72), (0.5, 0.88), 0.022),
            ((0.56, 0.72), (0.57, 0.83), 0.022)]
    out = [(*P(*a), *P(*c), w * H) for a, c, w in segs]
    for i in range(7):                                                   # seven stars in an arch over the tree
        ang = math.radians(162 - 144 * i / 6)
        cu, cv = 0.5 + 0.3 * math.cos(ang) * 0.68, 0.48 + 0.34 * math.sin(ang)
        for da in (0.0, 60.0, 120.0):
            a = math.radians(da + 90)
            du, dv = 0.026 * math.cos(a) * 0.68, 0.026 * math.sin(a)
            out.append((*P(cu - du, cv - dv), *P(cu + du, cv + dv), 0.014 * H))
    return out


def rig():
    return []                     # no effects: the tower shines white, the Tree by its blossom


def _wind(t):
    return 18.0 * math.sin(2 * math.pi * t / 6.0) + 7.0 * math.sin(4 * math.pi * t / 6.0 + 1.0)


GAZE = dict(fn=_wind, T=6.0, spans=60)

EXTRA_STATICS = [('walls', build_walls, 2048), ('town', build_town, 2048), ('town2', build_town2, 2048),
                 ('citadel', build_citadel, 2048), ('tree', build_tree, 2048)]

PREVIEW = [((0, -230, 300), (0, 2, 62), 44),                                     # the game's view
           ((0, -120, 140), (0, -4, 70), 36),
           ((120, -150, 150), (0, 0, 60), 40),
           ((0, -38, ZC + 30), (TREE[0], TREE[1], ZC + 4.5), 40),               # the White Tree
           ((-10, -22, ZC + 12), (TREE[0], TREE[1] + 0.5, ZC + 5.0), 50),       # under the Tree
           ((0, -70, 60), (0, -20, 20), 40),                                    # the Great Gate under the prow
           ((-40, -55, 40), (-14, -22, 12), 40)]                                # a gate of the second wall
PREVIEW_EYE = [((0, -14, FLAG_Z + 2), (2.0, TOWER[1], FLAG_Z), 40)]
