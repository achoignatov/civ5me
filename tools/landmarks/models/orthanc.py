"""Orthanc v2 (2026-12-07): the tower of Saruman, the landmark of Isengard's capital (an IMPROVEMENT,
docs/LANDMARKS.md). v1 (2026-11-25: a 50-unit tower in the Ring of Isengard with its pits and gate) is in git history.

The user: "enlarge the whole model ... remove the base circle under the tower and make the tower bigger so it fits
its hexagon. It should be roughly as tall as the Eye of Sauron [242]. Make the model of Saruman at the top very
detailed. It must stand out. Orthanc is a very important landmark, make the model really impressive ... great
attention to how the tower is described in the books and depicted in the movies".

The book (The Two Towers, III.8): "a peak and island of rock, black and gleaming hard: four mighty piers of
many-sided stone were welded into one, but near the summit they opened into gaping horns, their pinnacles sharp as
the points of spears, keen-edged as knives. Between them was a narrow space, and there upon a floor of polished
stone, written with strange signs, a man might stand five hundred feet above the plain"; "a stair of twenty-seven
broad steps, hewn by some unknown art of the same black stone", the door, the window and balcony above it. The
films (Alan Lee and John Howe; the Weta miniature): black glossy stone of knife-edged facets, the piers flaring at
the foot into great buttress roots driven into the rock, rows of narrow windows in the deep channels between them,
and at the summit the four horns curving out and up round the platform where Saruman stands.

Built in in-game units (improvement Scale 0.25, the writer's x4; origin = tile centre, ground z = 0, -Y = south =
towards the game's camera); 242 high, the roots filling the hex (+-31), no ring, no plain: the game's own ground
shows round a low star of black rock. Parts (Rivendell's layout):
  * main static  = the rock, the roots, the stair and the door, the tower up to z 100;
  * extra static 'upper' = the tower from z 100, the summit floor, the four horns and the blades between them;
  * extra static 'saruman' = Saruman the White (models/saruman.py: an SDF sculpt, its own 2048 texture);
  * skinned part = three stones at the foot of the stair carrying the effect bones (nothing moves);
  * effects: the white stone of the staff and the palantir's glow (STAFF_GLOW, a still additive picture) and the
    palantir's FIRE (PAL_FIRE: the game's own shader fire on still cards, the Balrog's flicker-free way).
"""
import math
import random

import blib
import saruman as _sar
from blib import material, hexcol as h, box
from moria_v4 import smooth, fbm
from erebor import oriented, hex_dist

BAKE = True
BAKE_PX = 2048
EYE_PX = 256
EYE_AO = 4
TINY_PX = 24
PIVOT_MATS = set()                 # nothing moves

ZT = 200.0                         # the summit floor between the horns
HORN = 41.0                        # the horns above the floor (tips at ~242: the Eye of Barad-dur is 242)
SPLIT = 100.0                      # main static below, 'upper' above
SAR = (0.0, -1.2)                  # where Saruman stands on the floor
ZD = 6.4                           # the door's sill (top of the 27-step stair)
STAIR_Y0 = -24.0                   # the stair's foot


# ----------------------------------------------------------------------------------------------- materials
def palette():
    # Orthanc: black, hard, gleaming; long vertical joints, faint sheen (the films' glossy obsidian)
    material('orthanc', h('1d1e22'), h('16171a'), spec=0.7, refl=110)
    blib.PALETTE['orthanc'].update(scale=0.09, strata=0.25, strata_amp=0.04, cracks=0.22, cavity=0.6,
                                   vcracks=(0.32, 0.14))
    material('edge', h('2a2c31'), h('222428'), spec=0.85, refl=160)        # the keen edges and fins catch the light
    blib.PALETTE['edge'].update(scale=0.15, cracks=0.2, cavity=0.4, vcracks=(0.5, 0.1))
    material('obsid', h('202125'), h('18191c'), spec=0.8, refl=150)       # dressed: floor, stair, sills, balcony
    blib.PALETTE['obsid'].update(scale=0.35, cracks=0.6, cavity=0.5)
    material('rune', h('3b3d44'), spec=0.9, refl=170)                    # the signs written in the summit floor
    material('orthrock', h('26262a'), h('1d1d20'), slope_color=h('2c2c31'), slope_start=0.5, spec=0.45, refl=60)
    blib.PALETTE['orthrock'].update(scale=0.18, strata=0.6, strata_amp=0.08, cracks=1.0, cavity=0.7,
                                    vcracks=(0.4, 0.2))
    material('dark', h('0b0b0c'))
    blib.PALETTE['dark'].update(solid=True)
    material('litwin', h('c4732e'), ao=False)                            # a few windows lit (lamps, forges)
    blib.PALETTE['litwin'].update(solid=True)
    material('iron', h('25252a'), h('1c1c20'), spec=0.6, refl=80)
    blib.PALETTE['iron'].update(solid=True)


# ----------------------------------------------------------------------------------------------- mesh helpers
def loft_poly(b, mat, secs, apex=None, cap0=True, cap1=True, smooth_=False):
    """Closed solid through horizontal sections (lists of 3D points, counter-clockwise seen from above, the same
    count each); the top closes in a flat cap (cap1) or in the point `apex`; cap0 closes the bottom."""
    n = len(secs[0])
    v, f = [], []
    for s in secs:
        v += [tuple(p) for p in s]
    for i in range(len(secs) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            f.append((i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k))
    last = (len(secs) - 1) * n
    if apex is not None:
        v.append(tuple(apex))
        a = len(v) - 1
        for k in range(n):
            f.append((last + k, last + (k + 1) % n, a))
    elif cap1:
        f.append(tuple(last + k for k in range(n)))
    if cap0:
        f.append(tuple(range(n))[::-1])
    b.add(v, f, mat, smooth=smooth_)


def wall_poly(b, mat, phi, R, pts, depth, z0=0.0):
    """A convex polygon [(s, z)] on the vertical plane at distance R from the axis, facing direction phi (degrees),
    extruded outwards by depth."""
    a = math.radians(phi)
    er, et = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    n = len(pts)

    def P(s, z, rr):
        return (rr * er[0] + s * et[0], rr * er[1] + s * et[1], z + z0)
    v = [P(s, z, R + depth) for s, z in pts] + [P(s, z, R) for s, z in pts]
    f = oriented(v, [tuple(range(n))], (er[0], er[1], 0.0))
    cs, cz = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    for i in range(n):
        j = (i + 1) % n
        ms, mz = (pts[i][0] + pts[j][0]) / 2 - cs, (pts[i][1] + pts[j][1]) / 2 - cz
        f += oriented(v, [(i, j, n + j, n + i)], (et[0] * ms, et[1] * ms, mz))
    b.add(v, f, mat)


def arch_pts(w, hh, k=0.55):
    """A pointed (lancet) arch: half-width w, total height hh."""
    spring = hh - 2 * w * k * 1.8
    pts = [(-w, 0.0), (w, 0.0), (w, spring)]
    for i in range(1, 4):
        t = i / 4
        pts.append((w - w * t ** 0.7, spring + (hh - spring) * math.sin(t * math.pi / 2)))
    pts.append((0.0, hh))
    for i in range(3, 0, -1):
        t = i / 4
        pts.append((-w + w * t ** 0.7, spring + (hh - spring) * math.sin(t * math.pi / 2)))
    pts.append((-w, spring))
    return pts


def oct_sec(ap, z, a0=22.5):
    R = ap / math.cos(math.radians(22.5))
    return [(R * math.cos(math.radians(a0 + 45 * k)), R * math.sin(math.radians(a0 + 45 * k)), z) for k in range(8)]


def in_range(zs, z0, z1):
    """The levels of zs within [z0, z1], with z0 and z1 themselves added (a part's cut)."""
    out = [z for z in zs if z0 < z < z1]
    return [z0] + out + [z1]


# ----------------------------------------------------------------------------------------------- the form
def core_ap(z):
    """Apothem of the octagonal core (flat faces N/E/S/W): wide at the foot, slowly narrowing, flaring a little
    under the summit floor."""
    t = z / ZT
    return 7.6 - 1.0 * t + 5.0 * math.exp(-max(0.0, z) / 20.0) + 1.8 * smooth((z - 184.0) / 14.0)


def pier(z):
    """(distance of the pier's axis, half-width, outer tip) at height z: flaring into the roots at the foot, parting
    and thinning near the summit into the horns."""
    t = z / ZT
    e = math.exp(-max(0.0, z) / 22.0)
    lean = 3.2 * smooth((z - 174.0) / 24.0)
    thin = 1.0 - 0.33 * smooth((z - 178.0) / 20.0)
    d = 12.0 - 1.6 * t + 7.5 * e + lean
    w = (3.9 - 0.5 * t + 1.6 * e) * thin
    tip = (6.2 - 0.8 * t + 3.0 * e) * thin
    return d, w, tip


# the pier's section: many-sided, ribbed with small keen ridges (u outward in units of tip, v across in units of w)
PIER_SHAPE = [(-1.45, -0.7, 'w'), (-0.85, -1.0, 'w'), (0.05, -1.02, 't'), (0.3, -0.8, 't'), (0.42, -0.9, 't'),
              (0.64, -0.5, 't'), (0.77, -0.58, 't'), (1.0, 0.0, 't'), (0.77, 0.58, 't'), (0.64, 0.5, 't'),
              (0.42, 0.9, 't'), (0.3, 0.8, 't'), (0.05, 1.02, 't'), (-0.85, 1.0, 'w'), (-1.45, 0.7, 'w')]


def pier_sec(phi, z, scale=1.0, d=None):
    dd, w, tip = pier(z)
    if d is not None:
        dd = d
    w, tip = w * scale, tip * scale
    a = math.radians(phi)
    er, et = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    out = []
    for (uu, vv, kind) in PIER_SHAPE:
        u = uu * (w if kind == 'w' else tip)
        v = vv * w
        out.append((dd * er[0] + u * er[0] + v * et[0], dd * er[1] + u * er[1] + v * et[1], z))
    return out


PIER_Z = ([-1.5] + [26.0 * (i / 14) ** 1.7 for i in range(15)] + [26.0 + 6.0 * i for i in range(1, 26)]
          + [176.0 + 3.0 * i for i in range(1, 9)] + [ZT + 1.0])
CORE_Z = [-1.5] + [24.0 * (i / 10) ** 1.6 for i in range(11)] + [24.0 + 8.0 * i for i in range(1, 21)] + \
         [184.0 + 2.0 * i for i in range(1, 9)]


def ground_h(x, y):
    """The island of black rock under the roots: a low ragged star, lobes towards the four roots, under the
    game's ground by the hex's edge (no circle)."""
    r = math.hypot(x, y)
    a = math.atan2(y, x)
    lobe = 0.5 + 0.5 * math.cos(4 * (a - math.pi / 4))
    reach = 15.0 + 11.0 * lobe ** 1.5 + 3.5 * fbm(math.cos(a) * 2.2 + 4.0, math.sin(a) * 2.2, 3, 71)
    z = 3.4 * (1.0 - smooth((r - reach * 0.45) / (reach * 0.75)))
    z += (1.1 * fbm(x * 0.2, y * 0.2, 3, 72) + 0.5 * fbm(x * 0.7, y * 0.7, 2, 73)) * smooth((reach - r) / 4.0)
    z -= 1.6 * smooth((r - reach) / 6.0)
    if abs(x) < 4.2 and y < -8.0:                                # the stair's way: cut level
        z = min(z, 0.15 + 0.3 * smooth((abs(x) - 3.2) / 1.0))
    return -1.0 + (z + 1.0) * smooth((hex_dist(x, y) - 0.5) / 4.0)


def ground_mat(x, y, z, s):
    return 'orthrock'


# ----------------------------------------------------------------------------------------------- main static
def build(b, eye=False):
    b.tiny_px = 0
    b.ao_distance = 6.0
    palette()
    blib.SKIRT_MAT[0] = 'orthrock'
    from erebor import HEX
    X0, X1, Y0, Y1 = -HEX, HEX, -HEX / 0.866, HEX / 0.866
    blib.terrain(b, ground_h, X0, X1, Y0, Y1, 84, 98, ground_mat,
                 keep=lambda x, y: hex_dist(x, y) > 0.3 and ground_h(x, y) > -0.2, smooth=True, skirt=-1.5)
    roots(b)
    stair_and_door(b)
    tower(b, -1.5, SPLIT, cap_top=False)


def tower(b, z0, z1, cap_top):
    """The core, the four piers (with their fins and collars) and the windows between z0 and z1."""
    zs = in_range(CORE_Z, z0, min(z1, ZT - 0.5))
    loft_poly(b, 'orthanc', [oct_sec(core_ap(z), z) for z in zs], cap0=(z0 < 0), cap1=(z1 > ZT))
    for k in range(4):
        phi = 45 + 90 * k
        a = math.radians(phi)
        er, et = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        zp = in_range(PIER_Z, z0, min(z1, ZT + 1.0))
        top_here = z1 > ZT
        secs = [pier_sec(phi, z) for z in zp]
        if top_here:
            # the horn: the pier goes on, sweeping out and then up to a knife point, a little curved inwards at the
            # tip like a claw
            d0, _, _ = pier(ZT + 1.0)
            nh = 16
            for i in range(1, nh):
                t = i / nh
                z = ZT + 1.0 + HORN * t
                d = d0 + 4.6 * t ** 0.7 - 2.6 * t ** 2.4
                secs.append(pier_sec(phi, z, scale=(1.0 - t) ** 1.05 * (1.0 + 0.12 * math.sin(t * math.pi)), d=d))
            dtip = d0 + 4.6 - 2.6 - 0.2
            loft_poly(b, 'orthanc', secs, apex=(dtip * er[0], dtip * er[1], ZT + 1.0 + HORN + 0.8), cap0=False)
        else:
            loft_poly(b, 'orthanc', secs, cap0=(z0 < 0), cap1=False)
        # collars: a slightly larger ring of the pier at four heights
        for zb in (48.0, 96.0, 144.0, 178.0):
            if z0 <= zb < z1:
                loft_poly(b, 'edge', [pier_sec(phi, zb, 1.06), pier_sec(phi, zb + 1.1, 1.06)])
        # the keen fin down each pier's outer edge, from the summit to the roots
        FZ = [2.0 + (ZT - 6.0) * (i / 29) ** 1.25 for i in range(30)]
        zs_ = in_range(FZ, max(z0, 2.0), min(z1, ZT - 4.0))
        if len(zs_) >= 2 and zs_[0] < zs_[-1]:
            secs = []
            for z in zs_:
                dd, w, tip = pier(z)
                r = dd + tip
                secs.append([((r + u) * er[0] + v * et[0], (r + u) * er[1] + v * et[1], z)
                             for u, v in ((-0.1, -0.18), (0.8, 0.0), (-0.1, 0.18), (-0.6, 0.0))])
            loft_poly(b, 'edge', secs)
        # lesser ribs on the flanks of each pier (the "many-sided" stone)
        RZ = [30.0 + (ZT - 40.0) * i / 25 for i in range(26)]
        zs_ = in_range(RZ, max(z0, 30.0), min(z1, ZT - 10.0))
        for sv in (-1, 1):
            if len(zs_) < 2 or zs_[0] >= zs_[-1]:
                continue
            secs = []
            for z in zs_:
                dd, w, tip = pier(z)
                c0 = (dd + 0.36 * tip, sv * 0.86 * w)
                secs.append([((c0[0] + u) * er[0] + (c0[1] + v * sv) * et[0],
                              (c0[0] + u) * er[1] + (c0[1] + v * sv) * et[1], z)
                             for u, v in ((-0.25, -0.05), (0.2, 0.0), (0.0, 0.35), (-0.3, 0.1))[::sv]])
            loft_poly(b, 'edge', secs)
    # windows: narrow lancets in the deep channels between the piers (N, E, S, W); a few lit
    rng = random.Random(77)
    for phi in (0, 90, 180, 270):
        for i, zw in enumerate([26.0 + 10.0 * j for j in range(16)]):
            if not (z0 <= zw < z1 - 4.0):
                continue
            if phi == 270 and (zw < 16.0 or abs(zw - BALC_Z) < 7.0):
                continue
            ww, hh = (0.9, 5.4) if zw < 170 else (0.8, 4.4)
            ap = core_ap(zw + hh / 2)
            lit = rng.random() < 0.16
            wall_poly(b, 'litwin' if lit else 'dark', phi, ap, arch_pts(ww, hh), 0.04, z0=zw)
            wall_poly(b, 'obsid', phi, ap, [(-ww - 0.3, -0.45), (ww + 0.3, -0.45), (ww + 0.3, 0.0),
                                            (-ww - 0.3, 0.0)], 0.35, z0=zw)                   # sill
            for sx in (-1, 1):                                                                # jambs
                wall_poly(b, 'obsid', phi, ap, [(sx * ww, 0.0), (sx * (ww + 0.32), 0.0), (sx * (ww + 0.2), hh * 0.9),
                                                (sx * ww, hh * 0.78)][::sx], 0.22, z0=zw)
    if z0 <= BALC_Z < z1:
        balcony(b)


BALC_Z = 64.0                      # the balcony over the door (the window from which Saruman spoke)


def balcony(b):
    zb = BALC_Z
    apb = core_ap(zb)
    secs = []
    for (zz, out, hw) in ((zb - 4.5, 0.05, 1.0), (zb - 1.6, 2.4, 2.8), (zb, 3.4, 3.2), (zb + 0.5, 3.4, 3.2)):
        y0 = -apb + 0.4
        secs.append([(-hw, y0 - out, zz), (-hw * 0.3, y0 - out - 0.6, zz), (hw * 0.3, y0 - out - 0.6, zz),
                     (hw, y0 - out, zz), (hw, y0 + 0.4, zz), (-hw, y0 + 0.4, zz)])
    loft_poly(b, 'obsid', secs)
    wall_poly(b, 'dark', 270, apb, arch_pts(1.0, 5.4), 0.05, z0=zb + 0.5)
    for sx in (-1, 1):
        wall_poly(b, 'obsid', 270, apb, [(sx * 1.0, 0.0), (sx * 1.5, 0.0), (sx * 1.3, 5.2), (sx * 1.0, 4.4)][::sx],
                  0.35, z0=zb + 0.5)
    y0 = -apb + 0.4
    rail = [(-3.1, y0 - 3.3), (-0.95, y0 - 3.9), (0.95, y0 - 3.9), (3.1, y0 - 3.3)]
    for (p, q) in zip(rail, rail[1:]):
        blib.strut(b, 'iron', (p[0], p[1], zb + 1.9), (q[0], q[1], zb + 1.9), 0.1, 0.1, n=4)
        for i in range(5):
            t = i / 5
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            blib.cone(b, 'iron', x, y, zb + 0.5, 0.09, 2.3, n=4)


def roots(b):
    """The piers' feet: great knife-edged buttress roots driven into the rock at the diagonals, a lesser root on
    each side of every great one."""
    for k in range(4):
        phi0 = 45 + 90 * k
        for (dphi, reach, z_top, hw) in ((0.0, 32.5, 44.0, 3.4), (-19.0, 28.0, 24.0, 2.1), (19.0, 28.0, 24.0, 2.1)):
            phi = phi0 + dphi
            a = math.radians(phi)
            er, et = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
            secs = []
            n = 14
            for i in range(n + 1):
                t = i / n                                  # 0 at the tower, 1 at the root's tip in the rock
                r = 12.0 + (reach - 12.0) * t
                ztop = z_top * (1.0 - t) ** 1.35 - 1.2 * t
                zbot = -2.0
                w = hw * (1.0 - 0.72 * t) + 0.25
                # a keen ridge on top, flanks falling steeply, a flared foot
                prof = [(-w * 1.15, zbot), (-w * 0.95, zbot + 0.25 * (ztop - zbot)), (-w * 0.42, ztop - 0.35 * w),
                        (0.0, ztop + 0.35), (w * 0.42, ztop - 0.35 * w), (w * 0.95, zbot + 0.25 * (ztop - zbot)),
                        (w * 1.15, zbot)]
                secs.append([(r * er[0] + v * et[0], r * er[1] + v * et[1], zz) for v, zz in prof])
            # the sections run along the root (not upwards): build the skin by hand, closed at the tip
            m = len(secs[0])
            v, f = [], []
            for s in secs:
                v += s
            for i in range(n):
                for j in range(m - 1):
                    f.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
            f.append(tuple(n * m + j for j in range(m)))
            f.append(tuple(range(m))[::-1])
            ff = []
            for fi, face in enumerate(f):                  # orient every face outwards
                if fi == len(f) - 2:
                    d = (er[0], er[1], 0.0)                 # the tip's end
                elif fi == len(f) - 1:
                    d = (-er[0], -er[1], 0.0)               # inside the tower
                else:
                    i_sec = face[0] // m
                    sec = secs[i_sec]
                    cx = sum(q[0] for q in sec) / m
                    cy = sum(q[1] for q in sec) / m
                    cz = (min(q[2] for q in sec) + max(q[2] for q in sec)) / 2
                    cen = [sum(v[i][c_] for i in face) / len(face) for c_ in range(3)]
                    d = (cen[0] - cx, cen[1] - cy, cen[2] - cz)
                ff += oriented(v, [face], d)
            b.add(v, ff, 'edge' if dphi == 0 else 'orthanc')


def stair_and_door(b):
    """The stair of twenty-seven broad steps of black stone up to the door, and the great door itself."""
    n = 27
    ap = core_ap(ZD + 3.0)
    y1 = -ap - 0.6
    for i in range(n):
        t = (i + 1) / n
        y = STAIR_Y0 + (y1 - STAIR_Y0) * i / n
        box(b, 'obsid', 0.0, y + (y1 - STAIR_Y0) / n / 2, -0.6, 6.0, (y1 - STAIR_Y0) / n + 0.02, 0.6 + ZD * t)
    for sx in (-1, 1):                                                       # the cheeks, stepped
        for k in range(6):
            yy = STAIR_Y0 + (y1 - STAIR_Y0) * (k + 0.5) / 6
            box(b, 'orthanc', sx * 3.45, yy, -0.6, 0.9, (y1 - STAIR_Y0) / 6 + 0.02, 0.6 + ZD * (k + 1) / 6 + 0.6)
    # the door: a tall pointed arch deep in the south face, its jambs sharp
    wall_poly(b, 'dark', 270, ap, arch_pts(2.4, 14.0), 0.06, z0=ZD)
    wall_poly(b, 'iron', 270, ap, [(-2.3, 0.0), (2.3, 0.0), (2.3, 9.0), (-2.3, 9.0)], 0.12, z0=ZD)   # the doors
    for sx in (-1, 1):
        wall_poly(b, 'edge', 270, ap, [(sx * 2.4, 0.0), (sx * 3.6, 0.0), (sx * 3.0, 13.5), (sx * 2.4, 11.0)][::sx],
                  1.2, z0=ZD)
    loft_poly(b, 'obsid', [[(-4.2, y1 - 1.6, ZD - 0.3), (4.2, y1 - 1.6, ZD - 0.3), (4.2, y1 + 1.0, ZD - 0.3),
                            (-4.2, y1 + 1.0, ZD - 0.3)],
                           [(-4.2, y1 - 1.6, ZD), (4.2, y1 - 1.6, ZD), (4.2, y1 + 1.0, ZD), (-4.2, y1 + 1.0, ZD)]])


# ----------------------------------------------------------------------------------------------- upper static
def build_upper(b):
    b.tiny_px = 0
    b.ao_distance = 6.0
    palette()
    tower(b, SPLIT, ZT + 1.0 + HORN, cap_top=False)
    summit(b)


def summit(b):
    """The floor of polished stone written with strange signs, between the horns; the blades between them."""
    ap = core_ap(ZT) + 1.6
    loft_poly(b, 'obsid', [oct_sec(ap - 1.6, ZT - 2.6), oct_sec(ap, ZT - 0.6), oct_sec(ap, ZT)])
    # the signs: a ring of short raised strokes and an inner circle of them round the centre
    rng = random.Random(9)
    for ring_r, n in ((ap - 2.0, 40), (ap - 4.6, 26)):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            L = rng.uniform(0.5, 1.2)
            x, y = ring_r * math.cos(a), ring_r * math.sin(a)
            box(b, 'rune', x, y, ZT - 0.02, 0.16, L, 0.06, rz=math.degrees(a) + rng.choice((0, 30, -30, 90)))
    # the lesser blades between the horns: on the north, east and west faces (the south is open: Saruman)
    for phi in (0, 90, 180):
        a = math.radians(phi)
        er, et = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        r0 = core_ap(ZT) + 0.2
        secs = []
        for (zz, sc) in ((ZT - 5.0, 1.0), (ZT + 1.5, 0.85), (ZT + 6.0, 0.6), (ZT + 10.0, 0.35)):
            shape = [(-1.3 * sc, -1.2 * sc), (1.3 * sc, -0.8 * sc), (2.6 * sc, 0.0), (1.3 * sc, 0.8 * sc),
                     (-1.3 * sc, 1.2 * sc)]
            secs.append([((r0 + u) * er[0] + v * et[0], (r0 + u) * er[1] + v * et[1], zz) for u, v in shape])
        rt = r0 + 1.6
        loft_poly(b, 'orthanc', secs, apex=(rt * er[0], rt * er[1], ZT + 15.0))
        for sv in (-1, 1):                                  # two small points beside each blade
            p = ((r0 + 0.5) * er[0] + sv * 3.2 * et[0], (r0 + 0.5) * er[1] + sv * 3.2 * et[1])
            blib.cone(b, 'edge', p[0], p[1], ZT - 0.3, 0.7, 5.5, n=4)
    # two low points on the south edge, flanking Saruman
    for sx in (-1, 1):
        blib.cone(b, 'edge', sx * 4.6, -ap + 0.7, ZT - 0.3, 0.6, 3.2, n=4)


# ----------------------------------------------------------------------------------------------- Saruman
SAR_ORIGIN = (SAR[0], SAR[1], ZT)


def build_saruman(b):
    b.normal_fn = None
    b.tiny_px = 0
    b.ao_distance = 1.6
    _sar.build(b, SAR_ORIGIN)


def points():
    return _sar.world_points(SAR_ORIGIN)


# ----------------------------------------------------------------------------------------------- skinned part
EYE_C = (0.0, STAIR_Y0 - 1.0, 0.0)


def build_eye(b):
    """Three stones at the foot of the stair: they only carry the effect bones."""
    palette()
    rng = random.Random(5)
    for (x, y) in ((-5.2, STAIR_Y0 - 0.8), (5.0, STAIR_Y0 - 1.4), (5.9, STAIR_Y0 + 0.4)):
        blib.blob(b, 'orthrock', x, y, ground_h(x, y) - 0.2, rng.uniform(0.5, 0.8), n=7, rings=4, squash=0.6,
                  jitter=0.25)


def _still(t):
    return 0.0


GAZE = dict(fn=_still, T=12.0, spans=60)


def rig():
    p = points()
    pal = tuple(float(c) for c in p['palantir'])
    return [('fxglow', 'eyeroot', glow_frame()[0], 'STAFF_GLOW'),
            ('fxpal', 'eyeroot', pal, 'PAL_FIRE')]


GLOW_R = 3.2


def glow_frame():
    """(bone position, quad box (X0, X1, Z0, Z1) in in-game units): one quad in front of the staff and the stone."""
    p = points()
    (tx, ty, tz), (px, py, pz) = p['stone'], p['palantir']
    bx = (tx - GLOW_R, px + GLOW_R * 1.3, min(tz, pz) - GLOW_R * 1.3, max(tz, pz) + GLOW_R * 1.3)
    pos = ((bx[0] + bx[1]) / 2, min(ty, py) - p['pal_r'] - 0.8, (bx[2] + bx[3]) / 2)
    return pos, bx


def glow_effect(k):
    """The white light of the staff's stone and the red-orange glow round the palantir (tools/landmarks/glow.py):
    one quad in FILE units round the fxglow bone, each light in its own colour."""
    p = points()
    (pos, box_), (tx, _, tz), (px, _, pz) = glow_frame(), p['stone'], p['palantir']
    X0, X1, Z0_, Z1 = box_
    return dict(name='MEC_OrthancGlow',
                quads=[((X0 - pos[0]) * k, (X1 - pos[0]) * k, (Z0_ - pos[2]) * k, (Z1 - pos[2]) * k, 0.0)],
                tex_args=dict(lines=[(tx, tz - 0.05, tx, tz + 0.05, 0.75, (226, 234, 255)),
                                     (px, pz - 0.05, px, pz + 0.05, 1.5, (255, 104, 26))],
                              box=box_, px=1024, color=(226, 234, 255), halo=0.85, sigma=(0.35, 1.2)))


# the palantir's fire: tongues of the game's shader fire licking up round the stone, facing the camera
def pal_cards():
    """[(dx, dy, dz, width, height, yaw)] in in-game units relative to the palantir's centre."""
    R = points()['pal_r']
    return [(0.0, -R - 0.15, -0.55 * R, 2.3 * R, 3.0 * R, 0.0),
            (-0.75 * R, -R * 0.7, -0.25 * R, 1.5 * R, 2.2 * R, -14.0),
            (0.75 * R, -R * 0.7, -0.25 * R, 1.5 * R, 2.2 * R, 14.0),
            (0.0, -R * 0.4, 0.2 * R, 1.3 * R, 2.4 * R, 0.0),
            (-0.35 * R, -R - 0.3, -0.85 * R, 1.0 * R, 1.6 * R, -6.0),
            (0.4 * R, -R - 0.3, -0.85 * R, 1.0 * R, 1.6 * R, 8.0)]


def model_effects(out_dir, k):
    import os
    import numpy as np
    import dds
    import flames
    bases, masks = flames.fire_textures(out_dir, 'MEC_PalFire')
    emb = flames._stock_rgba('fx_fire_pit_fire_base_02.dds')
    dds.write_dxt3(os.path.join(out_dir, 'MEC_PalFire_Ember.dds'), np.clip(emb, 0, 255).astype(np.uint8))
    files = bases + masks + ['MEC_PalFire_FireUV.dds', 'MEC_PalFire_EmberUV.dds', 'MEC_PalFire_Ember.dds']
    up = (0.0, 0.3, 1.0)
    nu = math.sqrt(sum(c * c for c in up))
    up = tuple(c / nu for c in up)
    quads = []
    for i, (dx, dy, dz, w, hgt, yaw) in enumerate(pal_cards()):
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        tan = (c, s_, 0.0)
        P = [tuple(((dx, dy, dz)[j] + tan[j] * u * w + up[j] * v * hgt) * k for j in range(3))
             for (u, v) in ((-0.5, 0.0), (0.5, 0.0), (0.5, 1.0), (-0.5, 1.0))]
        quads.append((P[0], P[1], P[2], P[3], i % 4))
    files += flames.write_fire_quads(out_dir, 'MEC_PalFire', quads, bases, masks)
    return files


def preview_overlays(out_dir):
    """The palantir's fire for the preview (additive, one frozen moment)."""
    import os
    import numpy as np
    import dds
    out = []
    b_ = dds.decode_dxt3(os.path.join(out_dir, 'MEC_PalFire_FireB0.dds')).astype(np.float32)
    m_ = dds.decode_dxt3(os.path.join(out_dir, 'MEC_PalFire_FireM0.dds')).astype(np.float32)
    img = b_.copy()
    img[..., 3] = b_[..., 3] * m_[..., 3] / 255.0
    img = np.clip(img, 0, 255).astype(np.uint8)
    pc = points()['palantir']
    up = (0.0, 0.3 / math.sqrt(1.09), 1.0 / math.sqrt(1.09))
    for (dx, dy, dz, w, hgt, yaw) in pal_cards():
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        tan = (c, s_, 0.0)
        P = [tuple(pc[j] + (dx, dy, dz)[j] + tan[j] * u * w + up[j] * v * hgt for j in range(3))
             for (u, v) in ((-0.5, 0.0), (0.5, 0.0), (0.5, 1.0), (-0.5, 1.0))]
        out.append((P, [(0, 1, 2, 3)], [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], img))
    return out


# ----------------------------------------------------------------------------------------------- parts, previews
EXTRA_STATICS = [('upper', build_upper, 2048), ('saruman', build_saruman, 2048)]

PREVIEW = [((0, -330, 400), (0, 4, 112), 40),                                     # the game's view
           ((0, -150, 150), (0, 0, 95), 40),                                      # the whole tower
           ((-170, -190, 170), (0, 0, 110), 40),                                  # from the south-west
           ((12, -50, ZT + 34), (0, -2, ZT + 14), 34),                            # Saruman on the summit
           ((0, -95, 70), (0, -12, 26), 40)]                                      # the roots, the stair and the door
PREVIEW_EYE = [((0, STAIR_Y0 - 14, 8), (0, STAIR_Y0, 0), 40)]
